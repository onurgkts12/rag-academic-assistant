"use client";

import { useEffect, useRef, useState } from "react";
import { ask, sendFeedback } from "@/lib/api";
import type { Answer, Mode } from "@/lib/types";
import { AnswerCard } from "./AnswerCard";
import { ErrorCard } from "./ErrorCard";
import { PendingCard } from "./PendingCard";
import { QuestionForm } from "./QuestionForm";
import { Suggestions } from "./Suggestions";

type Result = { state: "pending" } | { state: "error"; message: string } | { state: "done"; answer: Answer };
interface Turn {
  id: number;
  question: string;
  modes: Mode[];
  results: Partial<Record<Mode, Result>>;
}

const PENDING_LABEL: Record<Mode, string> = { rag: "Belgeler taranıyor", plain: "Belgesiz cevap hazırlanıyor" };

export function Chat() {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [compare, setCompare] = useState(false);
  const session = useRef<string | null>(null);
  const lastTurn = useRef<HTMLElement>(null);
  const busy = turns.some((turn) => turn.modes.some((mode) => turn.results[mode]?.state === "pending"));

  useEffect(() => {
    lastTurn.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [turns.length]);

  /** "Peki yandal için?" gibi devam sorularının anlaşılması için bir önceki soru. */
  function previousQuestion(turnId: number): string | null {
    const previous = turns.find((turn) => turn.id === turnId - 1);
    if (!previous) return null;
    const result = previous.results.rag;
    return (result?.state === "done" && result.answer.understood_question) || previous.question;
  }

  async function load(turnId: number, question: string, mode: Mode) {
    const update = (result: Result) =>
      setTurns((all) => all.map((turn) => (turn.id === turnId ? { ...turn, results: { ...turn.results, [mode]: result } } : turn)));
    update({ state: "pending" });
    try {
      session.current ??= crypto.randomUUID?.() ?? null; // güvenli bağlantı yoksa tarayıcı bu işlevi sunmaz
      update({ state: "done", answer: await ask(question, mode, session.current, previousQuestion(turnId)) });
    } catch (error) {
      update({ state: "error", message: error instanceof Error ? error.message : "Beklenmeyen bir hata oluştu." });
    }
  }

  async function start(question: string) {
    if (busy) return;
    const modes: Mode[] = compare ? ["rag", "plain"] : ["rag"];
    const id = turns.length + 1;
    setTurns((all) => [...all, { id, question, modes, results: Object.fromEntries(modes.map((mode) => [mode, { state: "pending" }])) }]);
    for (const mode of modes) await load(id, question, mode); // model aynı anda tek cevap üretebiliyor
  }

  return (
    <>
      <main className="flex flex-1 flex-col gap-8 pb-6">
        {turns.length === 0 && <Suggestions onSelect={start} />}
        {turns.map((turn, index) => (
          <article key={turn.id} ref={index === turns.length - 1 ? lastTurn : undefined} className="scroll-mt-4 space-y-4">
            <p className="ml-auto w-fit max-w-[88%] break-words rounded-card rounded-br-md bg-brand px-5 py-3 font-medium text-surface">{turn.question}</p>
            <div className={turn.modes.length > 1 ? "grid items-start gap-4 md:grid-cols-2" : ""}>
              {turn.modes.map((mode) => {
                const result = turn.results[mode];
                return (
                  <div key={mode} className="min-w-0">
                    {result?.state === "done" && <AnswerCard answer={result.answer} id={`cevap-${turn.id}-${mode}`} onRate={sendFeedback} />}
                    {result?.state === "error" && <ErrorCard message={result.message} onRetry={() => load(turn.id, turn.question, mode)} />}
                    {result?.state === "pending" && <PendingCard label={PENDING_LABEL[mode]} />}
                  </div>
                );
              })}
            </div>
          </article>
        ))}
      </main>
      <QuestionForm busy={busy} compare={compare} onCompareChange={setCompare} onAsk={start} />
    </>
  );
}

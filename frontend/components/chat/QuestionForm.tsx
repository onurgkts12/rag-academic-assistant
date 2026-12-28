"use client";

import { useState } from "react";
import { Icon } from "@/components/ui/Icon";

interface QuestionFormProps {
  busy: boolean;
  compare: boolean;
  onCompareChange: (compare: boolean) => void;
  onAsk: (question: string) => void;
}

export function QuestionForm({ busy, compare, onCompareChange, onAsk }: QuestionFormProps) {
  const [question, setQuestion] = useState("");
  const ready = question.trim().length >= 3 && !busy;

  function submit() {
    if (!ready) return;
    onAsk(question.trim());
    setQuestion("");
  }

  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        submit();
      }}
      className="sticky bottom-3 z-10 rounded-[2rem] border border-line bg-surface/95 p-2 shadow-float backdrop-blur"
    >
      <div className="flex items-end gap-2">
        <label htmlFor="question" className="sr-only">Sorunuz</label>
        <textarea
          id="question"
          rows={1}
          maxLength={500}
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
              event.preventDefault();
              submit();
            }
          }}
          placeholder="Sorunu yaz"
          className="field-sizing-content max-h-36 min-h-12 min-w-0 flex-1 resize-none bg-transparent px-4 py-3 text-base outline-none placeholder:text-muted"
        />
        <button type="submit" disabled={!ready} aria-label="Soruyu gönder" className="grid size-12 shrink-0 place-items-center rounded-full bg-brand text-surface hover:bg-brand-dark disabled:bg-line disabled:text-muted">
          <Icon name="send" />
        </button>
      </div>
      <div className="flex items-center justify-between gap-2 px-2">
        <button type="button" aria-pressed={compare} onClick={() => onCompareChange(!compare)} className="inline-flex min-h-11 shrink-0 items-center gap-2 rounded-full px-3 text-sm font-semibold text-muted hover:text-brand aria-pressed:bg-brand-soft aria-pressed:text-brand-dark">
          <Icon name="compare" className="size-4" />
          <span>
            <span className="sm:hidden">Karşılaştır</span>
            <span className="max-sm:hidden">Belgesiz cevapla karşılaştır</span>
          </span>
        </button>
        <p className="pr-3 text-right text-xs leading-tight text-muted">Sorular kaydedilir. Kişisel bilgi yazma.</p>
      </div>
    </form>
  );
}

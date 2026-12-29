import { RelatedList } from "@/components/sources/RelatedList";
import { SourceCard } from "@/components/sources/SourceCard";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { Notice } from "@/components/ui/Notice";
import type { Answer } from "@/lib/types";
import { AnswerText } from "./AnswerText";
import { Feedback } from "./Feedback";

interface AnswerCardProps {
  answer: Answer;
  id: string;
  onRate: (answerId: string, helpful: boolean) => Promise<void>;
}

export function AnswerCard({ answer, id, onRate }: AnswerCardProps) {
  const sourceId = (number: number) => (answer.sources.some((s) => s.number === number) ? `${id}-kaynak-${number}` : null);
  return (
    <Card accent>
      <div className="mb-3 flex items-center justify-between gap-3">
        <h2 className="font-semibold text-brand">{answer.mode === "rag" ? "Belgelere göre" : "Belgesiz cevap"}</h2>
        <Badge>{Math.round(answer.duration_ms / 1000)} sn</Badge>
      </div>
      <div className="space-y-4">
        {answer.understood_question && <p className="text-sm text-muted">Şöyle anladım: {answer.understood_question}</p>}
        <AnswerText text={answer.answer} sourceId={sourceId} />
        {answer.unverified.length > 0 && <Notice>Kaynaklarda doğrulanamayan değerler: {answer.unverified.join(", ")}</Notice>}
        {answer.warning && <Notice>{answer.warning}</Notice>}
        {answer.sources.length > 0 && (
          <div>
            <h3 className="font-bold">Belgede geçen ifadeler</h3>
            <ul>
              {answer.sources.map((source) => (
                <SourceCard key={source.number} source={source} id={`${id}-kaynak-${source.number}`} />
              ))}
            </ul>
          </div>
        )}
        <RelatedList documents={answer.related} found={answer.found} />
        {answer.id && <Feedback onRate={(helpful) => onRate(answer.id!, helpful)} />}
      </div>
    </Card>
  );
}

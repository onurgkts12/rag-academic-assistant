import { Fragment } from "react";

interface AnswerTextProps {
  text: string;
  sourceId: (number: number) => string | null;
}

const LIST_ITEM = /^\s*(?:[-*•]|\d+\.)\s+/;

/** Modelin kullandığı sınırlı biçimi gösterir: kalın yazı, liste ve [1] kaynak numarası. HTML yorumlanmaz. */
export function AnswerText({ text, sourceId }: AnswerTextProps) {
  const inline = (line: string) =>
    line.split(/(\*\*[^*]+\*\*|\[\d+(?:\s*,\s*\d+)*\])/).map((part, i) => {
      if (part.startsWith("**") && part.length > 4) return <strong key={i}>{part.slice(2, -2)}</strong>;
      if (!/^\[\d/.test(part)) return <Fragment key={i}>{part}</Fragment>;
      return part.match(/\d+/g)!.map((n) => {
        const id = sourceId(Number(n));
        return id ? (
          <a key={`${i}-${n}`} href={`#${id}`} aria-label={`${n} numaralı kaynağa git`} className="mx-0.5 inline-grid min-w-6 place-items-center rounded-lg bg-brand-soft px-1.5 text-sm font-bold text-brand-dark hover:bg-brand hover:text-surface">
            {n}
          </a>
        ) : null;
      });
    });

  return (
    <div className="space-y-2 break-words leading-relaxed">
      {text.split("\n").filter((line) => line.trim()).map((line, i) =>
        LIST_ITEM.test(line) ? (
          <p key={i} className="flex gap-2.5">
            <span className="mt-2.5 size-1.5 shrink-0 rounded-full bg-brand" aria-hidden="true" />
            <span className="min-w-0">{inline(line.replace(LIST_ITEM, ""))}</span>
          </p>
        ) : (
          <p key={i}>{inline(line.replace(/^#+\s*/, ""))}</p>
        ),
      )}
    </div>
  );
}

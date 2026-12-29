import { Badge } from "@/components/ui/Badge";
import { Icon } from "@/components/ui/Icon";
import type { Source, SourceStatus } from "@/lib/types";

const STATUS: Record<SourceStatus, { label: string; tone: "success" | "warning" | "neutral" }> = {
  current: { label: "Güncel", tone: "success" },
  outdated: { label: "Eski dönem", tone: "warning" },
  unknown: { label: "Tarihi belirsiz", tone: "neutral" },
};

export function SourceCard({ source, id }: { source: Source; id: string }) {
  const { label, tone } = STATUS[source.status];
  const details = [source.section !== source.title && source.section, source.pages.length > 0 && `s. ${source.pages[0]}`, source.period];
  return (
    <li id={id} className="scroll-mt-4 border-t border-line py-4 first:border-t-0 target:bg-brand-soft/40">
      <div className="flex items-start gap-3">
        <span className="grid size-7 shrink-0 place-items-center rounded-lg bg-brand-soft text-sm font-bold text-brand-dark">{source.number}</span>
        <div className="min-w-0 flex-1">
          <p className="break-words font-semibold leading-snug">{source.title}</p>
          <p className="mt-0.5 break-words text-sm text-muted">{details.filter(Boolean).join(" · ")}</p>
        </div>
        <Badge tone={tone}>{label}</Badge>
      </div>
      {source.quotes.map((quote) => (
        <blockquote key={quote} className="mt-3 break-words rounded-2xl bg-canvas px-4 py-3 text-sm leading-relaxed">
          “{quote}”
        </blockquote>
      ))}
      <a href={source.link} target="_blank" rel="noopener noreferrer" className="mt-2 inline-flex min-h-11 items-center gap-2 text-sm font-semibold text-brand hover:text-brand-dark hover:underline">
        <Icon name="link" className="size-4" />
        Belgeyi aç ve kontrol et
      </a>
    </li>
  );
}

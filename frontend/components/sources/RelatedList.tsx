import { Icon } from "@/components/ui/Icon";
import type { RelatedDocument } from "@/lib/types";

export function RelatedList({ documents, found }: { documents: RelatedDocument[]; found: boolean }) {
  if (documents.length === 0) return null;
  return (
    <details open={!found} className="group rounded-2xl border border-line">
      <summary className="flex min-h-11 cursor-pointer list-none items-center justify-between px-4 font-semibold">
        İlgili olabilecek belgeler ({documents.length})
        <Icon name="chevron" className="size-4 transition-transform group-open:rotate-90" />
      </summary>
      {!found && <p className="px-4 text-sm text-muted">Bu belgeler sorunun cevabını içermeyebilir.</p>}
      <ul className="px-4 pb-2">
        {documents.map((document) => (
          <li key={document.link} className="border-t border-line first:border-t-0">
            <a href={document.link} target="_blank" rel="noopener noreferrer" className="flex min-h-11 items-center gap-3 py-2 text-sm hover:text-brand">
              <span className="min-w-0 flex-1 break-words font-medium">{document.title}</span>
              <Icon name="link" className="size-4 shrink-0" />
            </a>
          </li>
        ))}
      </ul>
    </details>
  );
}

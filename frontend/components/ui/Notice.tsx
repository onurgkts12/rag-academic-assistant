import { Icon } from "./Icon";

export function Notice({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex gap-3 rounded-2xl bg-warning-soft px-4 py-3 text-sm leading-relaxed text-warning">
      <Icon name="warning" className="mt-0.5 size-5 shrink-0" />
      <div className="min-w-0">{children}</div>
    </div>
  );
}

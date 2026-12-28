const TONES = {
  neutral: "bg-canvas text-ink",
  brand: "bg-brand-soft text-brand-dark",
  success: "bg-success-soft text-success",
  warning: "bg-warning-soft text-warning",
} as const;

export function Badge({ children, tone = "neutral" }: { children: React.ReactNode; tone?: keyof typeof TONES }) {
  return <span className={`inline-flex shrink-0 items-center rounded-xl px-3 py-1 text-xs font-semibold ${TONES[tone]}`}>{children}</span>;
}

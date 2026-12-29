interface CardProps {
  children: React.ReactNode;
  accent?: boolean;
  className?: string;
}

export function Card({ children, accent = false, className = "" }: CardProps) {
  return (
    <section className={`relative rounded-card border border-line bg-surface p-5 shadow-card sm:p-6 ${accent ? "pl-8 sm:pl-10" : ""} ${className}`}>
      {accent && <span className="absolute left-4 top-6 h-7 w-1.5 rounded-full bg-brand sm:left-5" aria-hidden="true" />}
      {children}
    </section>
  );
}

const PATHS = {
  chat: "M4 5h16v11h-9l-4 4v-4H4zM8 9h8M8 12.5h5",
  send: "M12 19V5M6 11l6-6 6 6",
  link: "M14 5h5v5M19 5l-8 8M10 6H6a1 1 0 0 0-1 1v11a1 1 0 0 0 1 1h11a1 1 0 0 0 1-1v-4",
  chevron: "M9 5l7 7-7 7",
  up: "M7 11v9H4v-9zM7 11l4-7c1.6 0 2.6 1.2 2.3 2.8L12.7 10H18a2 2 0 0 1 2 2.4l-1.2 6A2 2 0 0 1 16.800 20H7",
  down: "M17 13V4h3v9zM17 13l-4 7c-1.600 0-2.600-1.200-2.300-2.800l.6-3.200H6a2 2 0 0 1-2-2.400l1.200-6A2 2 0 0 1 7.200 4H17",
  warning: "M12 4l9 16H3zM12 10v4M12 17v.01",
  compare: "M4 5h7v14H4zM13 5h7v14h-7",
} as const;

export function Icon({ name, className = "size-5" }: { name: keyof typeof PATHS; className?: string }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <path d={PATHS[name]} />
    </svg>
  );
}

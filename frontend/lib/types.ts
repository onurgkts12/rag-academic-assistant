export type Mode = "rag" | "plain";
export type SourceStatus = "current" | "outdated" | "unknown";

export interface Source {
  number: number;
  title: string;
  section: string | null;
  pages: number[];
  status: SourceStatus;
  period: string | null;
  quotes: string[];
  link: string;
}

export interface RelatedDocument {
  title: string;
  unit: string | null;
  link: string;
}

export interface Answer {
  id: string | null;
  question: string;
  understood_question: string | null;
  mode: Mode;
  answer: string;
  found: boolean;
  sources: Source[];
  related: RelatedDocument[];
  warning: string | null;
  unverified: string[];
  duration_ms: number;
}

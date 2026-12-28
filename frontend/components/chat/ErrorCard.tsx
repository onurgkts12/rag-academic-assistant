import { Card } from "@/components/ui/Card";
import { Notice } from "@/components/ui/Notice";

export function ErrorCard({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <Card>
      <div role="alert">
        <Notice>{message}</Notice>
      </div>
      <button type="button" onClick={onRetry} className="mt-4 min-h-11 rounded-full bg-brand px-6 font-semibold text-surface hover:bg-brand-dark">
        Tekrar dene
      </button>
    </Card>
  );
}

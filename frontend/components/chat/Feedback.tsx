"use client";

import { useState } from "react";
import { Icon } from "@/components/ui/Icon";

export function Feedback({ onRate }: { onRate: (helpful: boolean) => Promise<void> }) {
  const [rating, setRating] = useState<boolean | null>(null);
  const [failed, setFailed] = useState(false);

  async function rate(helpful: boolean) {
    const previous = rating;
    setRating(helpful);
    setFailed(false);
    try {
      await onRate(helpful);
    } catch {
      setRating(previous);
      setFailed(true);
    }
  }

  return (
    <div className="flex flex-wrap items-center gap-2 text-sm text-muted">
      <span role="status">{failed ? "Kaydedilemedi, tekrar deneyin." : rating === null ? "Bu cevap işine yaradı mı?" : "Teşekkürler, kaydedildi."}</span>
      {[true, false].map((helpful) => (
        <button
          key={String(helpful)}
          type="button"
          onClick={() => rate(helpful)}
          aria-pressed={rating === helpful}
          aria-label={helpful ? "İşime yaradı" : "İşime yaramadı"}
          className="grid size-11 place-items-center rounded-full border border-line hover:border-brand hover:text-brand aria-pressed:border-brand aria-pressed:bg-brand aria-pressed:text-surface"
        >
          <Icon name={helpful ? "up" : "down"} />
        </button>
      ))}
    </div>
  );
}

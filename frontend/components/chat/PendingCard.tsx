"use client";

import { useEffect, useState } from "react";
import { Card } from "@/components/ui/Card";

export function PendingCard({ label }: { label: string }) {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    const timer = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, []);
  return (
    <Card accent>
      <p role="status" className="font-semibold text-brand">{label}</p>
      <p className="mt-1 text-sm text-muted">{seconds} sn · Cevap genellikle 20-50 saniyede hazır olur.</p>
      <div className="mt-4 animate-pulse space-y-3" aria-hidden="true">
        <div className="h-3 rounded-full bg-line" />
        <div className="h-3 w-11/12 rounded-full bg-line" />
        <div className="h-3 w-2/3 rounded-full bg-line" />
      </div>
    </Card>
  );
}

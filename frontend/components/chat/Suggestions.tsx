import { Icon } from "@/components/ui/Icon";

const TOPICS = [
  { topic: "Sınavlar", question: "Tek ders sınavına kimler girebilir?" },
  { topic: "Yaz okulu", question: "Yaz okulunda en fazla kaç ders alabilirim?" },
  { topic: "Çift anadal", question: "Çift anadala hangi yarıyıllarda başvurabilirim?" },
  { topic: "Burslar", question: "Kardeşim de Doğuş Üniversitesinde okuyor, indirim alabilir miyiz?" },
  { topic: "Takvim", question: "2026-2027 bahar dönemi ders kayıtları hangi tarihlerde?" },
  { topic: "Dersler", question: "COME 218 dersinin ön koşulu ne?" },
];

export function Suggestions({ onSelect }: { onSelect: (question: string) => void }) {
  return (
    <div className="flex flex-1 flex-col justify-center gap-6 py-6">
      <div>
        <h1 className="text-3xl font-bold leading-tight sm:text-4xl">Neyi merak ediyorsun?</h1>
        <p className="mt-3 max-w-xl leading-relaxed text-muted">
          Yönetmelik, takvim, burs ve ders sorularını üniversitenin belgelerinden cevaplar, dayandığı cümleyi ve belgeyi gösterir.
        </p>
      </div>
      <div>
        <h2 className="mb-3 text-xl font-bold">Örnek sorular</h2>
        <ul className="grid gap-3 sm:grid-cols-2">
          {TOPICS.map(({ topic, question }) => (
            <li key={topic}>
              <button type="button" onClick={() => onSelect(question)} className="flex h-full w-full items-center gap-3 rounded-card border border-line bg-surface p-5 text-left shadow-card hover:border-brand">
                <span className="min-w-0 flex-1">
                  <span className="block text-sm font-semibold text-brand">{topic}</span>
                  <span className="mt-1 block font-semibold leading-snug">{question}</span>
                </span>
                <Icon name="chevron" className="size-5 shrink-0" />
              </button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

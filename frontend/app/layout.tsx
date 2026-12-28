import type { Metadata, Viewport } from "next";
import { Montserrat } from "next/font/google";
import { Icon } from "@/components/ui/Icon";
import "./globals.css";

const montserrat = Montserrat({ subsets: ["latin", "latin-ext"], variable: "--font-montserrat" });

export const metadata: Metadata = {
  title: "Akademik Asistan",
  description: "Doğuş Üniversitesi belgelerine dayanan, kaynaklı soru-cevap asistanı. Bağımsız öğrenci projesi.",
};

export const viewport: Viewport = { interactiveWidget: "resizes-content", themeColor: "#f3f4f6" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="tr" className={`${montserrat.variable} antialiased`}>
      <body className="font-sans">
        <div className="mx-auto flex min-h-dvh w-full max-w-4xl flex-col px-4 sm:px-6">
          <header className="flex items-center gap-3 py-5">
            <span className="grid size-11 shrink-0 place-items-center rounded-2xl bg-brand text-surface">
              <Icon name="chat" />
            </span>
            <div className="min-w-0">
              <p className="text-lg font-bold leading-tight">Akademik Asistan</p>
              <p className="text-sm text-muted">Doğuş Üniversitesi öğrencileri için</p>
            </div>
          </header>
          {children}
          <footer className="py-4 text-center text-xs leading-relaxed text-muted">
            Bağımsız öğrenci projesidir, üniversitenin resmî hizmeti değildir. Önemli işlemlerden önce kaynağı kontrol edin.
          </footer>
        </div>
      </body>
    </html>
  );
}

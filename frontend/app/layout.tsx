import type { Metadata } from "next";
import "./globals.css";
import { AuthShell } from "./AuthShell";

export const metadata: Metadata = {
  title: "CV Ranker — İnsan Kontrollü Ön Sıralama",
  description: "İş ilanına göre CV'leri sıralayan ön eleme aracı",
};

// layout.tsx: her sayfanın etrafını saran ortak çerçeve (üst menü + içerik alanı).
// `children` = o an açık olan sayfanın içeriği.
export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="tr">
      <body className="min-h-screen bg-[#f5f7f6] text-slate-900 antialiased">
        <AuthShell>{children}</AuthShell>
      </body>
    </html>
  );
}

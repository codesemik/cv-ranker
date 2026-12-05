import Link from "next/link";

export function PrivacyNotice({ compact = false }: { compact?: boolean }) {
  return (
    <aside className="rounded-2xl border border-amber-200/80 bg-amber-50/80 p-4 text-sm text-amber-950">
      <div className="flex gap-3">
        <span aria-hidden="true" className="mt-0.5 grid h-8 w-8 shrink-0 place-items-center rounded-xl bg-white text-amber-700 shadow-sm">i</span>
        <div>
          <p className="font-semibold">Demo verisi hakkında</p>
          <p className="mt-1 leading-6 text-amber-900/85">
            {compact
              ? "Bu özel demoda sentetik CV kullan. Yüklenen dosya ve metinler sen silene kadar saklanır."
              : "Yüklenen CV dosyası özel Supabase Storage alanında, çıkarılan ham metin ve puanlama kayıtları veritabanında saklanır. Metin tabanlı CV'lerde maskeleme puanlamadan önce yapılır; taranmış PDF, OCR için önce Gemini'ye gönderilir. Otomatik silme süresi yoktur."}
          </p>
          <Link href="/privacy" className="mt-2 inline-flex items-center gap-1 font-semibold text-amber-900 underline decoration-amber-400 underline-offset-4 hover:text-amber-700">
            Veri işleme ve silme ayrıntıları <span aria-hidden="true">↗</span>
          </Link>
        </div>
      </div>
    </aside>
  );
}

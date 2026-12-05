import Link from "next/link";

const sections = [
  {
    title: "Bu demo ne saklar?",
    body: "İlan başlığı ve açıklaması, yüklenen CV dosyası, çıkarılan ham metin, maskelenmiş metin, yerel embedding vektörü, puanlar ve gerekçeler saklanabilir. Dosyalar özel Supabase Storage alanında, diğer kayıtlar Supabase PostgreSQL veritabanında tutulur.",
  },
  {
    title: "Metinler nasıl işlenir?",
    body: "Metin tabanlı PDF ve DOCX dosyalarından çıkarılan metinde e-posta, bazı telefonlar, geçerli T.C. kimlik numaraları ve algılanan kişi adları maskelenmeye çalışılır. Embedding yerel Celery worker'ında üretilir. Puanlama için maskelenmiş metin Gemini API'ye gönderilir. Taranmış PDF'lerde metni okuyabilmek için orijinal PDF önce Gemini'ye gönderilir; maskeleme OCR metni elde edildikten sonra yapılır.",
  },
  {
    title: "Ne zaman silinir?",
    body: "Otomatik saklama süresi veya zamanlanmış silme yoktur. Tek CV'yi aday listesindeki silme düğmesiyle; bir ilanı ise ilan sayfasındaki silme düğmesiyle silebilirsin. İlanı silmek o ilana ait CV dosyalarını, metinleri, puanları ve işleme kayıtlarını da siler. Depolama servisi dosyayı silemezse kayıt korunur ve işlem hata verir; yeniden deneyebilirsin. Bu işlem uygulamanın aktif kayıtlarını siler; altyapı sağlayıcılarının yedek kopyaları kendi saklama döngülerine tabi olabilir. Hesap silme özelliği bu demoda bulunmuyor.",
  },
  {
    title: "Sınırlar",
    body: "Maskeleme en iyi çabadır; kimlik belirleyici her bilgiyi bulacağı garanti edilmez. Bu uygulama portfolyo demosudur, gerçek işe alım verileri için hazır olduğunu veya KVKK/GDPR uyumluluğu sağladığını iddia etmez. Demo için yalnızca sentetik CV kullan.",
  },
];

export default function PrivacyPage() {
  return (
    <div className="mx-auto max-w-3xl space-y-8">
      <Link href="/" className="text-sm font-medium text-slate-500 hover:text-teal-700">← Çalışma alanına dön</Link>
      <header className="space-y-3">
        <p className="text-xs font-bold uppercase tracking-[0.2em] text-teal-700">Şeffaflık notu</p>
        <h1 className="font-display text-4xl font-semibold tracking-tight text-slate-950 sm:text-5xl">Verin nasıl işleniyor?</h1>
        <p className="max-w-2xl leading-7 text-slate-600">Bir dosyayı yüklemeden önce aşağıdaki bilgileri oku. Bu sayfa demo davranışını açıklar; hukuki görüş veya uyumluluk belgesi değildir.</p>
      </header>
      <div className="space-y-4">
        {sections.map((section, index) => (
          <section key={section.title} className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm sm:p-7">
            <div className="mb-3 flex items-center gap-3">
              <span className="grid h-8 w-8 place-items-center rounded-xl bg-teal-50 text-sm font-bold text-teal-800">0{index + 1}</span>
              <h2 className="text-lg font-semibold text-slate-900">{section.title}</h2>
            </div>
            <p className="leading-7 text-slate-600">{section.body}</p>
          </section>
        ))}
      </div>
    </div>
  );
}

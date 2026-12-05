"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { createJob, deleteJob, listJobs, type Job } from "@/lib/api";
import { PrivacyNotice } from "./PrivacyNotice";

export default function HomePage() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [deleting, setDeleting] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    listJobs()
      .then(setJobs)
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      const job = await createJob(title, description);
      setJobs((current) => [job, ...current]);
      setTitle("");
      setDescription("");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(job: Job) {
    if (!window.confirm(`“${job.title}” ilanı ve bu ilana ait tüm CV'ler silinsin mi? Bu işlem geri alınamaz.`)) return;
    setDeleting(job.id);
    setError(null);
    try {
      await deleteJob(job.id);
      setJobs((current) => current.filter((item) => item.id !== job.id));
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setDeleting(null);
    }
  }

  return (
    <div className="space-y-9">
      <section className="relative isolate overflow-hidden rounded-[2rem] bg-[#103d36] px-6 py-9 text-white shadow-[0_24px_70px_-34px_rgba(11,61,52,0.7)] sm:px-10 sm:py-12 lg:px-14">
        <div className="absolute -right-16 -top-24 -z-10 h-80 w-80 rounded-full bg-teal-400/20 blur-3xl" />
        <div className="absolute bottom-[-7rem] right-[20%] -z-10 h-64 w-64 rounded-full bg-emerald-300/10 blur-3xl" />
        <div className="grid items-end gap-10 lg:grid-cols-[1fr_310px]">
          <div className="max-w-2xl">
            <span className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/10 px-3 py-1.5 text-[11px] font-bold uppercase tracking-[0.18em] text-teal-100"><span className="h-1.5 w-1.5 rounded-full bg-emerald-300" /> Özel demo · İnsan kontrolünde</span>
            <h1 className="font-display mt-6 text-5xl leading-[1.02] tracking-tight sm:text-6xl">İyi eşleşmeleri<br /><span className="text-teal-200">kaçırma.</span></h1>
            <p className="mt-5 max-w-xl text-base leading-7 text-teal-50/80 sm:text-lg">İlan kriterlerini belirle, CV'leri gerekçeli bir ön sıralamayla incele. Sistem karar vermez; değerlendirmene yardımcı olur.</p>
            <div className="mt-7 flex flex-wrap gap-2 text-xs font-medium text-white/80">
              {["Kriter bazlı puanlama", "Gerekçeli sonuçlar", "Yerel embedding"].map((item) => <span key={item} className="rounded-full border border-white/15 bg-white/[0.07] px-3 py-1.5">{item}</span>)}
            </div>
          </div>
          <div className="hidden rounded-3xl border border-white/15 bg-white/[0.08] p-5 backdrop-blur-sm lg:block">
            <div className="flex items-center justify-between"><span className="text-xs font-semibold text-white/70">İŞ ALANI</span><span className="rounded-full bg-emerald-300/15 px-2.5 py-1 text-[10px] font-bold uppercase tracking-wider text-emerald-100">Örnek görünüm</span></div>
            <div className="mt-6 space-y-4">
              {[["01", "Python API", "86"], ["02", "Veri servisleri", "78"], ["03", "Test otomasyonu", "71"]].map(([rank, label, score], index) => <div key={rank} className="flex items-center gap-3"><span className="w-5 text-xs font-bold text-teal-200">{rank}</span><div className="min-w-0 flex-1"><div className="mb-1.5 flex justify-between text-xs"><span className="truncate font-medium text-white">{label}</span><span className="text-white/70">{score}</span></div><div className="h-1.5 overflow-hidden rounded-full bg-white/10"><div className="h-full rounded-full bg-teal-200" style={{ width: `${Number(score)}%`, opacity: 1 - index * 0.17 }} /></div></div></div>)}
            </div>
            <p className="mt-5 border-t border-white/10 pt-4 text-[11px] leading-5 text-white/55">Bu grafik yalnızca arayüz örneğidir; gerçek aday verisi göstermez.</p>
          </div>
        </div>
      </section>

      {error && <div role="alert" className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</div>}

      <div className="grid items-start gap-6 lg:grid-cols-[0.88fr_1.12fr]">
        <section className="rounded-[1.75rem] border border-slate-200/80 bg-white p-6 shadow-[0_12px_40px_-30px_rgba(15,42,38,0.3)] sm:p-7">
          <div className="mb-6 flex items-start justify-between gap-3">
            <div><p className="text-xs font-bold uppercase tracking-[0.16em] text-teal-700">Yeni çalışma</p><h2 className="mt-2 text-2xl font-bold tracking-tight text-slate-950">İlan oluştur</h2></div>
            <span className="grid h-11 w-11 place-items-center rounded-2xl bg-teal-50 text-teal-800"><svg viewBox="0 0 24 24" fill="none" className="h-5 w-5" aria-hidden="true"><path d="M12 5v14M5 12h14" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" /></svg></span>
          </div>
          <form onSubmit={handleSubmit} className="space-y-4">
            <label className="block space-y-1.5"><span className="text-sm font-semibold text-slate-700">İlan başlığı</span><input className="w-full rounded-xl border border-slate-200 bg-slate-50/70 px-4 py-3 outline-none transition placeholder:text-slate-400 focus:border-teal-600 focus:bg-white focus:ring-4 focus:ring-teal-600/10" placeholder="Örn. Python Backend Geliştirici" value={title} onChange={(e) => setTitle(e.target.value)} required /></label>
            <label className="block space-y-1.5"><span className="text-sm font-semibold text-slate-700">İlan ve rol açıklaması</span><textarea className="min-h-36 w-full resize-y rounded-xl border border-slate-200 bg-slate-50/70 px-4 py-3 leading-6 outline-none transition placeholder:text-slate-400 focus:border-teal-600 focus:bg-white focus:ring-4 focus:ring-teal-600/10" placeholder="Sorumlulukları ve aranan nitelikleri yaz..." value={description} onChange={(e) => setDescription(e.target.value)} required /></label>
            <button type="submit" disabled={saving} className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#123f37] px-4 py-3.5 font-semibold text-white shadow-md shadow-teal-950/10 transition hover:-translate-y-0.5 hover:bg-[#0d342e] disabled:translate-y-0 disabled:opacity-50">{saving ? "İlan oluşturuluyor..." : "İlanı oluştur"}<span aria-hidden="true">→</span></button>
          </form>
          <div className="mt-5"><PrivacyNotice compact /></div>
        </section>

        <section className="rounded-[1.75rem] border border-slate-200/80 bg-white p-6 shadow-[0_12px_40px_-30px_rgba(15,42,38,0.3)] sm:p-7">
          <div className="mb-6 flex items-end justify-between gap-3">
            <div><p className="text-xs font-bold uppercase tracking-[0.16em] text-teal-700">Çalışma alanın</p><h2 className="mt-2 text-2xl font-bold tracking-tight text-slate-950">İlanların</h2></div>
            <span className="rounded-full bg-slate-100 px-3 py-1.5 text-xs font-bold text-slate-600">{jobs.length} ilan</span>
          </div>
          {loading ? <div className="space-y-3">{[1, 2].map((i) => <div key={i} className="h-24 animate-pulse rounded-2xl bg-slate-100" />)}</div> : jobs.length === 0 ? (
            <div className="grid min-h-64 place-items-center rounded-2xl border border-dashed border-slate-300 bg-slate-50/70 p-8 text-center">
              <div><span className="mx-auto grid h-12 w-12 place-items-center rounded-2xl bg-white text-2xl shadow-sm">✳</span><h3 className="mt-4 font-semibold text-slate-900">İlk ilanını oluştur</h3><p className="mx-auto mt-2 max-w-xs text-sm leading-6 text-slate-500">Rol bilgilerini ekledikten sonra kriterlerini belirleyip sentetik CV'lerle deneyebilirsin.</p></div>
            </div>
          ) : (
            <ul className="space-y-3">
              {jobs.map((job) => <li key={job.id} className="group flex items-center gap-3 rounded-2xl border border-slate-200 bg-white p-4 transition hover:border-teal-200 hover:bg-[#fbfefd] hover:shadow-sm sm:p-5">
                <Link href={`/jobs/${job.id}`} className="flex min-w-0 flex-1 items-center gap-4">
                  <span className="grid h-12 w-12 shrink-0 place-items-center rounded-2xl bg-[#eaf5f1] text-teal-800 transition group-hover:bg-[#dff1eb]"><svg viewBox="0 0 24 24" fill="none" className="h-5 w-5" aria-hidden="true"><path d="M4 7.5h16v12H4zM8 7.5V5h8v2.5M8 12h8M8 15.5h5" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" /></svg></span>
                  <span className="min-w-0"><span className="block truncate font-semibold text-slate-900">{job.title}</span><span className="mt-1 block truncate text-sm text-slate-500">{job.description}</span><span className="mt-2 block text-[11px] font-medium uppercase tracking-wider text-slate-400">{new Date(job.created_at).toLocaleDateString("tr-TR")}</span></span>
                </Link>
                <button type="button" onClick={() => handleDelete(job)} disabled={deleting === job.id} aria-label={`${job.title} ilanını sil`} title="İlanı ve içindeki tüm CV'leri sil" className="grid h-10 w-10 shrink-0 place-items-center rounded-xl text-slate-400 transition hover:bg-red-50 hover:text-red-700 disabled:opacity-40"><svg viewBox="0 0 24 24" fill="none" className="h-4 w-4" aria-hidden="true"><path d="M4 7h16M10 11v6m4-6v6M6 7l1 13h10l1-13M9 7V4h6v3" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" /></svg></button>
              </li>)}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}

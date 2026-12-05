"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import {
  getProcessingRun,
  getCandidate,
  getJob,
  getRanking,
  listCandidates,
  deleteCandidate,
  deleteJob,
  uploadCvs,
  type Candidate,
  type Job,
  type RankedCandidate,
} from "@/lib/api";
import { CriteriaSection } from "./CriteriaSection";
import { RankingSection } from "./RankingSection";
import { PrivacyNotice } from "../../PrivacyNotice";

// Durum kodlarını insan diline çevirir. Record<string, X> = Python'daki dict[str, X].
const STATUS: Record<string, { label: string; color: string }> = {
  uploaded: { label: "Yüklendi", color: "bg-slate-100 text-slate-700" },
  processing: { label: "Metin çıkarılıyor", color: "bg-amber-100 text-amber-800" },
  embedding: { label: "Embedding hazırlanıyor", color: "bg-violet-100 text-violet-800" },
  embedded: { label: "Ön sıralamaya hazır", color: "bg-green-100 text-green-800" },
  ocr_processing: { label: "OCR çalışıyor", color: "bg-amber-100 text-amber-800" },
  scoring: { label: "Puanlanıyor", color: "bg-blue-100 text-blue-800" },
  parsed: { label: "Metin çıkarıldı", color: "bg-green-100 text-green-800" },
  needs_ocr: { label: "Taranmış CV (OCR gerekli)", color: "bg-amber-100 text-amber-800" },
  scored: { label: "Puanlandı", color: "bg-blue-100 text-blue-800" },
  filtered: { label: "Zorunlu kriteri karşılamadı", color: "bg-red-100 text-red-800" },
  failed: { label: "Hata", color: "bg-red-100 text-red-800" },
};

export default function JobPage() {
  const { id } = useParams<{ id: string }>(); // adres çubuğundaki /jobs/BURASI
  const router = useRouter();
  const [job, setJob] = useState<Job | null>(null);
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [ranking, setRanking] = useState<RankedCandidate[]>([]);
  const [files, setFiles] = useState<File[]>([]);
  const [uploading, setUploading] = useState(false);
  const [deletingJob, setDeletingJob] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // { text: string; warn: boolean } = Python'daki küçük bir dataclass/TypedDict gibi.
  const [message, setMessage] = useState<{ text: string; warn: boolean } | null>(null);

  const refresh = useCallback(async () => {
    try {
      // Promise.all = Python'daki asyncio.gather(): 3 isteği aynı anda bekler.
      const [jobData, candData, rankData] = await Promise.all([
        getJob(id),
        listCandidates(id),
        getRanking(id),
      ]);
      setJob(jobData);
      setCandidates(candData);
      setRanking(rankData);
    } catch (e) {
      setError((e as Error).message);
    }
  }, [id]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  async function handleUpload() {
    setError(null);
    setMessage(null);
    setUploading(true);
    try {
      const result = await uploadCvs(id, files);
      setMessage({ text: `${result.run.total} CV kuyruğa eklendi; metinleri arka planda çıkarılıyor.`, warn: false });
      setFiles([]);
      await refresh();
      // Worker'ların ilerlemesini API'den aralıklarla al; sayfa yanıt vermeye devam eder.
      let run = result.run;
      while (run.status === "pending" || run.status === "running") {
        await new Promise((resolve) => setTimeout(resolve, 2000));
        run = await getProcessingRun(result.run.id);
        await refresh();
      }
      setMessage({
        text: `${run.total} CV işlendi: ${run.completed} başarılı, ${run.failed} hatalı.`,
        warn: run.failed > 0,
      });
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setUploading(false);
    }
  }

  async function handleDeleteJob() {
    if (!window.confirm(`“${job?.title}” ilanı ve bu ilana ait CV dosyaları, metinleri ve puanları silinsin mi? Bu işlem geri alınamaz.`)) return;
    setDeletingJob(true);
    setError(null);
    try {
      await deleteJob(id);
      router.push("/");
    } catch (err) {
      setError((err as Error).message);
      setDeletingJob(false);
    }
  }

  if (!job) {
    return error ? (
      <p className="rounded bg-red-50 p-3 text-red-700">{error}</p>
    ) : (
      <p className="text-slate-500">Yükleniyor...</p>
    );
  }

  const scoredCount = candidates.filter((c) => c.status === "scored" || c.status === "filtered").length;

  return (
    <div className="space-y-7">
      <section className="relative overflow-hidden rounded-[2rem] border border-teal-100 bg-gradient-to-br from-[#e8f5ef] via-white to-[#f3f7f5] p-6 sm:p-9">
        <div className="absolute -right-10 -top-20 h-56 w-56 rounded-full bg-teal-100/70 blur-3xl" />
        <div className="relative">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <Link href="/" className="inline-flex items-center gap-2 text-sm font-semibold text-slate-500 transition hover:text-teal-800"><span aria-hidden="true">←</span> Tüm ilanlar</Link>
            <button onClick={handleDeleteJob} disabled={deletingJob} className="rounded-xl border border-red-200 bg-white/80 px-3.5 py-2 text-sm font-semibold text-red-700 transition hover:bg-red-50 disabled:opacity-50">{deletingJob ? "Siliniyor..." : "İlanı ve verileri sil"}</button>
          </div>
          <p className="mt-7 text-xs font-bold uppercase tracking-[0.18em] text-teal-800">Aday değerlendirme alanı</p>
          <h1 className="font-display mt-2 max-w-3xl text-4xl font-semibold tracking-tight text-[#102421] sm:text-5xl">{job.title}</h1>
          <p className="mt-4 max-w-3xl whitespace-pre-wrap leading-7 text-slate-600">{job.description}</p>
          <div className="mt-6 flex flex-wrap gap-2 text-xs font-semibold text-slate-600">
            <span className="rounded-full border border-white bg-white/80 px-3 py-1.5 shadow-sm">{candidates.length} CV</span>
            <span className="rounded-full border border-white bg-white/80 px-3 py-1.5 shadow-sm">{job.criteria.length} kriter</span>
            <span className="rounded-full border border-white bg-white/80 px-3 py-1.5 shadow-sm">{ranking.length} sıralamada</span>
          </div>
        </div>
      </section>

      <CriteriaSection
        jobId={id}
        initialCriteria={job.criteria}
        scoredCount={scoredCount}
        onSaved={(updatedJob) => setJob(updatedJob)}
      />

      <section className="rounded-[1.75rem] border border-slate-200/80 bg-white p-5 shadow-[0_12px_40px_-30px_rgba(15,42,38,0.3)] sm:p-7">
        <div className="mb-5"><p className="text-xs font-bold uppercase tracking-[0.16em] text-teal-700">Yeni adaylar</p><h2 className="mt-1 text-xl font-bold tracking-tight text-slate-950">CV dosyalarını ekle</h2><p className="mt-1 text-sm text-slate-500">PDF veya DOCX · Dosya başına en fazla 10 MB</p></div>
        <label className="group flex cursor-pointer flex-col items-center justify-center rounded-2xl border border-dashed border-slate-300 bg-slate-50/80 px-5 py-8 text-center transition hover:border-teal-400 hover:bg-teal-50/40">
          <span className="grid h-12 w-12 place-items-center rounded-2xl bg-white text-teal-800 shadow-sm transition group-hover:-translate-y-0.5"><svg viewBox="0 0 24 24" fill="none" className="h-5 w-5" aria-hidden="true"><path d="M12 16V4m0 0L7.5 8.5M12 4l4.5 4.5M5 14v5h14v-5" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" /></svg></span>
          <span className="mt-3 font-semibold text-slate-800">Dosya seçmek için tıkla</span>
          <span className="mt-1 text-sm text-slate-500">Birden fazla dosyayı birlikte seçebilirsin</span>
          <input type="file" multiple accept=".pdf,.docx" onChange={(e) => setFiles(Array.from(e.target.files ?? []))} className="sr-only" />
        </label>
        {files.length > 0 && <div className="mt-3 flex flex-wrap gap-2">{files.map((file) => <span key={`${file.name}-${file.size}`} className="max-w-full truncate rounded-lg bg-teal-50 px-3 py-1.5 text-xs font-semibold text-teal-900">{file.name}</span>)}</div>}
        <div className="mt-4"><PrivacyNotice /></div>
        <button onClick={handleUpload} disabled={files.length === 0 || uploading} className="mt-4 flex w-full items-center justify-center gap-2 rounded-xl bg-[#123f37] px-4 py-3.5 font-semibold text-white shadow-md shadow-teal-950/10 transition hover:-translate-y-0.5 hover:bg-[#0d342e] disabled:translate-y-0 disabled:opacity-50 sm:w-auto sm:px-6">
          {uploading ? "CV'ler işleniyor..." : "Seçilen CV'leri yükle"}<span aria-hidden="true">→</span>
        </button>
        {/* a ? b : c  =  Python'daki  b if a else c */}
        {message && (
          <p
            className={`mt-3 rounded p-3 ${
              message.warn ? "bg-amber-50 text-amber-800" : "bg-green-50 text-green-800"
            }`}
          >
            {message.text}
            {message.warn && " Hatanın nedeni aşağıda, ilgili dosyanın altında yazıyor."}
          </p>
        )}
        {error && <p className="mt-3 rounded bg-red-50 p-3 text-red-700">{error}</p>}
      </section>

      <RankingSection
        jobId={id}
        criteriaCount={job.criteria.length}
        candidates={candidates}
        ranking={ranking}
        onScored={refresh}
      />

      <section className="rounded-[1.75rem] border border-slate-200/80 bg-white p-5 shadow-[0_12px_40px_-30px_rgba(15,42,38,0.3)] sm:p-7">
        <div className="mb-5 flex items-end justify-between"><div><p className="text-xs font-bold uppercase tracking-[0.16em] text-teal-700">Yükleme geçmişi</p><h2 className="mt-1 text-xl font-bold tracking-tight text-slate-950">Adaylar</h2></div><span className="rounded-full bg-slate-100 px-3 py-1.5 text-xs font-bold text-slate-600">{candidates.length} CV</span></div>
        {candidates.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-slate-300 bg-slate-50 p-8 text-center text-sm text-slate-500">Henüz CV eklenmedi. Demo için sentetik CV setini kullan.</div>
        ) : (
          <ul className="space-y-3">
            {candidates.map((c) => (
              <CandidateRow key={c.id} candidate={c} onDeleted={async () => { await refresh(); }} />
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

// Küçük bir bileşen = HTML döndüren fonksiyon. Python'daki yardımcı fonksiyon gibi düşün,
// tek farkı kendi state'ini taşıyabilmesi.
function CandidateRow({ candidate, onDeleted }: { candidate: Candidate; onDeleted: () => Promise<void> }) {
  const [text, setText] = useState<string | null>(null);
  const [open, setOpen] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const status = STATUS[candidate.status] ?? STATUS.uploaded;

  async function toggle() {
    if (!open && text === null) {
      const detail = await getCandidate(candidate.id);
      setText(detail.raw_text ?? "(metin yok)");
    }
    setOpen(!open);
  }

  async function remove() {
    if (!window.confirm(`${candidate.original_filename} dosyası ve puanlama kayıtları silinsin mi? Bu işlem geri alınamaz.`)) return;
    setDeleting(true);
    setError(null);
    try {
      await deleteCandidate(candidate.id);
      await onDeleted();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setDeleting(false);
    }
  }

  return (
    <li className="rounded-2xl border border-slate-200 bg-white p-4 transition hover:border-slate-300 sm:p-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex min-w-0 items-center gap-3"><span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-slate-50 text-sm font-bold text-slate-500">CV</span><span className="truncate font-semibold text-slate-800">{candidate.original_filename}</span></div>
        <div className="flex items-center gap-2"><span className={`rounded-full px-3 py-1.5 text-xs font-semibold ${status.color}`}>{status.label}</span><button type="button" onClick={remove} disabled={deleting} title="CV ve ilişkili puanları sil" className="rounded-lg px-2.5 py-1.5 text-xs font-semibold text-red-700 transition hover:bg-red-50 disabled:opacity-50">{deleting ? "Siliniyor..." : "Sil"}</button></div>
      </div>
      {candidate.error && <p className="mt-2 text-sm text-red-700">{candidate.error}</p>}
      {error && <p role="alert" className="mt-2 text-sm text-red-700">{error}</p>}
      {candidate.status !== "failed" && (
        <button onClick={toggle} className="mt-3 text-sm font-medium text-teal-800 underline decoration-teal-300 underline-offset-4">
          {open ? "Metni gizle" : "Çıkarılan metni göster"}
        </button>
      )}
      {open && (
        <pre className="mt-3 max-h-64 overflow-auto whitespace-pre-wrap rounded-xl bg-slate-50 p-4 text-sm leading-6 text-slate-700">
          {text}
        </pre>
      )}
    </li>
  );
}

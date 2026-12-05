"use client";

import { Fragment, useState } from "react";
import {
  getProcessingRun,
  downloadRankingCsv,
  ocrJob,
  prepareEmbeddings,
  scoreJob,
  type Candidate,
  type RankedCandidate,
} from "@/lib/api";

type RankingSectionProps = {
  jobId: string;
  criteriaCount: number;
  candidates: Candidate[];
  ranking: RankedCandidate[];
  onScored: () => Promise<void>;
};

export function RankingSection({
  jobId,
  criteriaCount,
  candidates,
  ranking,
  onScored,
}: RankingSectionProps) {
  const [scoring, setScoring] = useState(false);
  const [ocrRunning, setOcrRunning] = useState(false);
  const [progressLabel, setProgressLabel] = useState("Gemini ile puanlanıyor");
  const [progress, setProgress] = useState<{ done: number; total: number } | null>(null);
  const [summaryMsg, setSummaryMsg] = useState<{ text: string; warn: boolean } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [exporting, setExporting] = useState(false);
  // Hangi aday satırlarının detay gerekçeleri açık? Record<string, boolean> = dict[str, bool].
  const [openRows, setOpenRows] = useState<Record<string, boolean>>({});

  const parsedCount = candidates.filter((c) => c.status === "parsed" || c.status === "embedded").length;
  const scoredCount = candidates.filter((c) => c.status === "scored").length;
  const filteredCount = candidates.filter((c) => c.status === "filtered").length;
  const needsOcrCount = candidates.filter((c) => c.status === "needs_ocr").length;

  function toggleRow(candidateId: string) {
    setOpenRows((prev) => ({ ...prev, [candidateId]: !prev[candidateId] }));
  }

  async function exportCsv() {
    setExporting(true);
    setError(null);
    try {
      await downloadRankingCsv(jobId);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setExporting(false);
    }
  }

  async function runScoring(rescore: boolean) {
    setError(null);
    setSummaryMsg(null);
    setScoring(true);
    setProgressLabel("Gemini ile puanlanıyor");

    const totalTarget = rescore ? parsedCount + scoredCount + filteredCount : parsedCount;
    let totalScored = 0;
    let totalFailed = 0;
    let embeddingFailures = 0;
    setProgress({ done: 0, total: totalTarget });

    try {
      setProgressLabel("Yerel embedding'ler hazırlanıyor");
      let embeddingRun = await prepareEmbeddings(jobId, rescore);
      setProgress({ done: 0, total: embeddingRun.total });
      while (embeddingRun.status === "pending" || embeddingRun.status === "running") {
        await new Promise((resolve) => setTimeout(resolve, 1500));
        embeddingRun = await getProcessingRun(embeddingRun.id);
        setProgress({
          done: embeddingRun.completed + embeddingRun.failed,
          total: embeddingRun.total,
        });
        await onScored();
      }
      embeddingFailures = embeddingRun.failed;

      setProgressLabel("Gemini ile puanlanıyor");
      let run = await scoreJob(jobId, { rescore });
      setProgress({ done: 0, total: run.total });
      while (run.status === "pending" || run.status === "running") {
        await new Promise((resolve) => setTimeout(resolve, 2000));
        run = await getProcessingRun(run.id);
        totalScored = run.completed;
        totalFailed = run.failed;
        setProgress({ done: run.completed + run.failed, total: run.total });
        await onScored();
      }
      totalScored = run.completed;
      totalFailed = run.failed;
      await onScored();

      const embeddingWarning = embeddingFailures > 0
        ? ` ${embeddingFailures} CV için benzerlik hesaplanamadı; puanlama yine de tamamlandı.`
        : "";
      setSummaryMsg({
        text: `${totalScored} aday puanlandı${totalFailed > 0 ? `, ${totalFailed} aday hata aldı` : ""}.${embeddingWarning}`,
        warn: totalFailed > 0 || embeddingFailures > 0,
      });
    } catch (err) {
      // İlk gruplar bitmişken sonraki grupta hata olursa kullanıcıya ne kadarının bittiğini de göster.
      const donePrefix = totalScored > 0 ? `${totalScored} aday puanlandıktan sonra durdu: ` : "";
      setError(`${donePrefix}${(err as Error).message}`);
    } finally {
      setScoring(false);
      setProgress(null);
    }
  }

  async function runOcr() {
    setError(null);
    setSummaryMsg(null);
    setOcrRunning(true);
    setProgressLabel("Gemini OCR çalışıyor");
    setProgress({ done: 0, total: needsOcrCount });
    let succeeded = 0;
    let failed = 0;
    try {
      let run = await ocrJob(jobId);
      setProgress({ done: 0, total: run.total });
      while (run.status === "pending" || run.status === "running") {
        await new Promise((resolve) => setTimeout(resolve, 2000));
        run = await getProcessingRun(run.id);
        succeeded = run.completed;
        failed = run.failed;
        setProgress({ done: run.completed + run.failed, total: run.total });
        await onScored();
      }
      succeeded = run.completed;
      failed = run.failed;
      await onScored();
      setSummaryMsg({
        text: `OCR tamamlandı: ${succeeded} CV metne çevrildi${failed ? `, ${failed} hata aldı` : ""}.`,
        warn: failed > 0,
      });
    } catch (err) {
      setError(`${succeeded} CV metne çevrildikten sonra durdu: ${(err as Error).message}`);
    } finally {
      setOcrRunning(false);
      setProgress(null);
    }
  }

  const busy = scoring || ocrRunning;
  const canScoreNew = !busy && criteriaCount > 0 && parsedCount > 0;
  const scoredCandidatesCount = scoredCount + filteredCount;
  const canRescore = !busy && criteriaCount > 0 && scoredCandidatesCount > 0;

  return (
    <section className="space-y-5 rounded-[1.75rem] border border-slate-200/80 bg-white p-5 shadow-[0_12px_40px_-30px_rgba(15,42,38,0.3)] sm:p-7">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-teal-700">Sonuçlar</p>
          <h2 className="mt-1 text-xl font-bold tracking-tight text-slate-950">Puanlama ve sıralama</h2>
          <p className="mt-1 text-sm leading-6 text-slate-500">
            {parsedCount} aday puan bekliyor · {scoredCount} aday sıralamada
            {filteredCount > 0 && ` · ${filteredCount} aday zorunlu kriter filtresinde`}
            {needsOcrCount > 0 && ` · ${needsOcrCount} taranmış CV (OCR gerekli)`}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Puanlama kuyruğu embedding benzerliğine göre sıralanır; tüm seçilen adaylar Gemini ile puanlanır.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button type="button" onClick={exportCsv} disabled={exporting || ranking.length === 0} className="rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm font-semibold text-slate-700 shadow-sm transition hover:border-teal-300 hover:bg-teal-50/40 disabled:opacity-50">
            {exporting ? "CSV hazırlanıyor..." : "CSV indir"}
          </button>
          <button
            type="button"
            onClick={() => runScoring(false)}
            disabled={!canScoreNew}
            className="rounded-xl bg-[#123f37] px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-[#0d342e] disabled:opacity-50"
          >
            {scoring
              ? "Puanlanıyor..."
              : ocrRunning
                ? "OCR sürüyor..."
                : parsedCount > 0
                  ? `Puanla (${parsedCount})`
                  : "Puanla"}
          </button>

          {scoredCandidatesCount > 0 && (
            <button
              type="button"
              onClick={() => runScoring(true)}
              disabled={!canRescore}
              className="rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm font-semibold text-slate-700 transition hover:border-teal-300 hover:bg-teal-50/40 disabled:opacity-50"
            >
              Tümünü yeniden puanla
            </button>
          )}
          {needsOcrCount > 0 && (
            <button
              type="button"
              onClick={runOcr}
              disabled={busy}
              className="rounded-xl border border-amber-200 bg-amber-50 px-3 py-2.5 text-sm font-semibold text-amber-900 transition hover:bg-amber-100 disabled:opacity-50"
            >
              {ocrRunning ? "OCR yapılıyor..." : `Taranmış CV'leri oku (${needsOcrCount})`}
            </button>
          )}
        </div>
      </div>

      {criteriaCount === 0 && (
        <p className="rounded-2xl border border-dashed border-slate-300 bg-slate-50 p-4 text-sm text-slate-600">
          Puanlamayı başlatmak için önce yukarıdan en az bir kriter kaydedin.
        </p>
      )}

      {progress && (
        <div className="rounded-2xl border border-teal-200 bg-teal-50 p-4 text-sm font-medium text-teal-900">
          {progressLabel}: {progress.done} / {progress.total} aday tamamlandı...
        </div>
      )}

      {summaryMsg && (
        <p
          className={`rounded-2xl border p-4 text-sm ${
            summaryMsg.warn ? "border-amber-200 bg-amber-50 text-amber-900" : "border-emerald-200 bg-emerald-50 text-emerald-900"
          }`}
        >
          {summaryMsg.text}
          {summaryMsg.warn && " Hatanın ayrıntısı aşağıdaki aday listesinde görünür."}
        </p>
      )}

      {error && <p role="alert" className="rounded-2xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">{error}</p>}

      {ranking.length === 0 ? (
        <p className="rounded-2xl border border-dashed border-slate-300 bg-slate-50 p-5 text-sm leading-6 text-slate-500">
          {filteredCount > 0
            ? "Zorunlu kriter filtresini geçen aday yok. Filtrelenen adayların gerekçeleri aşağıdaki listede görünür."
            : 'Henüz puanlanmış aday yok. Kriterleri kaydedip "Puanla" düğmesine basın.'}
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-[#f4f8f6] text-[11px] font-bold uppercase tracking-wider text-slate-500">
                <th className="px-3 py-2">#</th>
                <th className="px-3 py-2">Aday (CV)</th>
                <th className="px-3 py-2">Toplam Puan</th>
                <th className="px-3 py-2">Özet Gerekçe</th>
                <th className="px-3 py-2 text-right">Detay</th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {ranking.map((row) => {
                const isOpen = !!openRows[row.candidate_id];
                return (
                  <Fragment key={row.candidate_id}>
                    <tr className="transition hover:bg-teal-50/40">
                      <td className="px-3 py-3 font-semibold text-slate-700">{row.rank}</td>
                      <td className="px-3 py-3 font-medium text-slate-900">
                        {row.original_filename}
                      </td>
                      <td className="px-3 py-3 whitespace-nowrap">
                        <span className="rounded-lg bg-teal-50 px-2.5 py-1.5 font-bold text-teal-900">
                          {row.total_score.toFixed(1)} / 100
                        </span>
                      </td>
                      <td className="px-3 py-3 text-slate-600">
                        {row.summary ?? "—"}
                      </td>
                      <td className="px-3 py-3 text-right whitespace-nowrap">
                        <button
                          type="button"
                          onClick={() => toggleRow(row.candidate_id)}
                          className="font-semibold text-teal-800 underline decoration-teal-300 underline-offset-4"
                        >
                          {isOpen ? "Gizle" : "Kriter puanları"}
                        </button>
                      </td>
                    </tr>

                    {isOpen && (
                      <tr className="bg-slate-50/70">
                        <td colSpan={5} className="px-4 py-3">
                          <div className="space-y-2">
                            {row.criterion_scores.map((cs) => (
                              <div
                                key={cs.criterion}
                                className="rounded-xl border border-slate-200 bg-white p-4"
                              >
                                <div className="flex flex-wrap items-center justify-between gap-2">
                                  <span className="font-medium text-slate-900">
                                    {cs.criterion}{" "}
                                    <span className="text-xs font-normal text-slate-500">
                                      (ağırlık: {cs.weight}/5)
                                    </span>
                                  </span>
                                  <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-800">
                                    {cs.score} / {cs.max}
                                  </span>
                                </div>
                                <p className="mt-1 text-sm text-slate-600">{cs.rationale}</p>
                              </div>
                            ))}
                          </div>
                        </td>
                      </tr>
                    )}
                  </Fragment>
                );
              })}
            </tbody>
          </table>
          <p className="mt-3 text-xs text-slate-500">
            Not: Sistem karar vermez, ön eleme sıralaması önerir. Son karar her zaman İK uzmanındadır.
          </p>
        </div>
      )}
    </section>
  );
}

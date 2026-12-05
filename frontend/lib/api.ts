// Backend ile konuşan tek yer. Sayfalar fetch'i doğrudan kullanmaz, buradaki fonksiyonları çağırır.
import { getSession, refreshSession, saveSession } from "@/lib/auth";

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

// --- Tipler ---------------------------------------------------------------
// TypeScript'te `type`, Python'daki Pydantic modeline benzer ama sadece
// "bu veri şöyle görünür" diye yazım sırasında kontrol sağlar; çalışırken bir şey doğrulamaz.
// `string | null` = Python'daki `str | None`.

export type Criterion = {
  name: string;
  description: string;
  weight: number; // 1-5
  required?: boolean;
};

export type Job = {
  id: string;
  title: string;
  description: string;
  criteria: Criterion[];
  created_at: string;
};

export type Candidate = {
  id: string;
  job_id: string;
  original_filename: string;
  status: string; // uploaded | processing | parsed | embedded | needs_ocr | scoring | scored | filtered | failed
  error: string | null;
  created_at: string;
};

export type CandidateDetail = Candidate & { raw_text: string | null };

export type UploadResult = {
  run: { id: string; status: string; total: number; completed: number; failed: number };
  candidates: Candidate[];
};

export type ProcessingRun = UploadResult["run"] & { job_id: string };

export type CriterionScore = {
  criterion: string;
  score: number;
  max: number;
  weight: number;
  rationale: string;
};

export type RankedCandidate = {
  rank: number;
  candidate_id: string;
  original_filename: string;
  total_score: number;
  summary: string | null;
  criterion_scores: CriterionScore[];
};

// --- Ortak istek fonksiyonu -----------------------------------------------
// `<T>` "dönen verinin tipi şu olacak" demek (Python'daki Generic / TypeVar gibi).
// `async/await` Python'dakiyle aynı mantık: ağ cevabını beklerken sayfa donmaz.

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    const session = getSession();
    const headers = new Headers(init?.headers);
    if (session?.access_token) headers.set("Authorization", `Bearer ${session.access_token}`);
    res = await fetch(`${API_URL}${path}`, { ...init, headers });
    if (res.status === 401 && session) {
      try {
        const renewed = await refreshSession(session);
        saveSession(renewed);
        headers.set("Authorization", `Bearer ${renewed.access_token}`);
        res = await fetch(`${API_URL}${path}`, { ...init, headers });
      } catch {
        saveSession(null);
      }
    }
  } catch {
    // Not: backend 500 verdiğinde de tarayıcı buraya düşer (hata cevabında CORS başlığı olmaz).
    throw new Error(
      "Sunucuya ulaşılamıyor ya da sunucu çöktü. Backend çalışıyor mu? (docker compose up -d) " +
        "Ayrıntı için: docker compose logs backend",
    );
  }
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    const detail = body?.detail;
    // FastAPI 422 doğrulama hataları detail alanını liste olarak döner: [{ msg: "..." }].
    const message =
      typeof detail === "string"
        ? detail
        : Array.isArray(detail) && typeof detail[0]?.msg === "string"
          ? detail[0].msg
          : `Sunucu hatası (${res.status})`;
    throw new Error(message);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

// --- API fonksiyonları ----------------------------------------------------

export const listJobs = () => request<Job[]>("/jobs");

export const getJob = (id: string) => request<Job>(`/jobs/${id}`);

export const createJob = (title: string, description: string) =>
  request<Job>("/jobs", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title, description, criteria: [] }),
  });

export const deleteJob = (id: string) =>
  request<void>(`/jobs/${id}`, { method: "DELETE" });

export const deleteCandidate = (id: string) =>
  request<void>(`/candidates/${id}`, { method: "DELETE" });

export const updateCriteria = (jobId: string, criteria: Criterion[]) =>
  request<Job>(`/jobs/${jobId}/criteria`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(criteria),
  });

export const listCandidates = (jobId: string) =>
  request<Candidate[]>(`/jobs/${jobId}/candidates`);

export const getProcessingRun = (runId: string) =>
  request<ProcessingRun>(`/runs/${runId}`);

export const ocrJob = (jobId: string) =>
  request<ProcessingRun>(`/jobs/${jobId}/ocr`, { method: "POST" });

export const prepareEmbeddings = (jobId: string, rescore = false) =>
  request<ProcessingRun>(
    `/jobs/${jobId}/embeddings${rescore ? "?rescore=true" : ""}`,
    { method: "POST" },
  );

export const getCandidate = (id: string) =>
  request<CandidateDetail>(`/candidates/${id}`);

export function scoreJob(
  jobId: string,
  options: { rescore?: boolean } = {},
) {
  // URLSearchParams = Python'daki urllib.parse.urlencode({...}) gibi query string üretir.
  const params = new URLSearchParams();
  if (options.rescore) params.set("rescore", "true");
  const query = params.toString();
  return request<ProcessingRun>(
    `/jobs/${jobId}/score${query ? `?${query}` : ""}`,
    { method: "POST" },
  );
}

export const getRanking = (jobId: string) =>
  request<RankedCandidate[]>(`/jobs/${jobId}/ranking`);

export async function downloadRankingCsv(jobId: string) {
  let session = getSession();
  const send = () => fetch(`${API_URL}/jobs/${jobId}/ranking.csv`, {
    headers: session?.access_token ? { Authorization: `Bearer ${session.access_token}` } : {},
  });
  let response = await send();
  if (response.status === 401 && session) {
    session = await refreshSession(session);
    saveSession(session);
    response = await send();
  }
  if (!response.ok) throw new Error("CSV indirilemedi.");
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = `ranking-${jobId}.csv`;
  link.click();
  URL.revokeObjectURL(url);
}

export function uploadCvs(jobId: string, files: File[]) {
  // Dosya gönderirken JSON değil FormData kullanılır.
  // Content-Type'ı elle YAZMA: tarayıcı kendisi doğru değeri ekler.
  const form = new FormData();
  for (const f of files) form.append("files", f); // aynı isimle birden çok dosya
  return request<UploadResult>(`/jobs/${jobId}/candidates`, {
    method: "POST",
    body: form,
  });
}

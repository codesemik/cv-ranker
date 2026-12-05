const AUTH_URL = process.env.NEXT_PUBLIC_SUPABASE_URL ?? "http://localhost:54321";
const ANON_KEY = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY ?? "";
const STORAGE_KEY = "cv-ranker-auth";

export type AuthSession = { access_token: string; refresh_token: string; user: { email?: string } };

export function getSession(): AuthSession | null {
  if (typeof window === "undefined") return null;
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) ?? "null") as AuthSession | null;
  } catch {
    return null;
  }
}

export function saveSession(session: AuthSession | null) {
  if (typeof window === "undefined") return;
  if (session) localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
  else localStorage.removeItem(STORAGE_KEY);
}

export async function authRequest(path: string, email: string, password: string) {
  if (!ANON_KEY) throw new Error("NEXT_PUBLIC_SUPABASE_ANON_KEY frontend ortamında eksik.");
  const response = await fetch(`${AUTH_URL}/auth/v1${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", apikey: ANON_KEY },
    body: JSON.stringify({ email, password }),
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.msg ?? body.message ?? body.error_description ?? "Giriş başarısız.");
  return body as AuthSession;
}

export function refreshSession(session: AuthSession) {
  if (!ANON_KEY) throw new Error("NEXT_PUBLIC_SUPABASE_ANON_KEY frontend ortamında eksik.");
  return fetch(`${AUTH_URL}/auth/v1/token?grant_type=refresh_token`, {
    method: "POST",
    headers: { "Content-Type": "application/json", apikey: ANON_KEY },
    body: JSON.stringify({ refresh_token: session.refresh_token }),
  }).then(async (response) => {
    const body = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error("Oturum yenilenemedi.");
    return body as AuthSession;
  });
}

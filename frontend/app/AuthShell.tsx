"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { authRequest, getSession, saveSession, type AuthSession } from "@/lib/auth";
import { PrivacyNotice } from "./PrivacyNotice";

const ALLOW_SIGNUP = process.env.NEXT_PUBLIC_ALLOW_SIGNUP !== "false";

export function AuthShell({ children }: { children: React.ReactNode }) {
  const [session, setSession] = useState<AuthSession | null>(null);
  const [ready, setReady] = useState(false);
  const [signup, setSignup] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setSession(getSession());
    setReady(true);
  }, []);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const result = await authRequest(signup ? "/signup" : "/token?grant_type=password", email, password);
      if (!result.access_token) {
        setError("Hesap oluşturuldu. E-posta doğrulamasını tamamlayıp giriş yap.");
      } else {
        saveSession(result);
        setSession(result);
      }
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-[#f8faf9]/90 backdrop-blur-xl">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-5 py-3.5 sm:px-8">
          <Link href="/" className="group flex items-center gap-3">
            <span className="grid h-10 w-10 place-items-center rounded-2xl bg-[#113d36] text-white shadow-md shadow-teal-950/10 transition group-hover:-rotate-3">
              <svg viewBox="0 0 24 24" fill="none" className="h-5 w-5" aria-hidden="true"><path d="M5 18V6h4.5c2.1 0 3.5 1.2 3.5 3.1 0 1.8-1.4 3-3.5 3H5m8 5 6-12 5 12m-9-3h7" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" /></svg>
            </span>
            <span>
              <span className="block text-[15px] font-bold tracking-tight text-slate-950">CV Ranker</span>
              <span className="block text-[10px] font-semibold uppercase tracking-[0.18em] text-slate-500">İşe alım çalışma alanı</span>
            </span>
          </Link>
          <div className="flex items-center gap-3">
            <Link href="/privacy" className="hidden text-sm font-medium text-slate-600 transition hover:text-teal-800 sm:inline">Veri bilgilendirmesi</Link>
            {session && <><span className="hidden h-5 w-px bg-slate-200 sm:block" /><button className="rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-sm font-semibold text-slate-700 shadow-sm transition hover:border-slate-300 hover:bg-slate-50" onClick={() => { saveSession(null); setSession(null); }}>Çıkış yap</button></>}
          </div>
        </div>
      </header>
      <main className="mx-auto min-h-[calc(100vh-140px)] max-w-6xl px-5 py-8 sm:px-8 sm:py-12">
        {!ready ? <p className="text-slate-500">Yükleniyor...</p> : session ? children : (
          <div className="mx-auto grid max-w-5xl items-center gap-10 lg:grid-cols-[1.1fr_0.9fr]">
            <div className="space-y-7">
              <span className="inline-flex items-center gap-2 rounded-full border border-teal-200 bg-white/80 px-3.5 py-1.5 text-xs font-bold uppercase tracking-[0.14em] text-teal-800 shadow-sm"><span className="h-2 w-2 rounded-full bg-teal-500" /> Özel demo alanı</span>
              <div className="space-y-4">
                <h1 className="font-display max-w-xl text-5xl leading-[1.05] tracking-tight text-[#102421] sm:text-6xl">İyi adayları, <span className="text-teal-700">daha net</span> gör.</h1>
                <p className="max-w-xl text-lg leading-8 text-slate-600">İlan kriterlerini düzenle, CV'leri gerekçeli bir ön sıralamayla incele. Son karar her zaman sende.</p>
              </div>
              <div className="grid max-w-lg grid-cols-3 gap-3">
                {["Kriter bazlı", "Gerekçeli", "İnsan kontrolünde"].map((item, i) => <div key={item} className="rounded-2xl border border-white bg-white/75 p-3.5 shadow-sm"><span className="mb-2 grid h-7 w-7 place-items-center rounded-lg bg-teal-50 text-xs font-bold text-teal-800">0{i + 1}</span><span className="text-xs font-semibold leading-4 text-slate-700">{item}</span></div>)}
              </div>
              <div className="max-w-xl"><PrivacyNotice compact /></div>
            </div>
            <section className="rounded-[2rem] border border-white bg-white p-6 shadow-[0_24px_80px_-32px_rgba(15,57,51,0.28)] sm:p-8">
              <div className="mb-7 flex items-start justify-between">
                <div><p className="text-xs font-bold uppercase tracking-[0.18em] text-teal-700">Hoş geldin</p><h2 className="mt-2 text-2xl font-bold tracking-tight text-slate-950">{signup && ALLOW_SIGNUP ? "Hesabını oluştur" : "Çalışma alanına gir"}</h2></div>
                <span className="grid h-11 w-11 place-items-center rounded-2xl bg-[#edf7f4] text-teal-800"><svg viewBox="0 0 24 24" fill="none" className="h-5 w-5" aria-hidden="true"><path d="M12 3 5 6v5c0 4.5 2.8 7.7 7 10 4.2-2.3 7-5.5 7-10V6l-7-3Z" stroke="currentColor" strokeWidth="1.6"/><path d="m9 12 2 2 4-4" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"/></svg></span>
              </div>
              <form onSubmit={submit} className="space-y-4">
                <label className="block space-y-1.5"><span className="text-sm font-semibold text-slate-700">E-posta</span><input className="w-full rounded-xl border border-slate-200 bg-slate-50/70 px-4 py-3 outline-none transition placeholder:text-slate-400 focus:border-teal-600 focus:bg-white focus:ring-4 focus:ring-teal-600/10" type="email" autoComplete="email" placeholder="ornek@eposta.com" value={email} onChange={(e) => setEmail(e.target.value)} required /></label>
                <label className="block space-y-1.5"><span className="text-sm font-semibold text-slate-700">Şifre</span><input className="w-full rounded-xl border border-slate-200 bg-slate-50/70 px-4 py-3 outline-none transition placeholder:text-slate-400 focus:border-teal-600 focus:bg-white focus:ring-4 focus:ring-teal-600/10" type="password" autoComplete={signup && ALLOW_SIGNUP ? "new-password" : "current-password"} placeholder="En az 8 karakter" minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} required /></label>
                <button className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#123f37] px-4 py-3.5 font-semibold text-white shadow-lg shadow-teal-950/15 transition hover:-translate-y-0.5 hover:bg-[#0d342e] disabled:translate-y-0 disabled:opacity-50" disabled={busy}>{busy ? "Bekle..." : signup && ALLOW_SIGNUP ? "Hesap oluştur" : "Giriş yap"}<span aria-hidden="true">→</span></button>
              </form>
              {error && <p className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">{error}</p>}
              {ALLOW_SIGNUP && <button className="mt-5 w-full text-sm font-medium text-slate-600 hover:text-teal-800" onClick={() => { setSignup(!signup); setError(null); }}>{signup ? "Hesabın var mı? Giriş yap" : "Yeni misin? Hesap oluştur"}</button>}
              {!ALLOW_SIGNUP && <p className="mt-5 text-center text-xs leading-5 text-slate-500">Bu demo davetli erişimine açıktır. Hesap oluşturma kapalıdır.</p>}
            </section>
          </div>
        )}
      </main>
      <footer className="border-t border-slate-200/80 bg-white/60">
        <div className="mx-auto flex max-w-6xl flex-col gap-2 px-5 py-5 text-xs text-slate-500 sm:flex-row sm:items-center sm:justify-between sm:px-8"><span>CV Ranker · İnsan kontrolünde aday ön sıralaması</span><Link href="/privacy" className="font-medium hover:text-teal-800">Veri işleme ve silme bilgilendirmesi</Link></div>
      </footer>
    </>
  );
}

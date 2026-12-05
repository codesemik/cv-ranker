"use client";

import { useEffect, useState } from "react";
import { updateCriteria, type Criterion, type Job } from "@/lib/api";

// Props = Python'daki fonksiyon parametreleri gibi; üst bileşen (JobPage) veriyi buradan geçirir.
type CriteriaSectionProps = {
  jobId: string;
  initialCriteria: Criterion[];
  scoredCount: number;
  onSaved: (updatedJob: Job) => void;
};

export function CriteriaSection({
  jobId,
  initialCriteria,
  scoredCount,
  onSaved,
}: CriteriaSectionProps) {
  const [criteria, setCriteria] = useState<Criterion[]>(initialCriteria);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [savedNotice, setSavedNotice] = useState<string | null>(null);

  // Üst bileşendeki ilan yenilenince yerel listeyi eşitle.
  useEffect(() => {
    setCriteria(initialCriteria);
  }, [initialCriteria]);

  function addRow() {
    setSavedNotice(null);
    setError(null);
    // [...criteria, yeni] = Python'daki criteria + [yeni] (mevcut listeyi yerinde değiştirmeyiz).
    setCriteria([...criteria, { name: "", description: "", weight: 3 }]);
  }

  function removeRow(index: number) {
    setSavedNotice(null);
    setError(null);
    // filter((_, i) => i !== index) = Python'daki [c for i, c in enumerate(criteria) if i != index]
    setCriteria(criteria.filter((_, i) => i !== index));
  }

  // Kriter listesinde tek bir satırın tek bir alanını günceller.
  // `Partial<Criterion>` = Python'daki tüm alanları opsiyonel olan TypedDict gibi.
  function updateRow(index: number, patch: Partial<Criterion>) {
    setSavedNotice(null);
    setCriteria(
      criteria.map((item, i) => (i === index ? { ...item, ...patch } : item)),
    );
  }

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSavedNotice(null);

    const cleaned = criteria.map((c) => ({
      name: c.name.trim(),
      description: c.description.trim(),
      weight: c.weight,
      required: c.required ?? false,
    }));

    if (cleaned.some((c) => c.name.length === 0)) {
      setError("Her kriterin bir adı olmalı (boş satırları doldurun ya da kaldırın).");
      return;
    }

    // Set = Python'daki set(); benzersiz kriter adı kontrolü.
    const names = new Set(cleaned.map((c) => c.name.toLowerCase()));
    if (names.size !== cleaned.length) {
      setError("Kriter adları benzersiz olmalı.");
      return;
    }

    setSaving(true);
    try {
      const updated = await updateCriteria(jobId, cleaned);
      onSaved(updated);
      setSavedNotice(
        scoredCount > 0
          ? "Kriterler kaydedildi. Mevcut puanları güncellemek için aşağıdan yeniden puanlayabilirsiniz."
          : "Kriterler kaydedildi.",
      );
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <section className="space-y-5 rounded-[1.75rem] border border-slate-200/80 bg-white p-5 shadow-[0_12px_40px_-30px_rgba(15,42,38,0.3)] sm:p-7">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-teal-700">Puanlama rubriği</p>
          <h2 className="mt-1 text-xl font-bold tracking-tight text-slate-950">Değerlendirme kriterleri</h2>
          <p className="mt-1 max-w-2xl text-sm leading-6 text-slate-500">
            Her kriter 0–5 arası puanlanır; zorunlu kriter 3'ün altındaysa aday sıralamaya alınmaz.
          </p>
        </div>
        <button
          type="button"
          onClick={addRow}
          className="shrink-0 rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm font-semibold text-slate-700 shadow-sm transition hover:border-teal-300 hover:bg-teal-50/50"
        >
          + Kriter ekle
        </button>
      </div>

      <form onSubmit={handleSave} className="space-y-3">
        {criteria.length === 0 ? (
          <p className="rounded-2xl border border-dashed border-slate-300 bg-slate-50 p-5 text-sm text-slate-600">
            Henüz kriter yok. Puanlama için &quot;+ Kriter ekle&quot; ile en az bir kriter ekleyin.
          </p>
        ) : (
          <div className="space-y-2">
            {criteria.map((c, index) => (
              <div
                key={index}
                className="grid gap-3 rounded-2xl border border-slate-200 bg-[#f9fbfa] p-4 sm:grid-cols-12 sm:items-start"
              >
                <div className="sm:col-span-3">
                  <label className="mb-1 block text-xs font-medium text-slate-600">
                    Kriter adı
                  </label>
                  <input
                    type="text"
                    value={c.name}
                    onChange={(e) => updateRow(index, { name: e.target.value })}
                    placeholder="ör. Python & FastAPI"
                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm outline-none transition focus:border-teal-600 focus:ring-4 focus:ring-teal-600/10"
                    required
                  />
                </div>

                <div className="sm:col-span-4">
                  <label className="mb-1 block text-xs font-medium text-slate-600">
                    Açıklama (isteğe bağlı)
                  </label>
                  <input
                    type="text"
                    value={c.description}
                    onChange={(e) => updateRow(index, { description: e.target.value })}
                    placeholder="ör. En az 3 yıl backend API geliştirme"
                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm outline-none transition focus:border-teal-600 focus:ring-4 focus:ring-teal-600/10"
                  />
                </div>

                <div className="sm:col-span-2">
                  <label className="mb-1 block text-xs font-medium text-slate-600">
                    Ağırlık (1–5)
                  </label>
                  <select
                    value={c.weight}
                    onChange={(e) => updateRow(index, { weight: Number(e.target.value) })}
                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm outline-none transition focus:border-teal-600 focus:ring-4 focus:ring-teal-600/10"
                  >
                    <option value={1}>1 - Düşük</option>
                    <option value={2}>2 - Az</option>
                    <option value={3}>3 - Orta</option>
                    <option value={4}>4 - Yüksek</option>
                    <option value={5}>5 - Kritik</option>
                  </select>
                </div>

                <label className="flex items-center gap-2 text-sm text-slate-700 sm:col-span-2 sm:pt-6">
                  <input
                    type="checkbox"
                    checked={c.required ?? false}
                    onChange={(e) => updateRow(index, { required: e.target.checked })}
                    className="h-4 w-4 rounded border-slate-300"
                  />
                  Zorunlu kriter
                </label>

                <div className="flex items-end sm:col-span-1 sm:pt-5">
                  <button
                    type="button"
                    onClick={() => removeRow(index)}
                    className="w-full rounded-xl border border-red-200 bg-white px-2.5 py-2.5 text-xs font-semibold text-red-700 transition hover:bg-red-50"
                  >
                    Sil
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}

        <div className="flex items-center gap-3">
          <button
            type="submit"
            disabled={saving}
            className="rounded-xl bg-[#123f37] px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-[#0d342e] disabled:opacity-50"
          >
            {saving ? "Kaydediliyor..." : "Kriterleri kaydet"}
          </button>
        </div>
      </form>

      {savedNotice && (
        <p className="mt-3 rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-900">{savedNotice}</p>
      )}
      {error && <p role="alert" className="mt-3 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-800">{error}</p>}
    </section>
  );
}

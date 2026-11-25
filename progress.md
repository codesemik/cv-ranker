# CV Ranker: Proje İlerleme Dosyası

> Son güncelleme: 25 Kasım 2026 Durum: **Planlama tamamlandı, kodlamaya başlanmadı**

---

## 1. Proje Özeti

**Problem:** Bir İK uzmanının önünde 800 CV var. Hepsini elle incelemek en iyi senaryoda yaklaşık 1 hafta sürüyor.

**Çözüm:** İK uzmanı iş ilanını ve kriterleri girer, CV'leri toplu yükler. Sistem her CV'yi AI destekli olarak puanlar, gerekçesiyle birlikte sıralı bir liste sunar.

**Hedef:** GitHub deposunda portfolyo projesi olarak sergilemek ve iş bulmak için kullanmak.

**Temel ilke:** Sistem karar vermez, **sıralama önerir**. Son karar her zaman insandadır.

---

## 2. Temel Akış

1. İK uzmanı iş ilanını girer ve kriterleri belirler (zorunlu şartlar, tercih edilenler, ağırlıklar).
2. Toplu CV yükler (PDF/DOCX, ~800 adet).
3. Sistem CV'leri metne çevirir ve yapılandırılmış veriye dönüştürür (deneyim yılı, beceriler, eğitim vb.).
4. Her CV'ye puan ve **gerekçe** üretilir.
5. Sıralı tablo çıkar: filtreleme, CV'leri yan yana görme, CSV'ye aktarma.

---

## 3. Puanlama Yaklaşımı (Hibrit)

Tek bir "0-100 puan ver" prompt'u tutarsız sonuç verir. Bunun yerine üç katmanlı yaklaşım kullanılacak:

|Katman|Yöntem|Amaç|
|---|---|---|
|1|**Sert filtreler** (kural bazlı)|Zorunlu şartı sağlamayanları ele (ör. "en az 3 yıl Python")|
|2|**Embedding benzerliği**|İlan ile CV arasındaki anlamsal yakınlıkla hızlı ve ucuz ön sıralama|
|3|**LLM rubrik puanlaması**|Her kriter için ayrı puan (ör. 0-5) ve kısa gerekçe; çıktı JSON, **toplam puanı kod hesaplar**|

Her puanın yanında "neden bu puanı aldı" açıklaması bulunacak.

---

## 4. Kesinleşen Teknoloji Yığını

|Katman|Seçim|Not|
|---|---|---|
|Backend|Python + FastAPI|Kullanıcı seçimi|
|Frontend|Next.js + Tailwind + shadcn/ui|Kullanıcı seçimi|
|Veritabanı|Supabase (PostgreSQL)|Kullanıcı seçimi|
|Vektör arama|pgvector (Supabase içinde)|Ek servis gerekmez|
|Kimlik doğrulama|Supabase Auth||
|Dosya depolama|Supabase Storage|CV dosyaları burada|
|ORM / migration|SQLAlchemy + Alembic||
|Arka plan işleri|Celery + Redis|800 CV'yi paralel ve hata toleranslı işlemek için|
|CV metin çıkarma|PyMuPDF + python-docx||
|Taranmış CV (OCR)|Claude PDF/görsel girişi|Tesseract kurulumu gerekmez|
|LLM|Claude Haiku (bilgi çıkarma) + Sonnet (puanlama)|Maliyet/kalite dengesi|
|Embedding|multilingual-e5 (sentence-transformers)|Türkçe destekli, yerelde çalışır, veri dışarı çıkmaz|
|Yapılandırılmış çıktı|Pydantic|Puanlama JSON'u doğrulanır|
|PII maskeleme|Presidio + özel Türkçe regex|TC kimlik no, telefon, e-posta, isim|
|Paketleme|Docker Compose|Backend, worker, Redis tek komutla kalkar|
|Canlı demo|Vercel (frontend) + Railway/Render (backend)|Ücretsiz katmanlar|
|Test|pytest + Playwright|Birkaç uçtan uca test|
|CI|GitHub Actions|Her push'ta testler çalışır|

---

## 5. Mimari

```
Next.js ──► FastAPI ──► Supabase Storage (CV dosyası)
                │
                └──► Redis kuyruğu ──► Celery worker
                                          │
                       metin çıkar → PII maskele → bilgi çıkar (Haiku)
                       → embedding → rubrik puanlama (Sonnet)
                                          │
                                          ▼
                              Supabase Postgres (puan + gerekçe)
```

---

## 6. Klasör Yapısı

```
cv-ranker/
├── backend/
│   ├── app/
│   │   ├── api/          # FastAPI route'ları
│   │   ├── core/         # ayarlar, güvenlik
│   │   ├── models/       # SQLAlchemy modelleri
│   │   ├── services/     # parser, masking, scoring, embedding
│   │   ├── workers/      # Celery görevleri
│   │   └── schemas/      # Pydantic şemaları
│   ├── tests/
│   └── alembic/
├── frontend/             # Next.js
├── eval/                 # değerlendirme betikleri + sentetik CV'ler
├── docker-compose.yml
├── progress.md
└── README.md
```

---

## 7. Veritabanı Tabloları (İlk Taslak)

|Tablo|İçerik|
|---|---|
|`jobs`|İlan, kriterler ve ağırlıklar|
|`candidates`|CV dosya yolu, ham metin, maskelenmiş metin, çıkarılan yapılandırılmış veri, embedding|
|`scores`|Aday, ilan, kriter bazlı puanlar, toplam puan, gerekçe|
|`processing_runs`|Toplu yükleme durumu (kaç CV bitti, kaç hata aldı)|

**Güvenlik:** Supabase Row Level Security (RLS) açılacak; her İK uzmanı yalnızca kendi CV'lerini görecek.

---

## 8. Etik ve Hukuk

- [ ] **KVKK/GDPR:** Veri saklama süresi, silme ve açık rıza mekanizması README'de ele alınacak.
- [ ] **Önyargı azaltma:** Puanlamadan önce isim, fotoğraf, cinsiyet, yaş, medeni durum gibi alanlar maskelenecek.
- [ ] **İnsan kontrolü:** Sistem sıralama önerir, karar vermez. (AB AI Yasası işe alım sistemlerini "yüksek riskli" sayar.)
- [ ] **Açıklanabilirlik:** Her puanın gerekçesi gösterilecek.

---

## 9. Geliştirme Ortamı

**IDE: VS Code** (Python + Next.js tek pencerede, ücretsiz). Yanına Claude Code eklenebilir.

**VS Code eklentileri:**

- Python, Pylance, Ruff
- ESLint, Prettier, Tailwind CSS IntelliSense
- Docker, GitLens
- Supabase
- REST Client veya Thunder Client

**IDE dışında kurulacak araçlar:**

|Araç|Amaç|
|---|---|
|Git|Sürüm kontrolü|
|Python 3.12 + uv|Backend ve bağımlılık yönetimi|
|Node.js 20 LTS + pnpm|Next.js|
|Docker Desktop|Redis, backend ve worker|
|Supabase CLI|Yerel Supabase ve migration'lar|

> İşletim sistemi Linux olduğu için WSL2 gerekmez; Docker Engine ve araçlar doğrudan paket yöneticisiyle kurulabilir.

---

## 10. Yol Haritası

### Aşama 0: Hazırlık

- [x] Proje fikri ve kapsam belirlendi
- [x] Puanlama yaklaşımı belirlendi
- [x] Teknoloji yığını kesinleşti
- [x] IDE seçildi (VS Code)
- [x] İşletim sistemi: **Linux** (WSL2 gerekmez, Docker doğrudan çalışır)
- [ ] Geliştirme araçları kurulacak (Git, Python + uv, Node + pnpm, Docker, Supabase CLI)
- [ ] Supabase hesabı/projesi hazırlanacak (ya da yerelde Supabase CLI ile başlanacak)
- [ ] Anthropic API anahtarı alınacak
- [ ] GitHub deposu oluşturulacak

### Aşama 1: MVP

- [ ] Repo iskeleti + Docker Compose + Supabase bağlantısı
- [ ] CV yükleme ve metin çıkarma (PDF/DOCX)
- [ ] Puanlama servisi (rubrik + Pydantic)
- [ ] Sıralı tablo arayüzü

### Aşama 2: Sürüm 2

- [ ] Özelleştirilebilir kriter ve ağırlıklar
- [ ] Gerekçe gösterimi
- [ ] Celery + Redis ile toplu işleme
- [ ] Embedding ile ön sıralama
- [ ] Sert filtreler

### Aşama 3: Sürüm 3

- [ ] PII maskeleme
- [ ] Değerlendirme metrikleri
- [ ] CSV dışa aktarma
- [ ] Kullanıcı girişi (Supabase Auth) + RLS
- [ ] GitHub Actions CI

### Aşama 4: Portfolyo cilası

- [ ] Sentetik CV veri seti (gerçek CV kullanılmayacak)
- [ ] Değerlendirme: insan sıralaması ile sistem sıralamasının karşılaştırılması (ör. Spearman korelasyonu)
- [ ] Güçlü README: mimari diyagram, ekran görüntüleri, kısa demo videosu
- [ ] KVKK/GDPR ve etik bölümü
- [ ] Canlı demo yayını (Vercel + Railway/Render)

---

## 11. Maliyet Notu

800 CV için küçük model ve batch API ile birkaç dolar civarı. Embedding yerelde çalıştığı için ek maliyet yok.

---

## 12. Açık Sorular

1. ~~İşletim sistemi~~ → Linux (netleşti)
2. Supabase hesabı hazır mı, yoksa önce yerelde Supabase CLI ile mi başlanacak?
3. Python ve TypeScript deneyim seviyesi nedir? (kod açıklamalarının detayı buna göre ayarlanacak)

---

## 13. Sıradaki Adım

**Aşama 1, adım 1:** Repo iskeleti, Docker Compose ve Supabase bağlantısını kurmak.

---

## Karar Günlüğü

| Karar           | Seçim                    | Gerekçe                                                  |
| --------------- | ------------------------ | -------------------------------------------------------- |
| Backend         | Python + FastAPI         | AI ve belge işleme kütüphaneleri için en uygun ekosistem |
| Frontend        | Next.js                  | Kullanıcı tercihi                                        |
| Veritabanı      | Supabase                 | Postgres, pgvector, Auth ve Storage tek serviste         |
| OCR             | Claude PDF/görsel girişi | Ek kurulum yok, Türkçe karakterlerde daha başarılı       |
| Embedding       | multilingual-e5 (yerel)  | Türkçe destek, ücretsiz, veri dışarı çıkmaz              |
| Kuyruk          | Celery + Redis           | Toplu işleme için                                        |
| İşletim sistemi | Linux                    | Geliştirme doğrudan yerelde, WSL2 gerekmez               |
| IDE             | VS Code                  | İki dili de iyi destekler, ücretsiz, yaygın              |
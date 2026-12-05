# CV Ranker: Proje İlerleme Dosyası

> Son güncelleme: 3 Aralık 2026
> Durum: **Aşama 4 portfolyo hazırlığı sürüyor. Sentetik tek-CV API uçtan uca akışı, silme/bilgilendirme ve arayüz doğrulandı; çoklu örnek karşılaştırması ve dağıtım adımları bekliyor.**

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
|1|**LLM rubrik puanlaması**|Her kriter için ayrı puan (0-5) ve kısa gerekçe; çıktı JSON, **toplam puanı kod hesaplar**|
|2|**Sert filtre** (kod eşiği, puanlama sonrası)|Zorunlu kriterde 3/5 altındaki adayı sıralamadan çıkar|
|3|**Embedding benzerliği**|İlan ile CV arasındaki anlamsal yakınlıkla puanlama kuyruğunu önceliklendirme|

Her puanın yanında "neden bu puanı aldı" açıklaması bulunacak.

---

## 4. Kesinleşen Teknoloji Yığını

|Katman|Seçim|Not|
|---|---|---|
|Backend|Python + FastAPI|Kullanıcı seçimi|
|Frontend|Next.js + Tailwind + shadcn/ui|Kullanıcı seçimi|
|Veritabanı|Supabase (PostgreSQL)|Önce yerel Supabase CLI ile, sonra bulut projesine taşınabilir|
|Vektör arama|pgvector (Supabase içinde)|Ek servis gerekmez|
|Kimlik doğrulama|Supabase Auth||
|Dosya depolama|Supabase Storage|CV dosyaları burada|
|ORM / migration|SQLAlchemy + Alembic||
|Arka plan işleri|Celery + Redis|800 CV'yi paralel ve hata toleranslı işlemek için|
|CV metin çıkarma|PyMuPDF + python-docx||
|Taranmış CV (OCR)|Gemini PDF/görsel girişi|Tesseract kurulumu gerekmez|
|LLM|Google Gemini (`google-genai`, Interactions API; varsayılan `gemini-3.5-flash-lite`)|Kullanıcı tercihi; JSON şemasına zorlanmış çıktı, düşük maliyet|
|Embedding|multilingual-e5 (sentence-transformers)|Türkçe destekli, yerelde çalışır, veri dışarı çıkmaz|
|Yapılandırılmış çıktı|Pydantic|Puanlama JSON'u doğrulanır|
|PII maskeleme|spaCy `xx_ent_wiki_sm` + Türkçe regex|TC kimlik no, telefon, e-posta, kişi adı; en iyi çaba, tam anonimleştirme garantisi yok|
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
                       metin çıkar → taranmış PDF ise Gemini OCR
                       → yerel E5 embedding → Gemini rubrik puanlama
                       → zorunlu kriter eşiği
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
│   │   ├── core/         # ayarlar, veritabanı bağlantısı
│   │   ├── models/       # SQLAlchemy modelleri
│   │   ├── services/     # parser, masking, scoring, embedding
│   │   ├── workers/      # Celery görevleri
│   │   └── schemas/      # Pydantic şemaları
│   ├── tests/
│   └── alembic/
├── frontend/             # Next.js
├── eval/                 # Spearman değerlendirme aracı + sentetik CV seti
├── docs/                 # canlı demo dağıtım hazırlıkları
├── supabase/             # yerel Supabase ayarları (supabase init)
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
|`processing_runs`|Toplu yükleme ve puanlama işleri (kaç CV bitti, kaç hata aldı)|

**Güvenlik:** Supabase Row Level Security (RLS) açılacak; her İK uzmanı yalnızca kendi CV'lerini görecek.

---

## 8. Etik ve Hukuk

- [x] **Gizlilik ilkeleri ve sınırlar:** README'de amaçla sınırlılık, saklama/silme açığı, OCR aktarımı ve gerçek CV kullanım sınırları belgelendi; hukuki uygunluk iddiası yok.
- [x] **PII azaltma:** Puanlama ve embedding öncesi isim/iletişim maskesi uygulanıyor; hatalı/eksik algılama sınırı açıklanıyor.
- [x] **İnsan kontrolü:** Sistem sıralama önerir ve gerekçe verir; zorunlu kriter filtresinin etkisi README'de belirtilir.
- [x] **Açıklanabilirlik:** Kriter puanları ve gerekçeleri arayüzde/CSV'de gösterilir.

---

## 8b. Geliştirici Profili ve Anlatım Düzeyi

- **Python:** iyi seviyede. Backend kodu yorumlarla ama gereksiz açıklama olmadan yazılır.
- **TypeScript / JavaScript:** hiç yok. Frontend'e geçince şu kurallar geçerli:
  - Her yeni kavram (tip, `async/await`, React bileşeni, `useState`, JSX) Python karşılığıyla anlatılır.
  - Kod küçük parçalar halinde verilir, her parçanın ne yaptığı açıklanır.
  - **TypeScript'i azaltmak için:** API tipleri FastAPI'nin OpenAPI şemasından otomatik üretilir (`openapi-typescript`), elle tip yazılmaz.
  - Arayüz bileşenleri shadcn/ui'den hazır alınır, sıfırdan tasarlanmaz.
  - İlk arayüz bilerek minimal tutulur: ilan formu, CV yükleme, sıralı tablo. Süsleme sonraya kalır.
  - Backend tamamen çalışmadan frontend'e başlanmaz; arayüz o zamana kadar `/docs` (Swagger) sayfasıyla test edilir.
- Frontend, kullanıcının isteğiyle backend tamamen bitmeden başlatıldı (Swagger'daki dosya yükleme alanı kafa karıştırıcıydı). Kural değişmedi: her adımda küçük, açıklamalı parçalar.
- Paket yöneticisi: kurulum adımını azaltmak için pnpm yerine **npm** (Node ile birlikte gelir).

---

## 9. Geliştirme Ortamı

**İşletim sistemi:** Pop!_OS (Linux). WSL2 gerekmez, Docker doğrudan çalışır.

**IDE: VS Code** (Python + Next.js tek pencerede, ücretsiz). Yanına Claude Code eklenebilir.

**VS Code eklentileri:**

- Python, Pylance, Ruff
- ESLint, Prettier, Tailwind CSS IntelliSense
- Docker, GitLens
- Supabase
- REST Client veya Thunder Client

**IDE dışında kurulacak araçlar:**

|Araç|Amaç|Durum|
|---|---|---|
|Git|Sürüm kontrolü|Kurulu, depo başlatıldı|
|Docker Engine + Compose|Redis, backend ve worker|Kuruldu (apt deposu ile)|
|Supabase CLI|Yerel Supabase ve migration'lar|Kuruldu, `supabase start` çalışıyor|
|Python 3.12 + uv|Backend ve bağımlılık yönetimi|Backend şimdilik Docker içinde çalışıyor, yerel kurulum gerektiğinde|
|Node.js 20 LTS + npm|Next.js|Frontend çalıştırmak için kurulacak (npm Node ile gelir)|

---

## 10. Yol Haritası

### Aşama 0: Hazırlık

- [x] Proje fikri ve kapsam belirlendi
- [x] Puanlama yaklaşımı belirlendi
- [x] Teknoloji yığını kesinleşti
- [x] IDE seçildi (VS Code)
- [x] İşletim sistemi: Linux (Pop!_OS)
- [x] Git kuruldu, `git init` yapıldı
- [x] Docker kuruldu ve doğrulandı (`hello-world`)
- [x] Supabase CLI kuruldu, yerel Supabase ayağa kalktı
- [X] Git kullanıcı adı/e-posta ayarlanacak, ilk commit atılacak
- [X] GitHub deposu oluşturulacak (`gh auth login`, `gh repo create`)
- [x] Gemini API anahtarı alındı, `.env` içine yazıldı
- [x] Node.js + npm kuruldu (frontend `npm run dev` ile çalışıyor); backend Docker içinde, yerel Python/uv gerekmedi

### Aşama 1: MVP

- [x] Repo iskeleti oluşturuldu (FastAPI, Celery taslağı, Docker Compose, `/health`)
- [x] Yerel Supabase çalışıyor, `.env` dolduruldu
- [x] README ve `.env.example` sadeleştirildi
- [x] `docker compose up -d` ile servislerin kalkması ve `curl localhost:8000/health` çıktısının `{"api":"ok","db":"ok","redis":"ok"}` olması doğrulandı
- [x] İlk commit
- [x] Veritabanı tabloları yazıldı (Alembic `0001` + pgvector + RLS) ve yerelde çalışıyor
- [x] CV yükleme ve metin çıkarma: `POST /jobs/{id}/candidates` (toplu), `parser.py` (PDF/DOCX), Supabase Storage yükleme. Yerelde doğrulandı (DOCX yükleme + metin çıkarma çalışıyor)
- [x] İlan uç noktaları: `POST/GET /jobs`, `GET /jobs/{id}`
- [x] Yerelde doğrulama: ilan oluştur, CV yükle, çıkarılan metni kontrol et (tarayıcı arayüzü üzerinden)
- [x] Puanlama servisi (rubrik + Pydantic, Gemini): `services/scoring.py`, `POST /jobs/{id}/score`, `GET /jobs/{id}/ranking`, `PUT /jobs/{id}/criteria`. Otomatik testler sahte LLM istemcisiyle; gerçek Gemini çağrısı yerelde çalışıyor
- [x] İlk arayüz (`frontend/`): ilan oluşturma, CV seçip yükleme, aday listesi ve çıkarılan metni gösterme. Tarayıcıda çalışıyor
- [x] Arayüzde kriter girişi + "Puanla" düğmesi + sıralı tablo (`CriteriaSection.tsx`, `RankingSection.tsx`, `lib/api.ts`; `npx tsc --noEmit` ve `npm run build` ile doğrulandı)

### Aşama 2: Sürüm 2

- [x] Özelleştirilebilir kriter ve ağırlıklar (`PUT /jobs/{id}/criteria` + arayüz formu)
- [x] Gerekçe gösterimi (`GET /jobs/{id}/ranking` + açılır kriter puanı satırları)
- [x] Celery + Redis ile toplu işleme
  - [x] Yüklenen CV'lerin metnini worker'da çıkarma; `/runs/{id}` ile ilerleme durumu
  - [x] Gemini puanlamasını worker'a taşıma; ilerleme durumu ve arayüz takibi
  - [x] Taranmış PDF'ler için Gemini OCR (`POST /jobs/{id}/ocr`, ilerleme `/runs/{id}` ile)
- [x] Sert filtreler (`required = True` kriterlerde 3/5 altı puan alan adaylar sıralama dışında kalır)
- [x] Embedding ön sıralama (`multilingual-e5-base`, pgvector cosine distance; aday kuyruğu benzerliğe göre)

### Aşama 3: Sürüm 3

- [x] PII maskeleme (`masked_text`; regex + spaCy kişi adı algılama; embedding ve puanlamaya maskeli metin gider)
- [x] Değerlendirme metriği (`eval/evaluate.py`; insan sırası/model puanı için Spearman rho ve eşit sıralarda ortalama rank)
- [x] CSV dışa aktarma (sıralama ve kriter gerekçeleri; spreadsheet formül enjeksiyonuna karşı hücre kaçışı)
- [x] Kullanıcı girişi (Supabase Auth) + RLS (token doğrulama, `authenticated` DB rolü ve transaction JWT claim'i)
- [x] GitHub Actions CI (backend pytest, TypeScript denetimi, Next.js build)

### Aşama 4: Portfolyo cilası

- [x] Sentetik CV veri seti: altı DOCX, ilan metni, insan sıralaması ve tekrar üretim betiği
- [ ] Sentetik setle gerçek puanlama çıktısı üretip insan sıralamasıyla Spearman karşılaştırması (yerel uygulamada çalıştırma bekliyor)
- [x] README mimari diyagramı, kurulum, demo akışı ve sınırlılıklar
- [x] Aday/ilan silme uçları ve depolama temizliği; silme başarısızsa DB kaydını koruma
- [x] Yükleme öncesi veri bildirimi, ayrıntılı gizlilik/silme sayfası ve onaylı silme kontrolleri
- [x] Arayüz görsel yenilemesi (giriş, çalışma alanı, ilan ve aday değerlendirme)
- [x] Sentetik CV ile yerel uçtan uca API doğrulaması (ilan, Storage, Celery, metin, embedding, Gemini, CSV, silme)
- [ ] README ekran görüntüleri ve kısa demo videosu
- [x] KVKK/GDPR ilkeleri ve etik sınırlar README'de belgelendi (uyumluluk iddiası değildir)
- [x] Canlı demo için servis/env/migration rehberi: [`docs/deployment.md`](docs/deployment.md)
- [x] Kısıtlı demo erişimi: kayıt UI ayarı, Supabase signup kapatma rehberi ve backend kullanıcı UUID allowlist'i
- [ ] Canlı demo yayını (Vercel + API/worker hostu; hosting seçimi ve hesap yapılandırması bekliyor)

---

## 11. Maliyet Notu

800 CV için küçük model ve batch API ile birkaç dolar civarı. Embedding yerelde çalıştığı için ek maliyet yok.

---

## 12. Teknik Notlar ve Bilinen Konular

- **Zorunlu eğitim şartları:** Mevcut eşik, ilgili bölüm mezuniyetlerini kendiliğinden kapsamıyor (ör. mühendislik şartında Bilgisayar Programcılığı). Bölüm eşdeğerliği/taksonomisi ve sentetik örneklerle değerlendirme daha sonra geliştirilecek.
- **Embedding modeli:** `intfloat/multilingual-e5-base` worker'da ilk kullanımda indirilir; Docker `embedding-cache` volume'u model dosyalarını sonraki çalıştırmalar için saklar. Puanlama düğmesi eski CV'lerdeki eksik vektörleri de kuyruğa alıp tamamlar.

- **Supabase anahtarları:** Yeni CLI sürümü `service_role`/`anon` yerine **Secret** (`sb_secret_...`) ve **Publishable** (`sb_publishable_...`) anahtarlarını gösteriyor. **Yerel Storage `sb_secret_...` anahtarını reddeder** (`StorageApiError 403: Invalid Compact JWS`, doğrulandı). Yerelde `SUPABASE_SERVICE_KEY` için JWT biçimli service_role anahtarı kullanılır: `supabase/.temp/start-secrets/*/env/docker.env` içindeki `SUPABASE_SERVICE_ROLE_KEY` (yalnızca yerel demo anahtarı). Bulut projesinde `sb_secret_...` kullanılabilir.
- **Sanal ortam konumu:** Docker imajında `.venv` `/opt/venv` içinde tutuluyor. `./backend` klasörü `/app` üzerine bağlandığı için `/app/.venv` kullanılsaydı eziliyordu.
- **Docker'dan Supabase'e erişim:** Konteynerler yerel Supabase'e `host.docker.internal` üzerinden bağlanıyor (Linux için `extra_hosts: host-gateway` gerekli).
- **Celery uyarısı:** Worker root olarak çalıştığı için güvenlik uyarısı veriyor. Geliştirmede zararsız, canlıya çıkarken root olmayan kullanıcıya geçilecek.
- **Celery concurrency:** Worker `--concurrency=2` ile sınırlı; işler `worker_prefetch_multiplier=1` ile worker'lara birer birer dağıtılır.
- **Auth geçişi:** API artık her istekte Supabase Auth erişim token'ını doğrular ve DB transaction'ında `authenticated` rolü + JWT claim'i kurar. `0002_authenticated_rls_grants.py` migration'ını uygulamak gerekir. Sabit yerel kullanıcı UUID'si ile oluşturulan eski kayıtlar yeni Auth kullanıcılarına taşınmaz.
- **PII kapsamı:** Maskeleme regex ve spaCy çok dilli NER ile e-posta, Türk cep telefonu, geçerli checksum T.C. kimlik no ve kişi adlarını bulmaya çalışır; eksiksiz anonimleştirme sağlamaz. OCR metin çıkarımı için orijinal taranmış PDF Gemini'ye gönderilir; maskeleme çıkarılan metne sonradan uygulanır.
- **Değerlendirme:** `eval/evaluate.py` insan sırası ile model puanı arasındaki Spearman korelasyonunu hesaplar. Yüksek korelasyon tek başına adalet veya işe alım kalitesi kanıtı değildir.
- **Aday durumları:** `uploaded → processing → needs_ocr | embedded | parsed → ocr_processing | embedding → scoring → scored | filtered`. Taranmış PDF `needs_ocr`; zorunlu kriter eşiğini geçemeyen aday `filtered` olur. Embedding hatasında puanlama yine devam eder.
- **Yükleme hatası teşhisi (28 Kasım):** `SUPABASE_SERVICE_KEY` boşken ilan oluşturma çalışır (yalnızca DB gerekir) ama CV yükleme her dosyayı `failed` yapar (`supabase_key is required`). Artık ayar eksikse `503` ve net mesaj dönüyor. `.env` değişince `docker compose restart` yetmez, `docker compose up -d` gerekir (env_file konteyner oluşturulurken okunur).
- **Bucket önbelleği:** `_ensure_bucket` eskiden `lru_cache` ile ilk hatayı sonsuza dek hatırlıyordu; artık yalnızca başarıda önbelleğe alıyor.
- **`.gitignore` tuzağı:** `lib/` kuralı `frontend/lib/api.ts` dosyasını da gizliyordu; `/lib/` olarak sabitlendi. İlk commit'ten önce `git status` ile `frontend/lib/api.ts` görünüyor mu kontrol et.
- **Puanlama modeli ve zaman aşımı (29 Kasım):** `gemini-3.8-flash` ve `gemini-3.7-flash` Interactions API üzerinden ücretsiz katmanda yoğun dönemlerde `APITimeoutError` (client-side, `httpx2.ReadTimeout`) fırlatıyor — SDK'nın `HttpRetryOptions` yalnızca HTTP status-code bazlı hatalar için çalışır, transport-level timeout'u yakalamaz. **Kalıcı çözüm:** varsayılan model `gemini-3.5-flash-lite` olarak değiştirildi (~1-2 s/CV); `config.py`'de `scoring_model` ve `scoring_request_timeout_s` ayarları (her ikisi de `.env` ile geçersiz kılınabilir); `get_llm_client()` içindeki retry attempts 4→3'e indirildi. Daha yetenekli bir model gerekirse `.env`'e `SCORING_MODEL=gemini-3.8-flash` yazıp `docker compose up -d` yapmak yeterli.
- **NUL karakteri:** PostgreSQL `text` alanı `\x00` kabul etmez; `parser._clean` bunları siler.
- **Dosya sınırları:** yalnızca `.pdf` ve `.docx`, dosya başına en fazla 10 MB (`MAX_UPLOAD_MB`). Bir dosya bozuksa o aday `failed` olur, diğerleri devam eder.
- **Storage bucket:** `cvs` adlı özel bucket ilk yüklemede otomatik oluşturulur (yalnızca başarıda önbelleğe alınır).
- **PyMuPDF:** `import fitz` yerine `import pymupdf` kullanılıyor (`fitz` adı kullanımdan kalkıyor).
- **`.env` güvenliği:** `.gitignore`'da, ama proje klasörünü zip'leyip paylaşırken `.env` içeride kalıyor. API anahtarı girdiysen paylaşmadan önce sil.
- **CORS:** İzin verilen frontend origin'leri `CORS_ORIGINS` ayarıyla verilir. Yerel varsayılan `localhost:3000`; dağıtımda canlı frontend URL'si eklenmeli.
- **Frontend çalıştırma:** Next.js Docker dışında, host'ta `npm run dev` ile çalışıyor (geliştirmede daha hızlı). Backend adresi `frontend/.env.local` içindeki `NEXT_PUBLIC_API_URL` ile verilir (varsayılan `http://localhost:8000`).
- **API tipleri:** Şimdilik `frontend/lib/api.ts` içinde elle yazılı (3-4 küçük tip). Tip sayısı artınca `openapi-typescript` ile otomatik üretilecek.
- **Ağ güvenliği:** Yerel Supabase servisleri `0.0.0.0`'a bağlanıyor. Ortak ağlarda `supabase stop` ile kapatılmalı.

---

## 13. Açık Sorular

1. ~~İşletim sistemi~~ → Linux (netleşti)
2. ~~Supabase hesabı mı, yerel mi?~~ → Önce yerel Supabase CLI (netleşti)
3. ~~Python ve TypeScript deneyim seviyesi~~ → Python iyi, TypeScript hiç yok (bkz. bölüm 8b)

---

## 14. Sıradaki Adım

Aşama 4'ün tek-CV uçtan uca API akışı doğrulandı: sentetik DOCX Storage'a yüklendi, worker metin çıkardı ve embedding hazırladı, Gemini puanladı, CSV üretildi ve test ilanı/dosyası silindi. Backend testleri (33) ve frontend typecheck/build de geçti. Kalan doğrulama: altı CV ile Spearman karşılaştırması ve ayrı bir hesapla RLS; ardından ekran görüntüsü/demo videosu ve hosting yapılandırması.

Her adım küçük parçalarla ve Python karşılaştırmalı anlatılır (bkz. bölüm 8b).

---

## Karar Günlüğü

| Karar | Seçim | Gerekçe |
| --- | --- | --- |
| LLM sağlayıcı | Google Gemini (Claude'dan geçildi, 29 Kasım) | Kullanıcı tercihi; puanlama mantığı sağlayıcıdan bağımsız, yalnızca `services/scoring.py` içindeki çağrı değişti |
| Backend | Python + FastAPI | AI ve belge işleme kütüphaneleri için en uygun ekosistem |
| Frontend | Next.js | Kullanıcı tercihi |
| Veritabanı | Supabase | Postgres, pgvector, Auth ve Storage tek serviste |
| Supabase kurulumu | Yerel CLI ile başla | Hesap ve internet bağımlılığı olmadan geliştirme, sonra buluta taşınabilir |
| OCR | Gemini PDF/görsel girişi | Ek kurulum yok, Türkçe karakterlerde daha başarılı |
| Embedding | multilingual-e5 (yerel) | Türkçe destek, ücretsiz, veri dışarı çıkmaz |
| Kuyruk | Celery + Redis | Toplu işleme için |
| İşletim sistemi | Linux (Pop!_OS) | Geliştirme doğrudan yerelde, WSL2 gerekmez |
| IDE | VS Code | İki dili de iyi destekler, ücretsiz, yaygın |
| Backend çalıştırma | Docker Compose içinde | Backend, worker ve Redis tek komutla kalkar, ortam farkı olmaz |
| Frontend anlatımı | Python karşılaştırmalı, küçük adımlar | TypeScript deneyimi yok; tipler OpenAPI'dan otomatik üretilecek |
| CV işleme (MVP) | İstek içinde senkron | Önce çalışan akış; 800 CV ölçeği için Aşama 2'de Celery'ye taşınacak |
| Kullanıcı kimliği (MVP) | Sabit geliştirme kullanıcısı | Auth Aşama 3'te; `owner_id` süzmesi baştan kodda, geçiş tek fonksiyon |
| Frontend zamanlaması | Backend bitmeden, minimal arayüz | Swagger ile dosya yükleme anlaşılmadı; arayüz test aracı da oluyor |
| Paket yöneticisi | npm (pnpm değil) | TypeScript bilmeyen için tek kurulum adımı az |

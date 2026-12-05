<h1 align="center">CV Ranker</h1>

<p align="center"><strong>İş ilanı kriterlerine göre CV'leri gerekçeli bir ön sıralamaya dönüştüren kısıtlı demo prototipi.</strong></p>

<p align="center">FastAPI · Next.js · Supabase · Celery · Gemini</p>

> **Sistem işe alım kararı vermez; değerlendirmeye yardımcı olan bir sıralama önerir.** Son karar insandadır.

Bu depo, portfolyo sunumu için hazırlanan bir demo prototipidir. Uygulama yerelde çalıştırılabilir ve özel erişimli canlı dağıtım için yapılandırılabilir; **şu anda paylaşılabilir bir canlı demo adresi yoktur.** Deneme için yalnızca sentetik CV'ler kullanın. Ürün gerçek işe alım verileriyle kullanıma hazır değildir.

## Neler yapar?

- İş ilanı ve ağırlıklı değerlendirme kriterleri oluşturur.
- PDF ve DOCX dosyalarını toplu yükleyip arka planda işler.
- Metin tabanlı CV'lerde kişisel bilgileri maskelemeye çalışır.
- Yerel multilingual E5 embedding'leriyle puanlama kuyruğunu önceliklendirir.
- Gemini'den kriter bazlı puan ve gerekçe alır; toplam puanı kod hesaplar.
- Zorunlu kriter eşiğini karşılamayan adayları sıralama dışında tutar.
- CV ve ilan silme, gerekçeli sıralama ve CSV indirme sağlar.
- Supabase Auth ve PostgreSQL RLS ile kullanıcı verilerini ayırır.

## Akış

```mermaid
flowchart LR
    User[İK kullanıcısı] -->|Oturum token'ı| UI[Next.js arayüzü]
    UI -->|Bearer JWT| API[FastAPI]
    API --> Auth[Supabase Auth]
    API -->|Kullanıcı claim'i + RLS| DB[(PostgreSQL + pgvector)]
    API --> Storage[Supabase Storage]
    API --> Queue[(Redis kuyruğu)]
    Queue --> Worker[Celery worker]
    Worker --> Parse[PDF / DOCX metin çıkarımı]
    Parse --> Mask[PII maskeleme]
    Mask --> Embed[Yerel multilingual E5]
    Mask -->|Puanlama metni| Gemini[Gemini API]
    Worker --> DB
    API -->|Sıralama ve CSV| UI
```

Taranmış PDF'lerde metin çıkarabilmek için orijinal PDF Gemini'ye gönderilir; bu dosyalarda maskeleme OCR metni alındıktan sonra yapılır.

## Teknolojiler

| Bölüm | Araçlar |
|---|---|
| Arayüz | Next.js 15, React 19, Tailwind CSS |
| API | Python 3.12, FastAPI, Pydantic |
| Veritabanı ve dosyalar | Supabase PostgreSQL, pgvector, Auth, Storage |
| Arka plan işleri | Celery, Redis |
| Metin ve PII | PyMuPDF, python-docx, spaCy, Türkçe regex |
| AI | Yerel `intfloat/multilingual-e5-base`, Gemini API |
| Yerel çalışma | Docker Compose, Supabase CLI |

## Yerelde başlatma

### Gerekenler

- Docker ve Docker Compose
- [Supabase CLI](https://supabase.com/docs/guides/local-development/cli/getting-started)
- Node.js 20 veya üstü
- Puanlama/OCR için Gemini API anahtarı

### 1. Ayar dosyalarını hazırla

```bash
cp .env.example .env
cp frontend/.env.example frontend/.env.local
```

Kök `.env` dosyasına Gemini API anahtarını ve yerel Supabase `service_role` anahtarını gir. Yerel Supabase için bu anahtar `supabase status` çıktısından veya Supabase'in yerel `docker.env` dosyasından alınabilir. `SUPABASE_SERVICE_KEY` yalnızca backend'de kullanılır.

`frontend/.env.local` içinde yerel Supabase URL'si ve anon/publishable key bulunmalı:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_SUPABASE_URL=http://127.0.0.1:54321
NEXT_PUBLIC_SUPABASE_ANON_KEY=yerel_anon_veya_publishable_key
NEXT_PUBLIC_ALLOW_SIGNUP=true
```

`NEXT_PUBLIC_SUPABASE_ANON_KEY` için publishable key kullanılabilir. **Secret/service role ve Gemini anahtarlarını frontend'e veya GitHub'a koyma.** `.env` ve `.env.local` Git tarafından yoksayılır; paylaşılabilir değişken adları `.env.example` dosyalarındadır.

### 2. Supabase, API ve worker'ı başlat

```bash
supabase start
docker compose up --build -d
docker compose exec backend alembic upgrade head
curl http://localhost:8000/health
```

Sağlık yanıtında API, veritabanı ve Redis için `ok` görmelisin.

### 3. Arayüzü başlat

```bash
cd frontend
npm install
npm run dev
```

Arayüz: <http://localhost:3000>. İlk CV işlenirken E5 modeli indirilip Docker `embedding-cache` volume'unda saklanır; ilk işlem normalden uzun sürebilir.

## Sentetik demo

Gerçek CV yerine [`eval/synthetic/`](eval/synthetic/) içindeki altı sentetik DOCX dosyasını kullan. Örnek ilan, referans insan sıralaması ve yükleme adımları aynı klasörde açıklanmıştır.

Uçtan uca yerel doğrulama betiği tek bir sentetik CV'yi Storage, Celery, embedding, Gemini puanlama, CSV ve silme akışından geçirir:

```bash
docker compose exec backend python scripts/local_e2e.py
```

Bu betik **gerçek Gemini API çağrısı** yapar ve test ilanı/dosyasını sonunda siler. API kullanım ücreti oluşabilir. Yalnızca sentetik örnek kullanır.

Altı CV'yi arayüzden puanlayıp sıralama CSV'sini indirdikten sonra insan referansıyla Spearman korelasyonu hesapla:

```bash
python eval/evaluate.py ranking.csv --human-csv eval/synthetic/human_ranking.csv
```

Sonuç, altı örneğe ait bir karşılaştırmadır; genel doğruluk veya adalet ölçüsü değildir.

## Test ve CI

```bash
cd backend && uv run pytest
cd ../frontend && npx tsc --noEmit && npm run build
```

GitHub Actions backend testlerini, TypeScript denetimini ve frontend build'ini çalıştırır. Yerel son doğrulamada backend testleri **33/33** geçti; frontend typecheck/build ve tek sentetik CV uçtan uca akışı da başarılı oldu. İki farklı kullanıcıyla RLS yalıtım kontrolü ve altı CV'nin gerçek model sıralaması henüz ayrıca doğrulanmadı.

## Veri, gizlilik ve sınırlar

- CV dosyaları Supabase Storage'da; çıkarılan ham metin, maskelenmiş metin, embedding ve puanlar PostgreSQL'de saklanır.
- E-posta, bazı Türk telefon numaraları, geçerli checksum'lı T.C. kimlik numaraları ve algılanan adlar maskelenmeye çalışılır. Bu yöntemler her kişisel bilgiyi bulamayabilir; anonimleştirme garantisi değildir.
- Metin tabanlı CV'nin maskelenmiş metni Gemini puanlamasına gider. Taranmış PDF'nin orijinali OCR için Gemini'ye gönderilir.
- Tek CV veya ilan uygulama içinden silinebilir. İlan silme o ilana bağlı dosya ve kayıtları da siler. Otomatik saklama süresi ve hesap silme özelliği yoktur; sağlayıcı yedeklerinin saklama süresi de uygulama tarafından yönetilmez.
- Demo için yalnızca sentetik CV kullan. Bu repo KVKK/GDPR uyumluluğu veya hukuki görüş iddiası taşımaz. Genel ilkeler için [KVKK](https://www.kvkk.gov.tr/Icerik/6606/General-Principles-in-Processing-of-Personal-Data) ve [GDPR Madde 5](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/) kaynaklarına bak.
- Puanlar hatalı olabilir. Zorunlu kriter filtresi adayı sıralama dışında bırakabilir; sonuçları insan incelemelidir.
- Bölüm eşdeğerliği hâlâ açık bir geliştirme konusu: örneğin mühendislik şartı ile Bilgisayar Programcılığı mezuniyetinin nasıl ele alınacağı için açık bir taksonomi ve değerlendirme seti gerekir.

## Özel canlı demo

Demo yalnızca senin hesabına açık olacak şekilde yapılandırılabilir: Supabase Auth'ta kayıtları kapat, backend'de `PRIVATE_DEMO_MODE=true` ve kendi Auth UUID'ni `DEMO_ALLOWED_USER_IDS` listesine ekle, frontend build'inde `NEXT_PUBLIC_ALLOW_SIGNUP=false` ayarla. Boş kullanıcı izin listesi backend'i kapalı tutar.

Vercel, API/worker hostu, Supabase ve Redis ayarları için dağıtım kontrol listesi [`docs/deployment.md`](docs/deployment.md) dosyasında. Dağıtım adımları henüz tamamlanmadığı için şu anda canlı demo bağlantısı bulunmuyor.

[Demo video](https://youtu.be/rweoNIG47BY)

## Depo yapısı

```text
backend/                 FastAPI, Celery worker, Alembic ve testler
frontend/                Next.js arayüzü
eval/                    Spearman aracı ve sentetik CV veri seti
docs/deployment.md       Kısıtlı demo yayın rehberi
progress.md              Proje ilerleme notları
```

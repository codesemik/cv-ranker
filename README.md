# CV Ranker

İş ilanına göre yüzlerce CV'yi AI desteğiyle puanlayıp gerekçeli bir sıralama sunan ön eleme aracı.

> Sistem karar vermez, **sıralama önerir**. Son karar her zaman insandadır.

**Durum:** Geliştirme aşamasında (Aşama 1: MVP). Yol haritası için [`progress.md`](progress.md).

## Nasıl çalışır

1. İK uzmanı iş ilanını ve kriterleri girer.
2. CV'ler (PDF/DOCX) toplu yüklenir.
3. Sistem CV'leri yapılandırılmış veriye dönüştürür.
4. Her CV üç katmanda değerlendirilir: sert filtreler, embedding benzerliği, LLM rubrik puanlaması.
5. Sonuç, her puanın gerekçesiyle birlikte sıralı tablo olarak sunulur.

## Teknoloji

Python · FastAPI · Celery + Redis · Supabase (PostgreSQL, pgvector, Auth, Storage) · Next.js · Claude API · Docker Compose

## Geliştirme ortamı

Gereksinimler: Git, Docker, [Supabase CLI](https://supabase.com/docs/guides/local-development/cli/getting-started), Python 3.12 + [uv](https://docs.astral.sh/uv/), Node.js 20 + pnpm.

```bash
cp .env.example .env
supabase init
supabase start          # yerel Supabase
```

`supabase start` çıktısındaki `Secret` anahtarını `.env` içindeki `SUPABASE_SERVICE_KEY` alanına yaz. Sonra:

```bash
docker compose up --build
curl localhost:8000/health
# {"api":"ok","db":"ok","redis":"ok"}
```

Testler:

```bash
cd backend && uv run pytest
```

## Proje yapısı

```
backend/    FastAPI uygulaması, Celery worker'ları, testler
frontend/   Next.js arayüzü
eval/       Değerlendirme betikleri ve sentetik CV'ler
```

## Etik ve veri koruma

Gerçek aday verisi kullanılmaz, değerlendirme sentetik CV'lerle yapılır. KVKK/GDPR, önyargı azaltma ve insan kontrolüne dair ilkeler ilerleyen aşamalarda bu bölümde ayrıntılandırılacak.

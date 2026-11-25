# CV Ranker

AI destekli aday ön eleme ve sıralama aracı. Sistem karar vermez, **sıralama önerir**; son karar insandadır.

## Hızlı başlangıç (geliştirme)

```bash
cp .env.example .env
supabase init && supabase start      # yerel Supabase (ilk kez)
docker compose up --build            # redis + backend + worker
curl localhost:8000/health           # {"api":"ok","db":"ok","redis":"ok"}
```

Yol haritası için `progress.md`.

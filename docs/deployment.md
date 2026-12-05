# Demo deployment checklist

This is a deployment preparation guide. It does not publish the app or create hosting accounts.

## Services

- **Frontend:** Vercel (Next.js)
- **API and worker:** a Docker host with two separate services from `backend/Dockerfile`
- **Database, Auth, and file storage:** hosted Supabase project
- **Queue:** hosted Redis reachable by both backend and worker

The backend service command is `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. The worker command is `celery -A app.workers.celery_app worker --loglevel=info --concurrency=2`. Set `UV_PROJECT_ENVIRONMENT=/opt/venv` and `PATH=/opt/venv/bin:$PATH` as in the Dockerfile. Keep the embedding model cache on persistent storage if the platform supports it; the first worker run downloads model files and can be slow.

## Backend environment

Configure these values in the hosting dashboard, not in committed files:

| Variable | Value |
|---|---|
| `DATABASE_URL` | Supabase Postgres connection string using the `postgresql+psycopg://` SQLAlchemy driver form |
| `SUPABASE_URL` | Hosted project's API URL |
| `SUPABASE_SERVICE_KEY` | Hosted project's server-only Secret key |
| `REDIS_URL` | Hosted Redis URL reachable by API and worker |
| `GEMINI_API_KEY` | Server-side Gemini key |
| `CORS_ORIGINS` | JSON list containing only the deployed frontend origin, e.g. `["https://your-app.example"]` |
| `PRIVATE_DEMO_MODE` | `true` to require an API user allowlist |
| `DEMO_ALLOWED_USER_IDS` | JSON array containing only the owner's Supabase Auth UUID |

Run the migration once from a backend deployment/release shell after configuring the database:

```bash
alembic upgrade head
```

The initial schema and Auth grants/RLS policies are in the Alembic revisions. Keep the Supabase service key and Gemini key out of frontend variables and source control.

## Frontend environment

Set these in Vercel before building; `NEXT_PUBLIC_*` values are included in the browser bundle:

| Variable | Value |
|---|---|
| `NEXT_PUBLIC_API_URL` | Public HTTPS URL for the FastAPI service |
| `NEXT_PUBLIC_SUPABASE_URL` | Hosted project's API URL |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Publishable key only |
| `NEXT_PUBLIC_ALLOW_SIGNUP` | `false` for the private demo |

Set the Supabase Auth site URL and allowed redirect URLs to the deployed frontend domain. Test account isolation with two separate accounts before sharing a demo.

## Keep the demo private

1. Create your own user from Supabase Dashboard → Authentication → Users. Do not expose a public signup route.
2. In Supabase Auth provider settings, disable **Allow new users to sign up**.
3. Copy that user's UUID into backend `DEMO_ALLOWED_USER_IDS`, for example `["xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"]`, and set `PRIVATE_DEMO_MODE=true`. An empty allowlist makes the API fail closed; any other valid Supabase user receives HTTP 403.
4. Set Vercel `NEXT_PUBLIC_ALLOW_SIGNUP=false` before the frontend build. This hides registration in the UI; Supabase's signup setting and the API UUID allowlist remain the access controls.
5. Rebuild/redeploy the frontend after changing `NEXT_PUBLIC_*` settings.

## Before sharing a demo

- Verify API health, Auth signup/login, upload, OCR/score flows, CSV download, and owner-level RLS.
- Confirm the host can reach Supabase and Redis; workers require outbound access to fetch the embedding model on first use and call Gemini when scoring/OCR is requested.
- Keep demo data synthetic. The app has user-triggered CV/job deletion, but no automatic retention schedule; provider backups follow their own lifecycle.
- Treat the demo as a portfolio prototype, not as ready for real hiring data. Review the privacy and limitations section in the root README.

# EcoTracker: Architecture

Written 2026-12-13 from the code at commit 5771fad. Env var NAMES only; values live in the hosting dashboards.

## Stack
| Part | Choice | Why |
|---|---|---|
| API | Django 5.2.19 + Django REST Framework 3.18.3 | Mature, built-in auth and ORM, small code |
| Auth | SimpleJWT 5.5.1 (access 60 min, refresh 1 day) | Stateless, works with a separate static frontend |
| DB | PostgreSQL 16 (psycopg2-binary 2.9.13); Neon Free in the demo | Same engine locally, in CI and in the demo |
| Async import (dev only) | Celery 5.6.3 + Redis 7 | CSV import API only; not needed by the UI |
| Server | gunicorn 26.2.0, Python 3.11, non-root container | Standard WSGI server |
| Frontend | React 19.2.3, TypeScript 5.9.3, Vite 7.3.1, Tailwind 4.1.18, React Router 7.12.0, Recharts 3.7.0, axios 1.13.2 | Small SPA, no state library on purpose |
| Hosting | Render free web service (API) + Render static site (frontend) | Free, manual deploys |
| CI | GitHub Actions: backend, frontend, prod-images | Proves tests, lint, build and both prod images |

## Folder layout
```
backend/            Django project (backend/ settings, core/ app)
  core/             models, views, serializers, conversions.py, utils.py, tasks.py
  core/tests/       13 test files, 105 tests
  core/management/commands/seed_demo.py
  scripts/smoke_api.py
  Dockerfile (dev)  Dockerfile.prod (gunicorn, migrate + seed at start)
sustainability-frontend/
  src/pages, src/components, src/services   (api, auth, emissions, format, localDate ...)
  Dockerfile + nginx.conf (SPA fallback)
docs/               plans, evidence, limits, this pack
.github/workflows/ci.yml
docker-compose.yml (dev: db, redis, backend, celery)   docker-compose.prod.yml (db, backend, frontend)
```

## Data flow
```
Browser -> React app (Render static site)
        -> HTTPS JSON + Bearer JWT -> Django REST API (gunicorn on Render)
        -> SQL over SSL -> PostgreSQL (Neon)
CATEGORIES (backend/core/conversions.py) -> calculate_co2e() -> stored co2e_impact
CATEGORIES -> GET /api/categories/ -> frontend labels, units, factors, sources
```
The frontend keeps no factor table. The server multiplies quantity by the factor (Decimal, ROUND_HALF_UP, 5 decimals). A saved record keeps the CO2e it had when saved.

## State machine
Only one: `UploadedFile.status` = pending -> processed or failed (CSV import, dev stack only). Import is all-or-nothing, max 2 MB and 5,000 rows.

## API list
| Method and path | Auth | Purpose |
|---|---|---|
| POST `/api/accounts/register/` | none | Create user, returns tokens |
| POST `/api/auth/login/` (alias `/api/accounts/login/`) | none | Get tokens (email is lowercased) |
| POST `/api/auth/refresh/` | refresh token | New access token |
| GET `/api/health/` | none | `{"status": "ok"}` |
| GET `/api/categories/` | JWT | Keys, labels, units, factors, sources |
| `/api/emissions/` (CRUD) | JWT | Own records only, newest first |
| `/api/companies/` (CRUD) | JWT | Own company (internal) |
| `/api/files/` (CRUD) | JWT | CSV import; 503 when `CSV_IMPORT_ENABLED=False` |
| GET `/api/kpis/total/`, `/category/`, `/comparison/`, `/ai_advice/` | JWT | Totals, split, month comparison, rule-based insight (name `ai_advice` is historical; it is plain arithmetic) |

Errors are DRF default (`{field: [messages]}` or `{detail}`); unknown URLs return JSON 404.

## Rate limits
None in the app (TODO v1.1). Render and Neon free tiers cap hours, bandwidth and compute (see KNOWN-LIMITATIONS).

## Deployment
- API: Render free web service `ecotracker-api`, Docker, Singapore, auto-deploy OFF, built from `backend/Dockerfile.prod`. Start command runs `migrate`, then `seed_demo` (only when `SEED_DEMO=True`), then gunicorn.
- Frontend: Render static site `ecotracker-web`, Node 22.22.0, `VITE_API_URL` baked in at build. The rewrite `/*` to `/index.html` is a dashboard setting, not in the repo.
- Deploy rule: manual, only after CI is green on that exact commit. Rollback = redeploy an earlier deploy (free plan keeps 2).
- Time zone: server day is Asia/Kolkata (`TIME_ZONE`). Dashboard "Today" and 7-day trend use the browser date (known limit).

## Env var names
| Where | Names |
|---|---|
| API (required) | `DJANGO_SECRET_KEY` (32+ chars), `DJANGO_ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, `DATABASE_URL` |
| API (decide) | `DATABASE_SSL_REQUIRE`, `DJANGO_BEHIND_HTTPS_PROXY`, `DJANGO_DEBUG` (keep False), `CORS_ALLOW_ALL_ORIGINS` (keep False), `CSV_IMPORT_ENABLED` |
| API (demo only) | `SEED_DEMO`, `DEMO_PASSWORD` |
| API (dev only) | `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` |
| Host-set | `PORT` (Render), `WEB_CONCURRENCY` (optional, default 2) |
| Frontend (build time) | `VITE_API_URL` (must end in `/api`), `VITE_DEMO_PASSWORD` (public by design), `NODE_VERSION` |

## Scaling note
One web instance, one small database. Migrations at container start are safe only with one instance; with several, run `migrate` as a separate release step. No caching, no pagination. Not designed for many users.

## Decisions (short ADRs)
| # | Decision | Reason |
|---|---|---|
| A1 | One `CATEGORIES` table is the only source of factors | No drift between server and UI |
| A2 | Server calculates CO2e; client value is only a quantity | Client cannot fake a number |
| A3 | Rule-based insight, no AI | No honest data for ML; avoid fake claims |
| A4 | Neon, not Render Postgres | Free Render Postgres expires after 30 days (per Render docs, verify) |
| A5 | No Redis or worker in the demo | Keeps the free demo to 2 services; import is off there |
| A6 | JWT in localStorage | Simple with a separate static host; XSS risk accepted and documented |
| A7 | Food category dropped | No honest single factor |
| A8 | Smoke script not in CI | Needs the worker; planned in v1.1 with `SMOKE_NO_WORKER=1` |

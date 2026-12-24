# EcoTracker

A small personal carbon tracker. You log everyday activity (electricity, petrol, car travel, household waste, water) and it estimates your CO2e from sourced emission factors. It is a portfolio project, not a certified carbon-accounting tool.

## Live demo

- App: <https://ecotracker-web.onrender.com>
- API health check: <https://ecotracker-api-rxxu.onrender.com/api/health/>

**The server sleeps after 15 minutes without traffic** (first load after idle took 18 to 29 s in 3 samples; Render says up to about a minute). Use the **demo box on the Login page** and press "Fill in the demo account". The demo account is public and is rebuilt every time the server wakes up, so changes you make there do not last. Do not enter real data.

## Screenshots

All taken from the live site, logged in as the demo account. The password in the Login screenshot is masked.

| Login with demo box | Dashboard |
|---|---|
| ![Login page with the demo account box](docs/img/login-demo-box.jpg) | ![Dashboard with totals, 7-day trend, category split and insight](docs/img/dashboard.png) |
| **Logs** | **Reports** |
| ![Logs page with the five categories and recent logs](docs/img/logs.png) | ![Reports page with totals, monthly bars, category split and entries](docs/img/reports.png) |

Phone width (390 px):

![Dashboard at 390 px](docs/img/dashboard-390.png)

*Screenshots taken 2026-11-24. The demo data is re-seeded at each wake-up, so live numbers differ.*

## Features

- Sign up and log in (JWT). Each user sees only their own records (isolation tests in `backend/core/tests/test_isolation.py`).
- Log an activity in one of 5 categories. The form shows the factor, its source and a live CO2e estimate; the server calculates and stores the saved value.
- Dashboard: today, this month and all-time totals, a 7-day trend, a category split, and a month-over-month comparison.
- **Rule-based insight**: plain arithmetic on your own records (daily average this month vs last month). No machine learning and no AI. The percentage is shown only when last month has at least 7 logged days.
- Reports: a category filter, the period covered by your entries, totals, emissions by month, category split, an entries table, and CSV export.
- A CSV import API exists (Celery worker), but it has no UI and is switched off in the live demo.

## Architecture

```mermaid
flowchart LR
    B[Browser] -->|loads app| FE["React + Vite app<br/>Render static site"]
    FE -->|"HTTPS JSON + JWT"| API["Django REST API<br/>gunicorn on Render"]
    API -->|SQL, SSL| DB[("PostgreSQL 16<br/>Neon")]
    CAT["CATEGORIES table<br/>backend/core/conversions.py<br/>labels, units, factors, sources"] --> API
    API -->|"GET /api/categories/"| FE
```

`CATEGORIES` in `backend/core/conversions.py` is the single source of truth. The API calculates every CO2e value from it, and the frontend reads labels, units, factors and sources from `GET /api/categories/` instead of keeping its own copy. In local development there is also Redis and a Celery worker for the CSV import; the live demo has neither.

## Emission factors

kg CO2e per unit, as stored in `CATEGORIES`. Checked against the official files on 2026-11-21: see [docs/FACTOR-CHECK.md](docs/FACTOR-CHECK.md).

| Category | Unit | Factor | Source |
|---|---|---|---|
| Electricity (India grid) | kWh | 0.727 | [CEA India, CO2 Baseline Database User Guide v20.0](https://cea.nic.in/api/cdm-report-version/view-pdf/en/76), Table B, weighted average FY 2023-24 |
| Petrol | L | 2.075 | [UK DESNZ/DEFRA GHG conversion factors 2026](https://www.gov.uk/government/publications/greenhouse-gas-reporting-conversion-factors-2026), petrol (average biofuel blend) |
| Household waste (landfill) | kg | 0.49729 | Same UK set, household residual waste to landfill (497.28993 per tonne, rounded to 5 decimals after dividing by 1000) |
| Car travel (average) | km | 0.16591 | Same UK set, average car, unknown fuel |
| Mains water | m3 | 0.19130 | Same UK set, water supply |

Caveats:

- **Four of the five factors are UK factors used in an India app.** They may differ from Indian conditions.
- **The electricity factor is CO2 only (not CO2e)** and is for FY 2023-24. CEA also publishes 0.729 for the same year excluding imports; the app uses the 0.727 value that includes imports.
- **Direct emissions only.** Upstream (well-to-tank) emissions are not counted.
- Factors are fixed in code. A saved record keeps the CO2e it had when it was saved.

## Tech stack

Versions are read from the repo files. Frontend versions are the exact installed ones from `sustainability-frontend/package-lock.json`; `package.json` declares ranges (for example `^19.2.0` for React).

| Part | Technology |
|---|---|
| Backend | Python 3.11, Django 5.2.19, Django REST Framework 3.18.3, SimpleJWT 5.5.1, django-cors-headers 4.9.0, gunicorn 26.2.0 |
| Async import (dev only) | Celery 5.6.3, Redis 7 (server image), redis-py 8.1.0 |
| Database | PostgreSQL 16 (psycopg2-binary 2.9.13; Neon in the demo) |
| Frontend | React 19.2.3, TypeScript 5.9.3, Vite 7.3.1, Tailwind CSS 4.1.18, React Router 7.12.0, Recharts 3.7.0, axios 1.13.2 (Node 22) |
| Hosting | Render (free web service + free static site), Neon Free |
| CI | GitHub Actions |

## Run locally

Needs Docker and Node 22. Verified from a fresh clone of the `hardening` branch on 2026-11-24.

```bash
git clone <this repo> ecotracker && cd ecotracker

# Backend: API on :8000, PostgreSQL, Redis, Celery worker
cp backend/.env.example backend/.env
# open backend/.env and set DJANGO_SECRET_KEY to a random string of 32+ characters, e.g.
#   python3 -c "import secrets; print(secrets.token_urlsafe(50))"
docker compose up -d --build
curl http://localhost:8000/api/health/        # {"status": "ok"}

# Frontend: dev server on :5173
cd sustainability-frontend
cp .env.example .env                          # VITE_API_URL=http://127.0.0.1:8000/api
npm ci
npm run dev
```

The example `.env` files contain no secrets. Never commit a real `.env`.

## Tests and CI

```bash
docker compose exec backend python manage.py test            # 113 tests, all pass
docker compose exec backend python scripts/smoke_api.py      # 37 checks against the running API
cd sustainability-frontend && npm run lint && npm run build  # no frontend unit tests
```

- **113 backend tests** (run on 2026-12-22 in a throwaway container using the SQLite fallback; CI runs them on PostgreSQL 16). They include fixed-date tests for the month comparison and for the demo seed on the 1st, 28th, 29th (leap year), 31st and March 1.
- **API smoke script:** 37/37 checks locally with the worker; 33/33 against the live API with `SMOKE_NO_WORKER=1` (run 2026-11-23). The smoke script is set up to run in CI with `SMOKE_NO_WORKER=1` (33 checks, no worker); it has not run there yet.
- **GitHub Actions** (`.github/workflows/ci.yml`) runs three jobs on push and pull request: backend (migration check + tests on PostgreSQL 16 + API smoke without a worker), frontend (lint + build) and prod-images (both production Docker images build).
- There are no frontend tests and no automated browser tests.

## Deployment

- **API:** Render free web service in Singapore, built from `backend/Dockerfile.prod`. On start it runs `migrate`, then `seed_demo` (only when `SEED_DEMO=True`), then gunicorn.
- **Database:** Neon Free (PostgreSQL 16, Singapore), direct connection with SSL.
- **Frontend:** Render static site. A `/*` to `/index.html` rewrite rule is a dashboard setting (it is not stored in the repo).
- **Deploys are manual.** Auto-deploy is off; a deploy happens only after CI is green on that exact commit.
- Environment variable names are listed in `.env.prod.example`; values are set in the hosting dashboards. Steps and rollback notes are in [docs/DEPLOY-GATE.md](docs/DEPLOY-GATE.md).

## Known limitations

Full list: [docs/KNOWN-LIMITATIONS.md](docs/KNOWN-LIMITATIONS.md). The top five:

1. Four of five factors are UK values in an India app; electricity is CO2 only; direct emissions only.
2. The free-plan API sleeps and the demo account is rebuilt at every wake-up, so visitor edits are lost.
3. Login tokens are kept in `localStorage`; there is no password reset. Login, refresh and register are rate limited per IP (10/min, per server process); the limit can be bypassed with a fake X-Forwarded-For header until THROTTLE_NUM_PROXIES is set.
4. CSV import has no UI and is switched off in the live demo (no Celery worker or Redis there).
5. No frontend tests; manual checks were done in Chrome only. The server's day (month totals, month comparison, insight, demo seed) is India time (Asia/Kolkata), while the Dashboard "Today" tile and 7-day trend use the viewer's browser date, so a viewer in another time zone can see a different day.

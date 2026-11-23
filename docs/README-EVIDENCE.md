# README evidence (D27, 2026-11-24)

Every factual claim in `README.md`, with the file, command or URL that proves it. A claim with no proof was removed.
Commands marked "run" were run on 2026-11-24 unless another date is given.

| # | README claim | Evidence |
|---|---|---|
| 1 | Live app at ecotracker-web.onrender.com, API health at ecotracker-api-rxxu.onrender.com | `curl -sL -w %{http_code}` on both links: 200 (run) |
| 2 | First load can take about 30 s; server sleeps after 15 min | One measured sample 29.3 s (D26b, `docs/PLAN.md` D26b row, `docs/KNOWN-LIMITATIONS.md` "Frontend hosting and cold starts"); 15 min: render.com/docs/free |
| 3 | Demo box on Login, "Fill in the demo account" | `sustainability-frontend/src/pages/Login.tsx`; screenshot `docs/img/login-demo-box.jpg` |
| 4 | Demo account is public and rebuilt at every wake-up | `backend/core/management/commands/seed_demo.py`; `backend/Dockerfile.prod` CMD; `docs/KNOWN-LIMITATIONS.md` "Demo account (D26b)"; log line "refreshed with 86 entries" on a plain wake-up (2026-11-23) |
| 5 | Screenshots are from the live site as the demo account; Login password masked | Taken in Chrome against ecotracker-web.onrender.com; each image viewed before adding; the masking was done in the page before capture (DOM text replaced). I do not know the password, so I could not search the files for it by value; the five images were each viewed and show no password |
| 6 | Sign up and log in with JWT | `backend/backend/urls.py` (`accounts/register/`, `accounts/login/`); SimpleJWT in `backend/requirements.txt` |
| 7 | Users see only their own records | `backend/core/tests/test_isolation.py`, `test_files_isolation.py` (part of the 105 passing tests) |
| 8 | Five categories; form shows factor, source and a live estimate; server calculates and stores the value | `backend/core/conversions.py` `CATEGORIES`, `calculate_co2e`; `sustainability-frontend/src/pages/Logs.tsx` (`preview`, factor and source text); `docs/img/logs.png` |
| 9 | Dashboard: today, month, all-time, 7-day trend, category split, month comparison | `sustainability-frontend/src/pages/Dashboard.tsx` (`/kpis/total/`, `/kpis/category/`, `/kpis/comparison/`); `docs/img/dashboard.png` |
| 10 | Insight is rule-based arithmetic, shown only with at least 7 logged days last month | `backend/core/utils.py` (`MIN_DAYS_FOR_COMPARISON = 7`, `month_comparison`, `generate_emission_insight`); label "Rule-based insight" in `Dashboard.tsx`; `docs/KNOWN-LIMITATIONS.md` |
| 11 | Reports: category filter, period covered, totals, by-month bars, category split, entries, CSV export | `sustainability-frontend/src/pages/Reports.tsx` (`selectedKeys` filter, `period` derived from entries, "Export CSV"); `docs/img/reports.png`. The period is a label, not a filter |
| 12 | CSV import API exists (Celery), no UI, off in the demo | `backend/core/urls.py` (`files`); `docs/KNOWN-LIMITATIONS.md` "Features that are missing"; `CSV_IMPORT_ENABLED: "False"` in `docker-compose.prod.yml`; live API answers 503 (smoke check, D26b) |
| 13 | Architecture: React static site, Django API on Render, Postgres on Neon, CATEGORIES as single source, frontend reads `/api/categories/` | `docs/DEPLOY-GATE.md` D25 and D26a sections; `sustainability-frontend/src/services/emissions.ts` line 44 (`api.get("/categories/")`); `grep -rn "0\.727\|2\.075\|0\.16591" sustainability-frontend/src` found nothing (run) |
| 14 | Emission factors, units, labels | `backend/core/conversions.py` `CATEGORIES` (read 2026-11-24); same values shown on the Logs screenshot |
| 15 | Sources and the waste rounding, 497.28993 per tonne | `docs/FACTOR-CHECK.md` sections 2, 5 and 6 |
| 16 | CEA 0.727 includes imports, 0.729 excludes; CO2 only; FY 2023-24 | `docs/FACTOR-CHECK.md` section 5 (Table A vs Table B); `docs/KNOWN-LIMITATIONS.md` |
| 17 | Four of five factors are UK; direct emissions only; factors fixed in code | `docs/KNOWN-LIMITATIONS.md` "Emission factors"; `conversions.py` `_UK` |
| 18 | Source links work | `curl` 200 for the CEA PDF and the gov.uk page (run) |
| 19 | Versions: Django 5.2.19, DRF 3.18.3, SimpleJWT 5.5.1, cors-headers 4.9.0, gunicorn 26.2.0, Celery 5.6.3, redis-py 8.1.0, psycopg2-binary 2.9.13 | `backend/requirements.txt` |
| 20 | Python 3.11, PostgreSQL 16, Redis 7, Node 22 | `backend/Dockerfile` and `Dockerfile.prod` (`python:3.11-slim`); `docker-compose.yml` (`postgres:16-alpine`, `redis:7-alpine`); `sustainability-frontend/Dockerfile` (`node:22-alpine`); `ci.yml` (`node-version: 22`, `postgres:16-alpine`) |
| 21 | Frontend versions: React 19.2.3, TypeScript 5.9.3, Vite 7.3.1, Tailwind 4.1.18, Router 7.12.0, Recharts 3.7.0, axios 1.13.2 (exact) | `sustainability-frontend/package-lock.json` `packages["node_modules/<name>"].version` (read 2026-11-24, file not modified); `package.json` declares ranges |
| 22 | Hosting: Render free web service + static site, Neon Free, Singapore | `docs/DEPLOY-GATE.md` line "Render service `ecotracker-api` (free, Singapore, ...) Neon project `ecotracker` (free, Singapore, Postgres 16)"; plan fields read back in D25/D26a |
| 23 | Run locally steps | Run in a fresh `git clone --branch hardening` in a temp directory: `cp .env.example`, key set, `docker compose up -d --build`; `curl /api/health/` returned `{"status": "ok"}` 200; `npm ci`, `npm run lint`, `npm run build` ("built in 1.34s"), `npm run dev` served 200 on :5173. Not done: a manual browser session against the local stack (the smoke script covered the API) |
| 24 | 105 backend tests, all pass | `docker compose exec backend python manage.py test`: "Ran 105 tests ... OK" in the main checkout on 2026-11-24 after D28a (101 earlier that day, also in a fresh clone) |
| 25 | Smoke 37/37 locally | `docker compose exec backend python scripts/smoke_api.py` in the fresh clone: "37/37 checks passed, 0 failed" (run) |
| 26 | Smoke 33/33 on the live API (2026-11-23) | D26b run with `SMOKE_NO_WORKER=1`; recorded in `docs/PLAN.md` D26b row. Not re-run on 2026-11-24, to avoid new throwaway accounts in the demo database |
| 27 | Smoke is not in CI; CI has three jobs (backend, frontend, prod-images) on push and PR | `.github/workflows/ci.yml` |
| 28 | Fixed-date tests for month comparison and the demo seed (1st, 28th, 29th leap, 31st, March 1) | `backend/core/tests/test_kpis_edges.py` (`@patch("core.utils.date", FrozenDate)`); `backend/core/tests/test_seed_demo.py` `SeedOnAwkwardDaysTests`; mutation check in the D27 report |
| 29 | No frontend tests, no browser tests | `sustainability-frontend/package.json` scripts (no test script); `ci.yml` |
| 30 | Prod start order: migrate, seed_demo (only if SEED_DEMO=True), gunicorn | `backend/Dockerfile.prod` CMD; `seed_demo.py` `handle` |
| 31 | Static site rewrite is a dashboard setting, not in the repo | `docs/KNOWN-LIMITATIONS.md` "Frontend hosting"; deep links return 200 (checked 2026-11-23) |
| 32 | Manual deploys, CI green on the exact commit first | `docs/DEPLOY-GATE.md`; auto-deploy OFF noted in D25 |
| 33 | "Server is waking up" after 5 s | `sustainability-frontend/src/services/useSlowLoading.ts`, `components/ui/WakingNotice.tsx` |
| 34 | Env var names in `.env.prod.example`, values only in dashboards | `.env.prod.example`; `docs/DEPLOY-GATE.md` D26b |
| 35 | Top-5 limitations (localStorage tokens, no reset, no throttling; no import UI; no frontend tests; Chrome only; server day is Asia/Kolkata, browser date for Today and trend) | `docs/KNOWN-LIMITATIONS.md` "Security", "Features that are missing", "Testing", "Dates and time zones"; `backend/backend/settings.py` `TIME_ZONE`; `Dashboard.tsx` (`new Date()`); `backend/core/tests/test_server_day.py` |
| 36 | Screenshots taken 2026-11-24; demo data re-seeded at each wake-up so live numbers differ | `docs/img/*` retaken from the live site on 2026-11-24 after the D28a deploy (Dashboard and Logs/Reports show 96 entries, 600.55 kg); seed behaviour: row 4 |

## Not claimed (could not be proved)
- Any performance figure other than the single 29.3 s cold-start sample.
- Any claim that the demo works in Safari, Firefox or on a real phone (Chrome emulation only).
- Any statement about the Render proxy header beyond "proven by curl" (`docs/KNOWN-LIMITATIONS.md`).

# Known limitations (written 2026-11-21, D21b)

Plain list of what EcoTracker does not do or does not guarantee. Read this before you trust a number or deploy.

## Emission factors
- **Four of the five factors are UK government factors used in an India app.** Fuel (petrol), transport (average car), water and waste come from the UK DESNZ/DEFRA 2026 conversion factors. They are not India-specific. A car, a litre of petrol or a cubic metre of water in India may have a different footprint.
- **Electricity is the CEA weighted average for FY 2023-24: 0.727 kg CO2/kWh.** CEA reports **CO2**, not CO2e. Other greenhouse gases from the grid are not included, so the electricity number is a little low compared with a CO2e figure.
- **The 0.727 is the "including cross-border transfers" value.** CEA also publishes 0.729 for the same year excluding imports. We use the first one. See the source notes below.
- **Waste factor: checked against the official files.** `docs/FACTOR-CHECK.md` (2026-11-21) found the row "Household residual waste / Landfill" at 497.28993 kg CO2e **per tonne** (0.49728993 per kg). The factor is stored as 0.49729, rounded to 5 decimals from that value. The owner accepted the rounding.
  - [x] Owner confirmed waste 0.49729 against the official UK 2026 spreadsheet (ticked 2026-11-21 at the owner's explicit request, after reading `docs/FACTOR-CHECK.md`; the owner accepted the 5-decimal rounding)
- **Factors count direct emissions only** (fuel combustion, grid CO2, direct vehicle emissions). Upstream well-to-tank emissions are excluded (for example 0.04399 kg CO2e/km for an average car in the UK 2026 set).
- Food is not tracked. There is no honest single factor for "1 kg of food".
- Factors are fixed in code. Changing a factor does not recompute old records (each record stores the CO2e it had when it was saved).
- **Newer CEA years exist; planned for v1.1, not in v1.0 (owner decision 2026-11-24: keep FY 2023-24, 0.727).** CEA User Guide Version 22.0 (August 2026) lists Table B (including imports) weighted averages of **0.710 for FY 2024-25** and **0.675 for FY 2025-26** (Appendix C, PDF page 33, printed page 28), as read from the PDF text. These two numbers were NOT cross-checked against the Excel database. The FY 2023-24 value is still 0.727 in v22.0.
- The CEA link shown on the Logs page opens the CEA "User Guide" PDF (Version 20.0, December 2024). The 0.727 value is inside it (see below).

### Source notes for factor 0.727 (F27, checked 2026-11-21)
- File: https://cea.nic.in/api/cdm-report-version/view-pdf/en/76 ("CO2 Baseline Database for the Indian Power Sector, User Guide, Version 20.0, December 2024"). Downloaded and read as text (33 PDF pages).
- Where: **Appendix C - Grid Emission Factors, Table B** ("Values for FY 2019-20 to 2023-24, including cross-border electricity transfers"). **PDF page 31 (printed page number "Page 28")**.
- Exact row label: **"Weighted Average Emission Rate Incl RES (2)"**, column **2023-24\***, value **0.727** (unit in the table header: tCO2/MWh, which equals kg CO2/kWh).
- Same value appears in the body text on PDF page 15 ("Weighted Average factor ... = 0.727 tCO2/MWh (Table S)") and PDF page 24 (row 2023-24*, 0.727).
- Table A on the same page (excluding imports) gives 0.729 for 2023-24. The app uses Table B.
- Footnote (2): imports from other countries use an emission factor of zero. The page says values are rounded to two decimals there and the Excel file has more decimals; the CEA text states 0.727 with three.
- The asterisk on 2023-24* is explained as "BM and CM calculation ... accounted for RE generation".
- The CEA guide (page 10) calls the FY 2023-24 captive-power estimate provisional; the 0.727 value itself is not labelled provisional. Newer CEA releases may exist; check when updating.

## Dates and time zones
- **The server's day is India time (Asia/Kolkata, UTC+5:30)** since D28a (2026-11-24): `TIME_ZONE` in settings. It decides "this month", the month comparison, the insight day count and the demo seed. Boundary tests: `backend/core/tests/test_server_day.py` (18:29 and 18:30 UTC, and 2026-11-30 18:30 UTC = 1 Dec IST). Stored dates did not change (plain dates, no migration).
- The server still accepts a date up to UTC today + 1 day. India's day is never ahead of that, so logging "today" in India works.
- **The Dashboard "Today" tile and the 7-day trend use the viewer's browser date, not the server's.** A viewer in another time zone can see a different "today" than the server's month figures; around a month end the two can disagree for a few hours.
- Records already saved keep the dates they were saved with.
- The form uses the browser's local date for the default and the max.
- No real month rollover test was run (a real change from one month to the next). Month comparison logic is covered by unit tests with fixed times only.

## Security
- **Login tokens (access and refresh) are stored in `localStorage`.** Any script injected into the page (XSS) could read them. httpOnly cookies would be safer; not built.
- **No password reset.** The fake forgot-password page and endpoint were deleted. A user who forgets a password cannot recover the account.
- **Login, token refresh and register are rate limited** (10 per minute each by default; `THROTTLE_LOGIN`, `THROTTLE_REFRESH`, `THROTTLE_REGISTER`). Both login routes share one counter. **Counters live in each server process** (Django's local-memory cache), so 2 gunicorn workers count separately and a restart resets them. **The number of proxies in front of the API is unverified:** `THROTTLE_NUM_PROXIES` is unset by default, so DRF trusts the whole `X-Forwarded-For` header and a caller who sends a fake header can dodge the limit until the owner checks Render and sets it. With `THROTTLE_NUM_PROXIES` unset, a caller can also send a victim's IP in `X-Forwarded-For` and use up that IP's limit (proven where clients reach the API directly; on Render it depends on how Render handles the header, not checked). Limits count all attempts, not only failed ones. Users behind a shared IP share one limit. Other endpoints are not throttled.
- Registration says when an email already exists (S7), so it reveals which emails are registered.

## Features that are missing or limited
- **CSV import exists in the backend API (`/api/files/`, processed by Celery) but has no UI.** Checked: the frontend has no upload code and no call to `/files/`. Only API users can import.
- Reports can **export** CSV. The export uses the same columns the importer accepts.
- **The CSV `category` column holds internal keys** (`energy`, `fuel`, `waste`, `transport`, `water`), not the display labels, on purpose: an export can be re-imported by the importer.
- The insight is **rule-based** (plain arithmetic on your own records). There is no machine learning and no AI.
- Reports rows can add up to a cent more or less than the total, because each row is rounded and the total is calculated from unrounded values. A footnote on the page says so.
- Month-over-month percentages are shown only when last month has at least 7 distinct logged days.
- No goals, notifications, community, or settings page (deleted as fake).
- Individuals only. The `Company` model exists internally (one per user).

## Testing
- **No frontend tests.** Only `npm run build` and `npm run lint` run on the frontend.
- Backend: 113 automated tests plus a 37-check API smoke script (33 checks in the no-worker production stack, `SMOKE_NO_WORKER=1`).
- Manual testing: **Chrome only, on the Vite dev server, at 1280 px and 360 px (DevTools device emulation).** Not tested: Safari, Firefox, a real phone, a production build behind a real host, other widths in between.
- CI (GitHub Actions, D23) runs the backend tests (113, on PostgreSQL 16), `makemigrations --check`, frontend lint and build. **The API smoke script is set up to run in CI** with `SMOKE_NO_WORKER=1` (33 checks, no Celery or Redis; `backend/scripts/ci_smoke.sh`). It has not run in CI yet. The 4 upload checks that need the worker still run only by hand: `docker compose exec backend python scripts/smoke_api.py`.
- CI does not run any browser test, and there are no frontend tests. No load testing.

## Found during the D21b walkthrough
All 56 browser checks passed (see `docs/bugs.md`, "D21b final walkthrough"). New small items:
- Reports "Category split" legend wraps tightly at 360 px (F28). Readable, not pretty.
- Dashboard tiles show 1 decimal and the donut caption shows 2 decimals, so the same total can read 25.5 and 25.52 on one screen (F30). Intended.
- The old root commands file was out of date (`cd frontend`, old `docker-compose` command) and has since been deleted (F29).
- The browser walkthrough used headless Chrome driven by a script, not a human. The owner's 10-minute visual check (`docs/DEPLOY-GATE.md`) is still needed.
- Backend-down error state was only run on the Dashboard at 1280 px; the 360 px error state was not run.

## Demo deployment (D24)
- **The demo has no import worker.** The production stack is web (gunicorn) + PostgreSQL + the static frontend. There is no Redis and no Celery worker, so `CSV_IMPORT_ENABLED=False` and `POST /api/files/` answers `503 {"detail": "CSV import is not available in this deployment."}` at once. Everything the frontend uses (auth, emissions, categories, kpis, health) works without Redis; verified by the smoke script (33/33) and a browser run against the production stack.
- If the import is enabled but the broker (Redis) is down, `POST /api/files/` answers `503 {"detail": "CSV import is temporarily unavailable. Please try again later."}`, and the new upload row and its stored file are deleted (D-009), so nothing stays pending. Simulated (mocked `.delay`) in the `broker_down` tests. There are no retries. A broker that is reachable but hangs is not covered. Only the dev stack (with Redis and the worker) is meant to run the import.
- The production API is **JSON only**: the Django admin and the browsable API login were removed (the admin had no registered models). No static files are served by Django, so WhiteNoise is not used.
- Migrations run when the web container starts (`migrate --noinput` before gunicorn). This is safe with ONE web instance. With several instances starting at once, run `migrate` as a separate release step instead.
- HSTS is set to 1 hour only (when `DJANGO_BEHIND_HTTPS_PROXY=True`). `check --deploy` still warns about `SECURE_HSTS_INCLUDE_SUBDOMAINS` (W005) and `SECURE_HSTS_PRELOAD` (W021) on purpose: both are hard to undo and depend on the final domain.
- The frontend image sets cache headers and the SPA fallback only. It adds no CSP or other security headers yet.
- Base images use floating tags (`python:3.11-slim`, `node:22-alpine`, `postgres:16-alpine`, `nginx-unprivileged:1.28-alpine`). Rebuilds can pick up newer patch versions.

## Free-tier hosting (D25, checked 2026-11-22)
Backend: Render free web service `ecotracker-api` (Singapore). Database: Neon Free (Singapore, Postgres 16).
- **The API sleeps.** Render spins a free web service down after 15 minutes without traffic. The next request takes about one minute while it spins up ([render.com/docs/free](https://render.com/docs/free)). The measured first-response time is in `docs/PLAN.md` (D25 row).
- **750 free instance hours per workspace per month.** A running service uses them; a spun-down one does not. If they run out, Render suspends the free services until next month (same page).
- **Outbound bandwidth and build minutes are capped.** With no payment method on the account, Render suspends free services (bandwidth) or disables new builds (build minutes) instead of charging (same page). Owner confirmed on 2026-11-22: no card on file.
- **Rollbacks only go back 2 deploys** on a free service (same page).
- **Neon Free:** compute scales to zero after 5 minutes idle (adds a short wait on the first query), 1 GB storage per project, 100 CU-hours per month, 6 hours of history ([neon.com/docs/introduction/plans](https://neon.com/docs/introduction/plans), summary of the page, checked 2026-11-22). Running out of CU-hours suspends compute; data is not deleted.
- **Neon connection:** the direct (not pooled) connection string is used, because the container runs migrations at start and Neon lists migrations as a direct-connection job ([neon.com/docs/connect/connection-pooling](https://neon.com/docs/connect/connection-pooling)). SSL is required by Neon ([neon.com/docs/connect/connect-securely](https://neon.com/docs/connect/connect-securely)); `DATABASE_SSL_REQUIRE=True` and `sslmode=require`.
- **Render's HTTP to HTTPS redirect happens at Render's edge** (301 with a non-Django body). Django's own redirect is on too (`DJANGO_BEHIND_HTTPS_PROXY=True`); HTTPS requests were not redirected, so the proxy header is being sent. This was proved by `curl`, not read from Render docs (no official page naming the header was found).
- Auto-deploy is OFF. Deploys are manual, after checking CI is green on that commit.
- The API issues no cookies (JWT in the JSON body), so there are no cookie flags to check at login.
- Smoke script runs against the live URL leave throwaway accounts (`smoke_a_*`, `smoke_b_*@example.com`) in the Neon database.

## Frontend hosting and cold starts (D26a, 2026-11-22)
- **First request after idle is slow:** first load after idle took 18 to 29 s in 3 samples; Render says up to about a minute. Measured: API 22.8 s once on 2026-11-22 (curl, D25); 18.1 s in the browser after 17 minutes idle (both include Neon waking from scale-to-zero after 5 minutes; they were not measured separately); and 29.3 s on 2026-11-23 (curl, D26b, after 17+ minutes idle with migrate and seed at boot: from the log, about 10 s for Render to start the instance, about 9 s for migrate plus seed including waking Neon, and about 3 s for gunicorn). The app shows "Server is waking up" after 5 s of loading.
- Frontend: Render static site (global CDN, no region choice). Free static sites count against the workspace's included 5 GB bandwidth and 500 pipeline minutes per month (render.com/pricing and render.com/docs/build-pipeline, read directly 2026-11-22).
- **SPA rewrite rule is a manual dashboard setting** (Source `/*`, Destination `/index.html`, Action Rewrite). The Render MCP tool cannot set it, and it is not stored in the repo. Without it a hard refresh on `/login` or `/dashboard` returns 404. Set by the owner and checked on 2026-11-23: `/`, `/login`, `/signup`, `/dashboard`, `/logs`, `/reports` and `/nope` return 200; a missing file under `/assets/` still returns 404. If the static site is ever recreated, add the rule again.
- The proxy header (`X-Forwarded-Proto`) is **proven by curl, not documented by Render**: HTTPS requests are not redirected, so it is being sent. Render could change this without notice.
- CORS: an `Origin` with a trailing slash is also accepted by the API (same host). Browsers never send one, so this is not a risk.
- Access tokens last 60 minutes and refresh tokens 1 day. A timeout, network error or 5xx during refresh no longer logs the user out; only a rejected or missing refresh token does.

## Demo account (D26b)
- `demo@example.com` is rebuilt at EVERY container start by `seed_demo` (only when `SEED_DEMO=True`): the demo user's entries are deleted and recreated. On the free plan a container starts on every deploy AND every wake-up after 15 minutes idle (checked in the log on 2026-11-23: a plain wake-up printed "refreshed with 86 entries"). **Visitor edits to the demo account are lost** at the next wake-up or deploy. Other accounts are never touched.
- The demo password is **public by design**: it is shown on the Login page. It is set as `DEMO_PASSWORD` on the API and `VITE_DEMO_PASSWORD` on the static site (build time), and is not in git. Anyone can log in as the demo user, so never put real data in it.
- **If the seed fails, the API still starts** (a failed seed must not take the whole API down). The failure is printed in the Render log as a Python error followed by `seed_demo failed, starting anyway`. In that case the demo login is missing or stale until the next successful start. Check the log after each deploy.
- The seeded dates are relative to the day (India time) the container starts; an instance that runs for days does not add new days.

## Cosmetic (not fixed, from `docs/bugs.md`)
- On a 390 px phone the Dashboard "CO2 Consumption Trends" title wraps to 3 lines and its total wraps.
- The "SUN" label sits tight against the chart edge on a phone.
- Logs category cards are laid out 3 + 2 on desktop (last row not centred).
- Reports "Category split" legend wraps tightly at 360 px (F28; same item as above under D21b).
- A real value below 0.005 kg shows as "<0.01 kg" (a fixed rule in `formatKg`); the exact value is stored and exported in the CSV.

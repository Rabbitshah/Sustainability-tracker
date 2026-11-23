# EcoTracker hardening plan (agreed 2026-11-03)

Goal: resume-ready personal carbon tracker. Live, tested, secure, documented. No deadline; finish ASAP. ~1 hr/day, 6 build days + 1 buffer day per week. Jarvis (separate project) has priority; this project must never depend on it.

## STATUS (update after every day)
| Day | State | Note |
|---|---|---|
| D1 | DONE | Docker up on Mac. API :8000 OK, Celery ready. |
| D2 | DONE except UI pass | `backend/scripts/smoke_api.py` = 24/39 in Docker. Baseline in `docs/bugs.md`. UI table in bugs.md still empty (user fills). |
| D3 | DONE | Commit 510378b. `git ls-files` shows no secrets. |
| D4 | DONE | Purged tokens.txt, db.sqlite3, media/, __pycache__ via git filter-repo; force-pushed main, pushed hardening. Fresh GitHub clone has none. Backup: ~/Projects/Sustainability-traker-backup-2026-11-03 (still holds secrets; delete after D5). Secrets were exposed: rotate on D5. |
| D5 | DONE | Env-only settings; boot refuses without 32+ char DJANGO_SECRET_KEY; DEBUG/CORS/ALLOWED_HOSTS safe defaults; new local key in gitignored backend/.env (old JWTs invalid). Smoke 26/39 (S4 fixed). Prod key must be set on the host at deploy (D25). |
| D6 | DONE | Postgres 16 service + pg_data volume; DATABASE_SSL_REQUIRE env (default False); direct deps pinned to versions in the image. Clean clone: migrate OK, register 201, vendor=postgresql, smoke 26/39. Local sqlite data not migrated. |
| D7 | SKIPPED | Buffer day not used. Week-1 summary written. User's UI pass still empty. Frontend build + lint re-checked: pass. |
| D8 | DONE | IsAuthenticated default, per-view overrides removed, company/co2e_impact/owner read-only, ai_advice never falls back to all users. Smoke 31/39 (S1, S2 fixed; I4 permission part fixed). |
| D9 | DONE | `core/conversions.py` CATEGORIES = one table (energy, fuel, waste, transport, water, food) with unit + factor; `GET /api/categories/` feeds the frontend; unknown category/wrong unit -> 400; no 1.0 fallback; co2e recalculated on update; unit filled from category. Smoke 34/39 (C1, C2 fixed). ALL FACTORS ARE UNVERIFIED TEST DATA: TODO(user) in conversions.py. |
| D10 | DONE | Register runs Django `validate_password` (field errors). Emission `value` must be >0 and <=1,000,000; `date` not in future. API errors stay DRF default (`{field:[msgs]}` / `{detail}`); only addition is a JSON `handler404` (unknown URLs returned HTML). Signup shows server errors. Smoke 37/39 (S3, C3 fixed). Email lowercased at register + login (`LoginSerializer` via SIMPLE_JWT `TOKEN_OBTAIN_SERIALIZER`, routes unchanged); dev DB had 0 mixed-case users. Lockfile noise discarded, `npm ci` in use. |
| D11 | DONE | 25 tests in `backend/core/tests/` (conversions, auth, isolation), ~3.5 s, no Celery/Redis, no hardcoded factors. Run: `docker compose exec backend python manage.py test -v 2`. Mutation-checked (see commit msg). Smoke still 37/39. |
| D12 | DONE | 50 tests total (~6.4 s). Added validation (POST+PATCH), CRUD, file ownership, misc endpoints, KPI grouping, ai_advice cases, PDF-with-data. C5 fixed (real days in last month). 7 mutation checks. Smoke 37/39. |
| D13 | DONE | CSV only (server-derived read-only `file_type`), max 2 MB / 5,000 rows, UTF-8 + header check, all-or-nothing import reusing `EmissionRecordSerializer`, `UploadedFile.status/error/rows_imported` (migration 0007), idempotent task with logging. pandas and pdfplumber/pdf_parser removed. 71 tests (~9.6 s), smoke 39/39 (bad-CSV check now polls `/api/files/<id>/`). No upload UI exists (not built). Existing 33 dev upload rows show status `pending` (old rows, never re-run). |
| D14 | DONE (buffer day) | Frontend contract audit added to bugs.md (F4-F16, static, NOT the UI pass), 8 contract tests (79 total), no production code changed. Week-2 checkpoint: tests PASS (79), isolation PASS, UI pass NOT DONE (yours), factor sources NOT DONE (yours). See docs/week2-summary.md. |
| D15 | DONE | UI pass moved to D21 (baseline pages are being rewritten). F4 fixed in `emissionsApi`; top-level error boundary; deleted Community, Notifications, Goals, SetGoals, Settings, ForgotPassword (+ routes/links) and backend forgot-password (S6). 79 tests OK, smoke 38/38, build+lint pass. |
| D16 | DONE | Backend `label` in CATEGORIES and /api/categories/ (80 tests). Logs rewritten from the API (quantity + unit + live estimate, inline errors, loading/empty/error states). Dashboard add-log form removed, link to /logs, API labels in donut/table. Browser walkthrough: all 6 categories saved, preview = stored co2e at 2 dp, 0/empty/negative/1,000,001/future date all show inline errors. F5, F6, F12 fixed; F10, F13 partial (Reports still open). New: F17 time zone, F18 sort. Deleted AddLogForm, Modal. |
| D17 | DONE | Server accepts date <= UTC today+1 (80 tests, boundary mutation-checked); frontend uses the local date; one shared token refresh, redirect to /login on failure, guard checks the JWT pair (`isAuthenticated` removed); Dashboard/Reports error + Retry, real Login messages, PDF button deleted; `VITE_API_URL` + `.env.example`; not-found route; Topbar search deleted. Browser walkthrough a-g all PASS (see bugs.md). F1, F3, F7, F8, F9, F16, F17 fixed. |
| D18 | DONE | Insight text audited (only figures from the user's records; empty account gets one sentence, no numbers), API ordering date desc + id desc (F18), PDF label "Rule-based insight". Dashboard: real data only, empty state, Rule-based insight card; AIInsights page+route deleted; Login/Signup fake buttons/claims removed (F19); orphan files deleted. 83 tests, smoke 38/38, 3 mutation checks. F11 partial (Reports open), F14, F18, F19 fixed. |
| D19 | DONE | Reports rebuilt on real data (API labels, filters by key, newest first, CSV `date,category,value,unit,co2e_kg`, half-up rounding). Server decides month-over-month fairness: >= 7 distinct logged days last month (`/kpis/comparison/`, insight text); Dashboard "% vs yesterday" removed. `download_report` endpoints, `reports.py`, their tests and reportlab deleted. Signup footer removed. 87 tests, smoke 38/38, 2 mutation checks on the 7-day rule. F10, F11, F13 fixed. New: F21 Landing claims. |
| D20 | DONE | 5 sourced factors (CEA India grid, UK DESNZ/DEFRA 2026), Food dropped, `source`/`source_url` served and shown on Logs cards, `co2e_impact` now 5 dp (migration 0008). Fresh-account walkthrough: stored co2e = factor exactly for all 5. 88 tests, smoke 38/38, 1 mutation check. Old dev rows with category food/banana/electricity remain (see bugs.md). |
| D21a | DONE | Cleanup: 18 old dev rows deleted (backup CSV outside repo), exact source URLs, honest Landing (F21), Reports footnote, stray PDF comments, `/kpis/monthly/` removed (85 tests, smoke 37/37), walkthrough.md deleted, 360 px fixes (sidebar, Dashboard table). Findings F22-F27 in bugs.md. |
| D21b | DONE (owner items open) | F22-F26 fixed in separate commits (`formatKg`, Landing at `/`, Reports order, 40 px tap target, bar chart), F27 checked (0.727 = CEA Appendix C Table B, PDF p.31), `project_overview.md` deleted. Browser walkthrough 56/56 PASS at 1280 and 360 px (scripted headless Chrome, see bugs.md). New: `docs/KNOWN-LIMITATIONS.md`, `docs/DEPLOY-GATE.md`, `docs/week3-summary.md`. 85 tests OK, smoke 37/37, build + lint pass. STILL OPEN for the owner: factors check (waste = OWNER TO CONFIRM), the 10-minute visual check, tokens.txt, backup CSV. These gate D25. |
| D23 | DONE | `.github/workflows/ci.yml`: backend (Postgres 16, Python 3.11, `makemigrations --check`, 85 tests) and frontend (Node 22, lint, build). Actions pinned to v7 (verified with `gh api`). First run RED and found a real bug: `packaging` was missing from a clean install (kombu imports it, does not declare it) -> pinned. Green run 44881907534 (backend 49 s, frontend 23 s). Red proof: throwaway branch `ci-red-check` failed the backend job (run 44882003558), then deleted locally and on origin. Smoke stays out of CI. |
| D24 | DONE | Production containers, run locally (no deploy). Backend: `Dockerfile.prod` (gunicorn 26.2.0, non-root uid 10001, healthcheck, migrate at start), 366 MB. Frontend: Node 22 build + unprivileged nginx with SPA fallback, 82 MB. `docker-compose.prod.yml` (web + Postgres + frontend, no Redis/Celery) + `.env.prod.example`. Prod config: JSON-only API, admin and browsable login removed, `DJANGO_BEHIND_HTTPS_PROXY` flag, `CSV_IMPORT_ENABLED` (503 when off). 89 tests; smoke 37/37 dev, 33/33 prod stack (`SMOKE_NO_WORKER=1`). `check --deploy`: 4 warnings with HTTPS off (expected), 2 explained with it on. CI job `prod-images` green (run 44884878136). `makemigrations --check` proved: exit 1 on a missing migration. |
| D24b | DONE | Owner's visual-check fixes: shared Logo + EcoTracker brand text, Signup box removed, Dashboard cards (no double borders, equal height, donut not clipped), all kg values 2 decimals via `formatKg` (closes F30), 7-day chart labels + y-axis, Logs cards, Reports legend/table on phone, oversized-quantity messages (client + server, tested), single empty-state button, distinct Reports icon, `<1%` donut shares, Landing headline/grid, trend total fix (F45). F32-F45 FIXED in bugs.md. 91 tests, smoke 37/37. Dev account visualcheck@example.com deleted (11 records). The visual-check row in DEPLOY-GATE is the owner's. |
| D25 | DONE | Backend live: https://ecotracker-api-rxxu.onrender.com (Render free web service `ecotracker-api`, Singapore, Docker, branch `hardening`, auto-deploy off; deployed commit 14c6b40, CI run 45008525546 green). DB: Neon free project `ecotracker` (Singapore, Postgres 16, direct connection, SSL). 25 migrations applied at container start. Smoke `SMOKE_NO_WORKER=1` 33/33 three times (right after deploy, right after a cold start, warm). First response after 15+ min idle: 22.8 s (warm 0.3 s). HTTP gets 301 to HTTPS, no redirect loop; HSTS max-age=3600; unlisted Origin gets no CORS header; 404 is JSON; /admin/ and /api-auth/ are 404. CORS/CSRF still placeholder until D26. See KNOWN-LIMITATIONS "Free-tier hosting". |
| D26a | DONE except one owner step | Frontend live: https://ecotracker-web.onrender.com (Render static site `ecotracker-web`, auto-deploy off, branch `hardening`, deployed commit 81e2000, CI run 45046822905 green; Node 22.22.0 via `NODE_VERSION`; `VITE_API_URL` = API URL + `/api`). API `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` = the frontend origin (curl: real origin gets `access-control-allow-origin`, unlisted origin gets none). Code: 'Server is waking up' notice after 5 s (Dashboard, Logs, Reports, Login, Signup), 90 s axios timeout, a failed token refresh logs out only on a rejected/missing token. Browser: landing, signup, one entry (10 kWh = 7.27 kg), logout OK, no CORS errors. After 17 min idle: notice at 5.0 s, dashboard loaded at 18.1 s with the access token replaced by refresh, no logout. NOT DONE: SPA rewrite rule (`/*` to `/index.html`) must be added by the owner in the Render dashboard (the MCP tool cannot set it); until then `/login` and other deep links return 404 on a hard refresh. Throwaway UI account: smoke_ui_k7q3x9@example.com. |
| D26b | DONE (smoke-account cleanup done 2026-11-24 after owner approval) | `seed_demo` command (flag `SEED_DEMO`, password from env `DEMO_PASSWORD`, only the demo user's records, 9 tests, mutation-checked, backend suite 100 tests) runs after `migrate` in the prod entrypoint; a failed seed logs and the API still starts. Login page shows a public "Demo account" box when `VITE_DEMO_PASSWORD` is set at build time (password is not in git; see the Login page). Live deploys from 83183f8 (CI run 45052353219 green): API log "Demo account demo@example.com created with 86 entries"; static bundle has the demo-box strings. Chrome on the live site at 390 and 360 px: hard refresh on /login, /signup, /dashboard, /logs, /reports all 200, /nope shows the app's own 404 page; demo box click logs in (no typing); Dashboard (today 19.73, month 261.51, all-time 541.14, 86 entries, 7-day trend 78.50), Logs (10 recent rows), Reports (total and all 5 category totals, months 261.51 / 279.64) all equal sums recomputed from the API data; month comparison card and insight say 26.0% higher (11.37 vs 9.02 kg/day, October has 31 days); no horizontal overflow, no console errors. Cold start (one sample): 29.3 s. Smoke SMOKE_NO_WORKER=1 33/33. GitHub created the CI run for 3118087 about 10 minutes late (run 45052700071, success); the empty commit 83183f8 was not needed. Closes the D26a rewrite step. |
| D27 | DONE | Cleanup (owner approved by exact username): 11 smoke accounts deleted in one transaction with a self-check, users 12 to 1, records 92 to 86 (the 91 expected was my miscount: the 11 accounts held 6 records, not 5); `demo@example.com` untouched (86). Seed test on 5 fixed dates (1st, 28th, 29th leap, 31st, March 1): last month always has at least 8 logged days and is comparable; mutation check: empty LAST_MONTH_DAYS and day 31 are caught, shrinking the list to 2 or 4 days is NOT caught (the 42-day window already covers it on those dates). Backend suite 101 tests. 5 live screenshots in `docs/img/` (all under 300 KB, each viewed, Login password masked in the page). Root `README.md` written; run-locally steps run from a fresh clone (health 200, 101 tests, smoke 37/37, npm ci/lint/build, dev server 200). Claim-by-claim proof in `docs/README-EVIDENCE.md`; all README links checked (relative exist, external 200). No tag, repo stays private, history untouched (D28). |
| D28a | DONE | Local dev stack restored (`docker compose up -d`: db, redis, backend, celery). "Today" bug: the server day came from `date.today()` under `TIME_ZONE='UTC'` (month totals, month comparison, insight day count, demo seed); the Dashboard Today tile and 7-day trend use the browser date. Fix = one setting, `TIME_ZONE='Asia/Kolkata'` (no migration, stored dates unchanged, date validation still UTC today + 1 day); 4 boundary tests (18:29 UTC, 18:30 UTC, 2026-11-30 18:30 UTC = 1 Dec IST, validation, seed with 8+ last-month days), mutation-checked with TIME_ZONE UTC, Kathmandu, Dubai and validation slack 0. `formatKg` shows "<0.01" for a real value that rounds to 0.00 (checked on the LOCAL stack with 0.0001 m3: Logs, Dashboard, Reports, chart total); one caller, Reports monthly bars, now uses `formatDecimal` so the string does not become NaN. Recharts width(-1) warning fixed with `initialDimension` on 4 containers (console clean on Dashboard and Reports). README: frontend versions are exact (from package-lock.json); the UTC line reworded. Backend suite 105 tests. Deployed from ae95654 (CI run 45261308454 green): API first, then static site; API log "Demo account ... refreshed with 96 entries" (86 under the old UTC day; the seed now includes the IST day), no password in the log. Live (Chrome, demo user, 24 Nov IST): Today 18.13 kg (3 entries), month 254.05, all-time 600.55 (96 entries), 7-day 79.14, insight 5.3% lower (10.59 vs 11.18 kg/day): all equal sums recomputed from the API. dashboard.png and dashboard-390.png retaken (logs.png, reports.png still show the older 86-entry data). CEA: Version 22.0 (Aug 2026) exists; no factor changed (see DEPLOY-GATE). |
| D28 | TODO | Polish, tag v1.0, public-repo decision, history purge decision (F28-F30). |

## Decisions
- Audience: individuals. Keep `Company` model internally, no rename.
- Hardening rank: secrets > auth > tests > validation > Postgres+Docker > CI > deploy > docs. No perf work.
- AI (decided 2026-11-18): rule-based advice only for v1, labelled "Rule-based insight". No LLM, no fake chat (the original LLM days are removed from the plan). Never claim "ML".
- Delete fake features (decided 2026-11-18): Community, Notifications, Goals, SetGoals, ForgotPassword page, whole Settings page (F15). Logout stays in topbar/sidebar. Backend forgot-password endpoint, its tests and its smoke check are deleted too (S6).
- UI pass moves from D2/D14 to D21, done by the user on the rebuilt pages.
- HARD GATES: no deploy (D25) until the user fills the D21b UI acceptance pass; factor sources are DONE (D20); README emission-factors section (D27) must include the UK-factors-in-an-India-app caveat from `docs/KNOWN-LIMITATIONS.md` (D21).
- Browser walkthroughs (decided 2026-11-18): Claude CAN drive Chrome DevTools. At D16, D17, D18 and D21 Claude runs an in-browser walkthrough against the real API and fills the UI table in `docs/bugs.md` (PASS/FAIL per flow + what was seen). Screenshots go to `docs/screenshots/` (untracked until D27). At D21 the user does a final 10-minute visual check; that check still gates deploy (D25).
- Dashboard "Add New Log" form is REMOVED (F6); replaced by a "Log activity" link to /logs (two entry forms drift).
- Category display labels come from the backend: `label` in `CATEGORIES`, returned by `GET /api/categories/`. The frontend keeps no label map.
- Topbar search box (does nothing) is deleted in D17 together with a catch-all "not found" route.
- No test tokens left in /tmp or in files.
- Percentages on tiny bases are noise (decided 2026-11-19). Remove "% vs yesterday" from the Dashboard. Month-over-month percentages (Dashboard cards AND the insight) are shown ONLY if last month has entries on at least 7 distinct days. Otherwise no percentage, and the insight says "Last month has too few logged days (N) to compare fairly. Keep logging." (N = distinct logged days last month).
- The SERVER decides whether the comparison is valid and returns it in /kpis/ (additive fields, e.g. `last_month_days_logged` and a boolean). The frontend does not recompute it.
- The `download_report` endpoint, its URL, its tests and the reportlab dependency are DELETED. Reports has CSV export.
- Signup footer: remove the year.
- D18 is split (decided 2026-11-19): D18 = Dashboard honesty, insight text, AIInsights page deleted, F18, F19, orphan files. D19 = Reports (F10, F11, F13, F14 as it applies to Reports). D20 skipped (no LLM). Week 3 now ends at D21.
- Dashboard: delete eco score, "Daily Goal Met", the fixed 12 kg goal and every invented number. No replacement goal feature. "AI Personal Insight" becomes "Rule-based insight" and shows only the real `/kpis/ai_advice/` text; with no data one plain sentence, no numbers.
- AIInsights page, its route and its sidebar item are deleted; the Dashboard insight card is the only place the insight shows.
- F19: remove the "12,000+ people" claim and the Google, Support, Terms and Privacy buttons from Login and Signup.
- Insight text audit: every number or claim in `generate_emission_insight` must come from the user's own data or from `CATEGORIES`.
- `download_report` endpoint: if it makes a real PDF, keep it; if fake, delete it with its URL, tests and unused imports/dependencies.
- F17 (decided 2026-11-19): the server accepts a date up to UTC today + 1 day and rejects only later dates. The frontend uses the LOCAL date for default and max. No time-zone field.
- F18 (Dashboard same-day sort) is fixed in D18.
- The PDF export button is DELETED (it downloaded a .txt). No replacement.
- The user deletes `backend/tokens.txt` and `backend/media/uploads/tokens.txt` themselves; Claude does not touch them.
- Product rules: `value` is always an activity QUANTITY (the server multiplies by the factor). Transport = "car km (average)": no Bike/Walk/Metro modes. `value` must stay > 0; the UI blocks 0 with a message.
- D20 factors (decided 2026-11-21, sourced and verified by the user). Food category DROPPED ("1 kg of food" has no honest single factor). Factors as Decimal strings, full precision:
  - energy 0.727 kg CO2/kWh: Central Electricity Authority (India), CO2 Baseline Database for the Indian Power Sector, weighted average, FY 2023-24.
  - fuel 2.075 kg CO2e/L: petrol (average biofuel blend), UK DESNZ/DEFRA GHG conversion factors 2026.
  - transport 0.16591 kg CO2e/km: average car (unknown fuel), same UK 2026 set.
  - water 0.19130 kg CO2e/m3: water supply, same UK 2026 set.
  - waste 0.49729 kg CO2e/kg (497.28993 per tonne): household residual waste to landfill, same UK 2026 set.
- D20 labels (keys unchanged): energy "Electricity (India grid)", fuel "Petrol", waste "Household waste (landfill)", transport "Car travel (average)", water "Mains water".
- D20: each `CATEGORIES` entry gets `source` (short text: name and year) and `source_url`, both served by `/api/categories/`; Logs cards show the source line under the factor. Three factors have 5 decimals, so `co2e_impact` goes to 5 decimal places (migration) so a 1-unit entry stores the factor exactly.
- Moved to D21: Landing page false claims (F21), stray Dockerfile/settings PDF comments, unused `/kpis/monthly/` endpoint (delete with its tests if nothing calls it; show the grep), and the UK-factors-in-an-India-app caveat in `docs/KNOWN-LIMITATIONS.md` (not in code).
- D21 is split (decided 2026-11-21). D21a = cleanup. D21b = final walkthrough, `docs/KNOWN-LIMITATIONS.md`, deploy gate checklist, week-3 summary. All later days shift by one; the D28 buffer is absorbed (Week 4 is now D23-D28).
- Old dev rows whose category is not in `CATEGORIES` (food, banana, electricity) are test data. D21a: dump them to a CSV OUTSIDE the repo, show counts and path, then delete only those rows, in the dev DB only.
- `source_url` points to the exact release page: UK = https://www.gov.uk/government/publications/greenhouse-gas-reporting-conversion-factors-2026 ; India electricity = https://cea.nic.in/api/cdm-report-version/view-pdf/en/76 . The https test stays.
- Landing (F21): TRUE claims only (sign up; log in 5 categories; sourced factors; dashboard; reports with filters + CSV; "rule-based" insight, never "AI"/"machine learning"). No integrations, PDF, community, user counts, testimonials, stats or copyright year. Sections that cannot be made true are deleted.
- Reports gets the footnote "Totals are calculated from unrounded values."
- Stray PDF mentions in Dockerfile and settings.py comments are deleted. `/kpis/monthly/` is deleted if nothing calls it. `walkthrough.md` is deleted if it only describes the UI.
- D21b decisions (2026-11-21). After D21b: CI, prod containers, deploy, README, polish (Week 4 numbering as above).
  - F22: ONE shared half-up kg formatter (`services/format.ts` `formatKg`) used by Dashboard, Reports, Logs and the charts. After the change `grep -rn "toFixed(" sustainability-frontend/src` returns only the helper. No new test framework.
  - F23: `/` shows Landing to anonymous visitors; logged-in users go to the Dashboard. `/landing` keeps working or redirects (stated in the commit).
  - F24: Reports title first, filters below, at 360 px.
  - F25: Signup and Login show-password buttons get a tap target of at least 40 px.
  - F26: Reports monthly chart uses bars if that is a few-line change; otherwise defer and say why.
  - F27: find 0.727 (FY 2023-24 weighted average) in the CEA PDF at https://cea.nic.in/api/cdm-report-version/view-pdf/en/76 (Appendix C emission factors). Report page and exact row label. If not found: STOP that item, change no factor.
  - `project_overview.md` (stale) is deleted; if it holds anything unique, tell the owner first.
  - Hours for week 2 and week 3 are "not recorded" (written exactly so).
  - The owner approved pushing the unpushed commits at the END of D21b, normal push, no force, after everything passes.
- D23 CI (decided 2026-11-21): CI only; later days as listed in the Plan section. One workflow, two jobs. Backend: PostgreSQL service with the same major as docker-compose (16), Python as in the backend Dockerfile (3.11), pinned `requirements.txt`, `manage.py makemigrations --check --dry-run`, `manage.py test`. Frontend: Node pinned to what Vite requires, `npm ci`, lint, build.
- The smoke script stays OUT of CI (needs Celery and Redis); noted in `docs/KNOWN-LIMITATIONS.md`.
- No secrets in the workflow. Dummy `DJANGO_SECRET_KEY` (32+ characters, tests only). `permissions: contents: read`. `concurrency` cancels superseded runs. Triggers: push and pull_request on `hardening` and `main`. Actions are pinned to major version tags that were verified to exist.
- F28, F29, F30 are polish (D28); not touched on D23. The CI status badge goes in the README at D27. Repo visibility is the owner's decision; Claude does not change it.
- CI must be able to fail: proved with a throwaway branch `ci-red-check` (one backend test broken on purpose), deleted afterwards. `hardening` never contains the broken test.
- Repo visibility (owner decision, 2026-11-21): PRIVATE. Claude does not change it; the owner runs the change on GitHub. Not verified: Actions minutes limits for a private repo and whether the chosen hosts can read a private repo (check at D25).
- CEA 2023-24 electricity value: the guide (page 10) calls the FY 2023-24 captive-power estimate provisional; the 0.727 itself is not labelled provisional (see `docs/KNOWN-LIMITATIONS.md`, `docs/FACTOR-CHECK.md`).
- D24 (decided 2026-11-21): production containers, run locally. No deploy; hosts are chosen at D25, Claude picks none.
- Demo topology = web (gunicorn) + PostgreSQL only. No Redis, no Celery worker in the demo. Dev compose keeps Celery. CSV import has no UI; the demo has no import worker (documented in KNOWN-LIMITATIONS). With no worker the import endpoint must answer with a clear error, never hang or 500.
- Static files: decided by reading the Django and WhiteNoise docs. Prod is JSON-only (no admin, no browsable API), so Django serves no static files and WhiteNoise is not added. The frontend is served by its own container.
- The frontend production image serves the SPA with history-API fallback (reload of /dashboard, /logs, /reports and unknown URLs return index.html).
- `.claude/` goes in `.gitignore`; `handoff.md` stays local via `.git/info/exclude`. The merged leftover worktree branch `worktree-d21b-docs` was removed after `git branch --merged` showed it merged.
- CI gets a job that builds both production images (nothing pushed).
- D24b (decided 2026-11-22), approved by the owner after the visual check. Part 1 (must): (1) Signup: remove the empty dark-green box or replace it with the logo and one TRUE line; (2) one shared `Logo` component (the Landing leaf) in sidebar, phone header, Landing, Signup, Login; (3) Dashboard: fix the clipped donut, remove card-in-card double borders, equal chart-card heights; (4) brand text "EcoTracker" everywhere, delete the "SaaS Dashboard" subtitle; (5) ALL kg numbers use the shared `formatKg` with 2 decimals (closes F30); `toFixed(` only in the helper.
- D24b Part 2 (polish, after Part 1): (6) 7-day chart shows all 7 labels and a y-axis; (7) Logs cards aligned, less cramped; (8) Reports legend values never wrap, phone table scrolls inside its card; (9) client check against 1,000,000 plus a custom server message for the digit-limit error, with a test (mutation-checked); (10) CSV category column stays internal keys (so exports can be re-imported), one line in KNOWN-LIMITATIONS; (11) Dashboard empty state has one "Log activity" button; (12) Reports nav icon differs from Logs; (13) donut shows "<1%" for tiny non-zero shares; (14) Landing headline line break and 3+2 card grid hole fixed, copy stays true.
- D24b housekeeping: delete the throwaway dev account visualcheck@example.com and its entries (dev DB only, counts shown); stop the background Vite server; the visual-check row in DEPLOY-GATE is the owner's.
- D25 (decided 2026-11-22): deploy BACKEND + DATABASE only (frontend is D26). Backend: Render web service (Docker, `backend/Dockerfile.prod`), name `ecotracker-api`. Database: Neon Postgres, project `ecotracker`. NOT Render Postgres (free Render Postgres expires 30 days after creation, per render.com/docs/free).
- D25 topology: web + Postgres only, no Redis, no worker, `CSV_IMPORT_ENABLED=False`. Repo is PRIVATE (checked with `gh repo view`). GitHub Actions verified on the private repo (run 45002896092, success). Whether Render can read the private repo is NOT yet verified; it is checked at the first deploy.
- D25 safety: FREE instance types only, read back after creating; new resources only; nothing deleted without asking; secrets are never printed or committed. Deploy branch is `hardening` for now (switch to `main` at the v1.0 merge).
- Visual-check row NOTE (text only, tick unchanged): on 2026-11-22 the owner completed the remaining checks himself. Back button after logout shows no app data; duplicate-email signup shows the error; the last 5 screenshots were viewed. Known polish accepted: "SUN" label slightly clipped; Reports desktop legend/period wrap; 0.0001 m3 shows 0.00 kg (D28: show "<0.01 kg" for tiny non-zero values).
- Stack stays: Django/DRF/SimpleJWT, Celery+Redis, React/Vite/TS/Tailwind. No Redux/TanStack Query.

## NOT doing
Community/leaderboards, notifications, goals, 2FA, AI chat, RAG, model training, PDF bill parsing (cut first), perf tuning, mobile, i18n, Company rename.

## Plan
Week 1 Safe and running
- D1 Docker up. DONE.
- D2 Manual end-to-end pass, docs/bugs.md.
- D3 Untrack secrets/db/uploads. DONE.
- D4 Purge from history (git filter-repo or BFG), force-push, fresh-clone check. Done when `git log --all -- backend/tokens.txt` is empty.
- D5 Env-only settings, new SECRET_KEY, .env.example. Done when prod mode refuses to boot without secret. Also DEBUG default False, ALLOWED_HOSTS and CORS from env (bugs S4).
- D6 Postgres in compose + volume, fix `ssl_require`, pin dependencies. Done when a clean clone migrates + registers on Postgres.
- D7 Buffer + checkpoint + 5-line summary.

Week 2 Correct and tested
- D8 IsAuthenticated default + per-user querysets; company/co2e_impact read-only in serializer (S1, S2, I4). Done: smoke anon checks + move-record check pass.
- D9 Single category/unit/factor source of truth (shared with frontend), drop 1.0 fallback, add Food, recalc co2e on update (C1, C2). Factor sources: user verifies. Done: unknown category 400.
- D10 Validation + error format + password validators (S3, C3). Done: bad payloads 400 with field messages.
- D11 Tests 1: calc + auth/isolation. Done: >=10 pass.
- D12 Tests 2: CRUD, KPIs, register. Done: >=20 pass.
- D13 CSV upload: type/size checks, visible failure state (S5, C4). Done: sample CSV makes N records, bad file rejected.
- D14 Buffer + checkpoint + summary.

Week 3 Real frontend
- D15 Delete fake pages (Community, Notifications, Goals, SetGoals, ForgotPassword, Settings) + routes/links, F4 fix (decimals are strings), top-level error boundary, remove backend forgot-password (S6). Done: build/lint/tests green, smoke 38/38.
- D16 Logs rewrite driven by /api/categories/ (F5, F10, F12, F13); fix the Dashboard add-log form (F6).
- D17 Auth + error handling (F7, F8, F9 with VITE_API_URL), loading/error/empty states (F1, F3).
- D18 Honest Dashboard (real data only), "Rule-based insight" with audited text, AIInsights page deleted, F18 ordering, F19 fake buttons, orphan files.
- D19 Reports: remove invented names, "-" sign, fake water-saved/waste-diversion numbers; API labels; filters and CSV checked (F10, F11, F13).
- D20 Factor-sourcing day (user + Claude in chat): a source for every factor in `conversions.py`.
- D21a Cleanup (see decisions). D21b Final walkthrough + KNOWN-LIMITATIONS + deploy gate checklist + week-3 summary + USER UI acceptance pass (fills the table in bugs.md).

Week 4 Ship
- D23 GitHub Actions: backend tests + frontend lint/build green.
- D24 Prod containers (gunicorn, built frontend).
- D25 Deploy backend + Postgres (verify free tiers first, do not trust memory). GATE: user's D21b UI acceptance pass must be filled first.
- D26 Deploy frontend, CORS, demo user. Done: live register->log->dashboard.
- D27 README + screenshots/GIF + architecture diagram. Emission-factors section: factors are sourced (D20); include the UK-in-India caveat.
- D28 Repo polish, smoke test, tag v1.0, resume bullets. Factor sources done (D20).

## Cut rules
- End W1: if D1-5 not done, move Postgres to deploy week.
- End W2: if <20 tests or no isolation, cut D13 upload.
- End W3: AI is rule-based by decision; nothing to cut.
- End W4: live URL or nothing. Never cut: secrets, auth, tests, deploy.
- Jarvis rule: skipped day shifts everything; never squeeze. Two missed days in a week triggers that week's cut.

## README outline
Title+demo+GIF; what it does; architecture diagram; stack table; run locally (one compose up); API table; emission factors + sources; AI feature if built; tests+CI badge; security notes; known limits.

## Resume bullets (fill brackets with real numbers only)
- Built full-stack carbon tracker (React, TS, Django REST, PostgreSQL, Docker): JWT auth, per-user isolation, KPI dashboards, CSV/PDF reports. Deployed live.
- Wrote [N] automated tests + GitHub Actions CI. Removed committed secrets from git history, moved config to env vars, replaced open permissions with authenticated access.
- (If LLM built) LLM advice from 30-day emission summaries with rule-based fallback, caching, rate limiting.

# Baseline bug list (Day 2)

Source: `backend/scripts/smoke_api.py` (24/39 checks passed on the untouched code; 39/39 after D13) plus a code read.
Frontend: `npm run build` and `npm run lint` both pass.
Re-run the script after every fix. Goal: 39/39.

## Security
| ID | Sev | Problem | Evidence | Fix |
|---|---|---|---|---|
| S1 | Critical | A user can PATCH `company` to another user's company id. Records move into, or are planted in, the victim's data. | smoke: "cannot move record" FAIL. Serializer uses `fields = '__all__'`. | D8 (FIXED, 31/39) |
| S2 | High | Every endpoint is open to anonymous users (`IsAuthenticatedOrReadOnly`). `ai_advice` with no company aggregates **all users'** records. | smoke: 3 anon checks FAIL. `utils.py`: `EmissionRecord.objects.all()` when company is None. | D8 (FIXED, 31/39) |
| S3 | High | Weak passwords accepted (`"1"`). Django validators are not called in `RegisterSerializer`. | smoke FAIL | D10 (FIXED, 37/39) |
| S4 | High | `DEBUG=True` by default (404 page leaks URLconf). CORS allows any origin. `ALLOWED_HOSTS=*`. `SECRET_KEY` has a fallback. | smoke: DEBUG and CORS FAIL | D5 (FIXED, 26/39) |
| S5 | Med | Upload accepts any file. `file_type` is chosen by the client. | smoke: `.exe` accepted | D13 (FIXED, 39/39) |
| S6 | Med | `forgot-password` sends nothing. Fake feature. | code read | D15 (FIXED: endpoint, URL and smoke check deleted; smoke 38/38) |
| S7 | Low | Two login routes (`/auth/login/`, `/accounts/login/`). Register reveals which emails exist. | code read | D8/D10 |

## Data correctness
| ID | Sev | Problem | Evidence | Fix |
|---|---|---|---|---|
| C1 | High | UI sends `Energy` and `Food`. Backend has no factor for them, so the fallback is **1.0 kg per unit**. The UI preview shows 0.82 and 0.6. Saved numbers differ from what the user saw. Energy is also saved with unit `kg`. | `Logs.tsx` `categoryToBackend` vs `conversions.py` FACTORS. Verify in the UI pass. | D9 (FIXED, 34/39) |
| C2 | High | Editing a record does not recalculate `co2e_impact`. Client can set `co2e_impact` directly. | smoke: 2 FAIL | D9 (FIXED, 34/39) |
| C3 | Med | No validation: negative values, future dates, unknown categories, unit not matching category. | smoke: 4 FAIL | D10 (FIXED, 37/39; category/unit part fixed in D9) |
| C4 | Med | Bad CSV returns 201 and fails silently (exception caught, printed, `return False`). No status field. No per-row validation. | smoke FAIL; `tasks.py` | D13 (FIXED, 39/39) |
| C5 | Low | `ai_advice` divides last month by 30 for every month. | `utils.py` | D12 (FIXED: real days in last month) |

## Infra
| ID | Sev | Problem | Fix |
|---|---|---|---|
| I1 | Med | `ssl_require=True` forces SSL for any `DATABASE_URL`. Breaks local Postgres. | D6 |
| I2 | Med | Docker runs `runserver` with code mounted as a volume. No Postgres, no healthchecks. | D6/D23 |
| I3 | Low | Dependencies unpinned except Django. Builds are not reproducible. | D6 |
| I4 | Low | No default permission class, no pagination, no throttling in DRF settings. | D8 (permission part FIXED); throttling on login, refresh and register FIXED in v1.1 (t3); pagination still open, not planned |

## Frontend
| ID | Sev | Problem | Fix |
|---|---|---|---|
| F1 | Med | Route guard checks a `localStorage` flag (`isAuthenticated`), not token validity. | D17 (FIXED: guard checks the JWT pair; `isAuthenticated` flag removed) |
| F2 | Med | Fake pages: Community, Notifications, Goals, SetGoals (saves to localStorage only). | D15 (FIXED: pages, routes and links deleted, plus Settings and ForgotPassword) |
| F3 | Low | Login failure uses `alert()`. | D17 (FIXED: inline Login messages) |

## Frontend contract audit (Day 14, static + real requests)
**This is a partial substitute for the manual UI pass, NOT a replacement.** Nothing here was run in a browser. VERIFIED = I ran the request against the real API and/or read the exact line. SUSPECTED = reasoning only. Nothing was fixed today. `npm ci` + `npm run build` + `npm run lint` all pass (only the existing >500 kB chunk warning).

Existing items F1 (route guard), F2 (fake pages), F3 (login alert) stay as listed above; this audit adds evidence to them.

| ID | file:line | Frontend assumes | Backend does (checked) | Sev | Fix day (proposed) | Status |
|---|---|---|---|---|---|---|
| F4 | `Logs.tsx:491`, `services/emissions.ts:19-20` | `co2e_impact` / `value` are numbers: `(log.co2e_impact \|\| log.value).toFixed(1)` | `GET /api/emissions/` returns both as JSON **strings** (`"8.6800"`). `"x".toFixed` is not a function, so the Logs page throws when it renders the first saved record. No error boundary exists, so the whole app tree unmounts. Dashboard and Reports wrap with `Number()` and are fine. | High | D15 (FIXED: `emissionsApi` converts to numbers; Logs.tsx:491 simplified; seen working in a real browser with 4 records) | VERIFIED data type + line; crash itself not seen in a browser |
| F5 | `Logs.tsx:93, 298, 171-181` | Bike/Walk (or distance 0) can be saved with value 0 | `POST` with value 0 returns 400 `{"value":["Value must be greater than 0."]}` (D10 rule). UI shows only "Failed to save entry". A zero-emission commute can never be logged. | High | D16 (FIXED: UI blocks empty/0/negative with an inline message; server errors shown inline; browser-verified) | VERIFIED |
| F6 | `AddLogForm.tsx:84`, `Dashboard.tsx:511-513` | "Emission Value (kg CO2e)" is the final CO2e | `value` is the activity amount (km, kWh, kg); server multiplies by the factor. Entering 10 "kg CO2e" for Transport stores co2e 2.1. Unit is never shown. | High | D16 (FIXED: Dashboard form removed, "Log activity" link to /logs) | VERIFIED (request) |
| F7 | `api.ts:27-32, 54-59`, `App.tsx:25-26` | Clearing tokens on 401 is enough | Refresh endpoint matches (`POST /api/auth/refresh/` returns `{"access"}`; bad token returns 401 JSON). But after a failed refresh the interceptor only clears storage: no redirect. With a stale `isAuthenticated` flag the guard still renders the page, requests 401, pages only `console.error`, user sees an empty dashboard. Overlaps F1. | Med | D17 (FIXED: one shared refresh, redirect to /login on failure; browser-verified) | VERIFIED (code + endpoint shape) |
| F8 | `Dashboard.tsx:124-126, 514`, `Reports.tsx:85, 259-275`, `Logs.tsx:83, 180`, `Login.tsx:27` | Errors are shown to the user | Load failures only `console.error` (blank UI, no message). 400 field errors are never shown (backend returns `{field:[msgs]}`). Login shows "Invalid credentials" for any error, even network down. PDF export failure silently downloads a fake `.txt` instead. Dashboard says "check if you are logged in" for every failure. | Med | D17 (FIXED: Dashboard/Reports error + Retry, real Login messages, PDF button deleted; browser-verified) | VERIFIED |
| F9 | `api.ts:4, 38` | API is always `http://127.0.0.1:8000` | Hardcoded in two places, not env-based, so deploy needs a code edit. CORS allows only `http://localhost:5173`: preflight from `http://127.0.0.1:5173` has no allow-origin header, so opening the app on 127.0.0.1 fails every call. | Med | D17 (FIXED: `VITE_API_URL`, `.env.example`; build with an override verified). CORS note: backend still allows only `http://localhost:5173`; set it for the real host at D24 | VERIFIED (preflight) |
| F10 | `Dashboard.tsx:52-58, 457-460, 488`; `Reports.tsx:42-47, 571` | Labels describe the real activity | Backend stores only category/value/unit. UI invents text: "Public Transit (Metro)", "Plant-based Meal", "Bicycle Commute", "Solar Grid Feed-in", "Zero Waste Grocery Run". Every non-energy record is shown green with "-" (a reduction), so a Transport entry reads as CO2 saved. | Med | D19 (FIXED on Reports too: invented names and the "-" sign deleted; rows show date, API label, quantity + unit, co2e) | VERIFIED |
| F11 | `Reports.tsx:131-134, 138-153`; `Dashboard.tsx:42, 243-247, 267-269`; `Logs.tsx:141, 226-233` | Derived numbers are real | "Water saved" = energy value x 0.48; "waste diversion" = share of waste records; "eco score" = made-up formula; fallback tip "save 5.2 kg" shown when no advice was requested; "45% accuracy" tip; fixed daily goal 12 kg / limit 20 kg. None come from data or sources. | Med | D19 (FIXED: water-saved, waste-diversion, "% decrease", "Total Savings" label, "Prepared for" and the no-op report modes deleted; Dashboard fixed in D18) | VERIFIED |
| F12 | `Logs.tsx:98-129` | Form inputs are measured activity | Food = 6.2/4.1/2.8 kg constants by diet; Waste = `4 - actions x 0.9`; "renewable" multiplies kWh by 0.7 (changes the amount, not the factor); Transit = distance x 0.6. The saved `value` is an invented number, so CO2e is only as good as these guesses. Needs a product decision, not just a bug fix. | Med | D16 (FIXED: all invented constants deleted; value is a plain quantity) | VERIFIED |
| F13 | `CategoryDonut.tsx:72-74, 93`; `Reports.tsx:127, 494` | Category names | Backend returns lowercase (`energy`, `transport`). All colour/badge/label maps and filters in Dashboard/Reports lowercase before lookup (`Dashboard.tsx:455`, `Reports.tsx:98-100, 178`), so **nothing breaks**. Cosmetic only: donut legend and tooltip show `energy`. UI cannot log `fuel` or `water` (backend has them; CSV can). `KPI /category/` returns `{category, value}` as Dashboard reads. | Low | D19 (FIXED: Reports filters, split and table use API labels; filter values are the real keys) | VERIFIED (request + read). Suspected capitalisation bug: NOT found |
| F14 | `AIInsights.tsx:29-127, 143, 191-226` | AI page shows real analysis | Hardcoded recommendations and plan; "AI model updated 2 hours ago" is a constant; chat is fake (`initialChat` says "I've analyzed your utility bills"; every message gets the same canned reply, line 223). Only "Regenerate" calls `/kpis/ai_advice/` (real, rule-based). | Med | D18 (FIXED: AIInsights page, route and fake chat deleted; the Dashboard card "Rule-based insight" shows only `/kpis/ai_advice/`. Nothing AI-related remains on Reports) | VERIFIED |
| F15 | `Settings.tsx:40-41, 192, 73` | Settings show the user | Hardcoded placeholder name and email (no real user data); avatar loaded from third-party `api.dicebear.com` (a request to an outside service on every visit). No API calls at all. | Low | D15 (FIXED: Settings page and route deleted) | VERIFIED |
| F16 | `Login.tsx:17-27`, `api.ts:15-60` | A 401 on login means bad password | The response interceptor treats any 401 as "token expired". If a stale `refreshToken` is still in localStorage, a failed login first triggers a refresh attempt. Probably harmless, not run. | Low | D17 (FIXED/NOT AN ISSUE: login/register/refresh 401s skip the refresh path; browser-verified with a stale refresh token) | SUSPECTED |

### Pages and routes with hardcoded/mock data (D15: all deleted except AIInsights, see D18)
| Page | Evidence | Route (`App.tsx`) |
|---|---|---|
| Community | `Community.tsx:58` `friendActivity` array, no API | :62 |
| Notifications | `Notifications.tsx:25` `initialNotifications`, no API | :63 |
| Goals | `Goals.tsx:44, 77, 110` goals/badges/milestones arrays | :61 |
| SetGoals | `SetGoals.tsx:22, 51` options + `localStorage primaryGoal` | :55 |
| ForgotPassword | `ForgotPassword.tsx:16` calls a fake endpoint (sends nothing) | :50 |
| AIInsights (fake parts) | see F14 | :64 |
| Settings (trim) | see F15; 2FA/privacy sections from PLAN | :65 |
| Sidebar/Topbar links | links to the above; check when deleting | n/a |

### Calls to endpoints (all exist today)
`/accounts/login/`, `/accounts/register/`, `/accounts/forgot-password/` (fake), `/auth/refresh/`, `/categories/`, `/emissions/` (list, create), `/kpis/total|category|monthly|ai_advice|download_report/`. No removed or renamed endpoint is called. No frontend call to `/files/` (no upload UI).

Contract tests that guard the parts that do match: `backend/core/tests/test_frontend_contract.py`.

## Docs
- The old root commands file said `cd frontend`. The folder is `sustainability-frontend`. The file has since been deleted.
- The `.docx` files describe features that do not exist. (`project_overview.md` was deleted in D21b.)

## UI pass (browser walkthroughs by Claude; the user's final 10-minute visual check at D21 still gates deploy)
Screenshots: `docs/screenshots/` (untracked until D26). Method: Chrome DevTools, isolated profile, real API and worker.

| Flow | Day | Result |
|---|---|---|
| Signup, weak password "1234" | D16 | PASS. Red list with the 3 server messages (too short, too common, entirely numeric). |
| Signup, valid password | D16 | PASS. Redirected to /dashboard, no console error. |
| Login: wrong password (mixed-case email), then right password, then logout | D17 | PASS. Wrong: inline "Wrong email or password.", no alert(), no tokens saved. Right (email typed as `D17Walk@Example.com`): lands on /dashboard. Logout: /login, tokens cleared. Browser Back: lands on /login, no dashboard data visible. |
| F16: wrong password while a stale refresh token sits in storage | D17 | PASS. Same inline message, stale token untouched (no refresh attempted), no redirect. |
| Log one entry in EACH of the 6 categories via the UI, compare preview with stored co2e | D16 | PASS. Preview vs server (read back through the API): Electricity 12.5 kWh 10.25 / 10.2500; Fuel 7.3 L 16.86 / 16.8630; Waste 4.4 kg 2.29 / 2.2880; Car travel 33.3 km 6.99 / 6.9930; Water 2.75 m3 0.96 / 0.9625; Food 1.2 kg 0.72 / 0.7200. No difference at 2 decimals. Unit shown read-only and never sent. |
| Quantity empty | D16 | PASS. Inline "Enter a quantity." |
| Quantity 0 | D16 | PASS. Inline "Quantity must be greater than 0." (blocked in the UI, no request) |
| Quantity -5 | D16 | PASS. Same message. |
| Quantity 1000001 | D16 | PASS. Server error shown inline: "Value must not exceed 1,000,000." |
| Date in the future (2099-01-01 via script, the picker blocks it with `max`) | D16 | PASS. Server error shown inline: "Date cannot be in the future." |
| Recent logs list (Logs page) | D16 | PASS. Newest first; label, date, quantity + unit, co2e; real data only. |
| Dashboard after logging | D16 | PARTIAL. Donut legend and recent-activity table show API labels ("Electricity", "Car travel (average)"), amounts with units, no green "-", "Log activity" link goes to /logs, no "Add New Log". KPI tiles, eco score and trend NOT checked (D18). |
| Reports page, empty account | D19 | PASS. "No entries yet" with a Log activity link; no numbers. |
| Reports page, 7-entry account: totals | D19 | PASS. API sum 29.595; screen "29.60 kg CO2e" (half-up; plain `toFixed` showed 29.59 and the visible rows added up to 29.60, fixed with a half-up helper), 7 entries, period 01 Oct - 19 Nov 2026, split Car travel 10.50 / Electricity 8.20 / Fuel 6.93 / Food 2.40 / Waste 1.04 / Water 0.53, newest first with same-day fuel above electricity. |
| Reports category filters (each of the 6 alone) | D19 | PASS. Every filter showed only that category; totals 8.20, 6.93, 1.04, 10.50 (2 rows), 0.53, 2.40 equal the stored sums; re-selecting all returned 29.60. |
| Reports CSV export (all, and Car travel only) | D19 | PASS. Header `date,category,value,unit,co2e_kg`; 7 rows, sum 29.595, units present; filtered file 2 rows, sum 10.5 = screen 10.50. Same columns the CSV importer accepts: a 3-row export was uploaded through the real worker and imported (processed, 3 rows). |
| Dashboard, account with 1 logged day last month | D19 | PASS. No "% vs yesterday", no month percentage. Month card: "Last month has too few logged days (1) to compare fairly." Insight (equals the API): "Last month has too few logged days (1) to compare fairly. Keep logging." |
| Dashboard, account with 7 distinct logged days last month | D19 | PASS. Month card "38.5% lower daily average than last month"; insight "...38.5% lower than last month (1.14 vs 1.85 kg CO2e per day)." Check: last month 7 x 8.2 = 57.4 kg over 31 days = 1.85/day; this month 20.5 kg over 18 UTC days = 1.14/day; (1.14-1.85)/1.85 = -38.5%. Totals 16.4 / 20.5 / 77.9 kg. |
| Dashboard, empty account (after the change) | D19 | PASS. Empty state, insight "Log some activity to see insights.", no numbers, console clean. | |
| Access token corrupted, reload | D17 | PASS. Refreshed quietly and the dashboard loaded. Backend log: ONE `POST /auth/refresh/` for 5 concurrent 401s (shared refresh). |
| Access AND refresh token corrupted, reload | D17 | PASS. One failed refresh (401), tokens cleared, landed on /login once, no loop. |
| Stale `isAuthenticated` flag, no tokens | D17 | PASS. /dashboard redirects to /login. |
| Backend stopped: Dashboard and Reports load | D17 | PASS. "Could not load your data / Cannot reach the server..." with Retry; tokens kept. After the backend was started again, Retry on Reports loaded the data (Dashboard shares the same component; its Retry button was not clicked). |
| Backend stopped: Login | D17 | PASS. "Cannot reach the server. Check that it is running and try again." After restart, login worked. |
| Unknown URL | D17 | PASS. "404 Page not found" with a link to the Dashboard. |
| Logs default date vs local date | D17 | PASS. Browser time zone Asia/Calcutta: local 2026-11-19, UTC 2026-11-18. Default and max were 2026-11-19; saving 3 kWh was accepted by the server. |
| Error boundary (temporary `throw` in Dashboard, then reverted) | D17 | PASS. "Something went wrong" + Reload button shown; React logged the error; after revert (`git diff` empty) the dashboard loads again. |
| Console errors during D16 flows | D16 | Only the browser's own "400 Bad Request" lines for the two deliberately rejected submits, plus the pre-existing recharts "width(-1)" warning on Dashboard. No JavaScript errors. |

### Findings from the D16 walkthrough
- **F17 (Low-Med, time zone):** the date field defaults to the UTC date (`toISOString`), and the server also uses UTC. At 00:30 local time in India the form shows "yesterday" and the Dashboard says "Yesterday" for entries logged today. Using the local date would be wrong in the other direction (the server would reject it as a future date). Needs a decision: allow +1 day on the server, or send the user's time zone. Not fixed. VERIFIED (saw it in the browser at 2026-11-19 local, entries dated 2026-11-18).
- **F18 (Low, FIXED in D18: API now returns date desc then id desc; Dashboard sorts the same way):** Dashboard "Recent Activity" sorts by date only, so entries on the same day appear in arbitrary order. The Logs page sorts by date then id. VERIFIED.

## D15 notes
- Deleted pages leave no route: any unknown URL (e.g. `/settings`) now renders a completely blank page (no catch-all route). Add a "not found" route in D17.
- Still fake after D15: Topbar search box (does nothing), Landing page marketing copy, Dashboard/Reports/Logs/AIInsights content (F10, F11, F12, F14), Dashboard `Add New Log` form (F6).
- Orphans that already existed (not caused by D15, not deleted): `components/cards/KpiCard.tsx`, `hooks/useDarkMode.ts`, `styles/globals.css`, `App.css`.
- Browser check (D15): Chrome DevTools in an isolated profile, real API, seeded user. Routes /login /signup /landing /dashboard /logs /reports /ai-insights loaded with no console errors; /dashboard and /reports show a recharts "width(-1)" warning that existed before. Not a full UI pass (that is D21, yours).

### Findings from the D17 walkthrough
- **F19 (Low, FIXED in D18):** the Login page still has a "Helping 12,000+ people track their footprint" claim, a "Continue with Google" button and a "Support" button that do nothing. The Signup page has the same Google button and "Terms/Privacy" buttons. Fake. VERIFIED (snapshot).
- **F20 (Low, FIXED in D18, part of F11):** the Dashboard shows "Daily Goal Met", "Eco score 100/100" and "5.2 kg" red-meat tip for an account with no data (part of F11, D18).
- The backend `GET /api/kpis/download_report/` (PDF) is no longer called by the frontend. It stays (it has tests); decide at D26 whether to keep it.
- Backend CORS allows only `http://localhost:5173` (F9 note): set the real frontend origin at D24.

### D18 walkthrough rows (Chrome DevTools, real API; screenshots `docs/screenshots/d18-*.png`)
| Flow | Day | Result |
|---|---|---|
| Login page after cleanup | D18 | PASS. No Google, Support, Terms, Privacy or "12,000+" text. Signup page same (checked by text search). |
| (a) Brand-new empty account: Dashboard | D18 | PASS. "No activity yet / Log your first entry..." with a Log activity link. Insight card "Rule-based insight: Log some activity to see insights." No digits in the insight, no score, no goal, no streak. |
| (b) Account with 7 entries (all 6 categories; 2 on the same day; 1 last month): totals | D18 | PASS. Stored co2e (read through the API): 6.93 + 8.20 (today) = 15.13; this month 6.93+8.20+1.04+8.40+0.525+2.40 = 27.495; all time + last month 2.10 = 29.595. Dashboard showed 15.1 / 27.5 / 29.6 kg, "7 entries", 7-day trend total 27.5. "1355% higher than yesterday" = (15.13-1.04)/1.04; "1209% higher than last month" = (27.495-2.1)/2.1. |
| (b) order | D18 | PASS. Today: fuel (id 110) above electricity (id 109), then Yesterday, 17 Nov, 16 Nov. Matches the API order and the Logs page. |
| (b) insight vs API | D18 | PASS. Card text equals `/kpis/ai_advice/` exactly: "Your average daily emissions so far this month are 2154.9% higher than last month (1.53 vs 0.07 kg CO2e per day)." (27.495 / 18 days vs 2.10 / 31 days). |
| Dashboard donut/table labels | D18 | PASS. Car travel (average) 35%, Electricity 28%, Fuel 23%, Food 8%, Waste 4%, Water 2% from the API. |
| Dashboard error state: backend stopped, reload, restart, click Retry | D18 | PASS. Error + Retry shown; after restart Retry loaded the data. |
| Old /ai-insights URL | D18 | PASS. 404 page. Sidebar has only Dashboard, Logs, Reports (all load). |
| Console | D18 | Only the existing recharts "width(-1)" warning on the Dashboard. No errors on Logs, Reports. |
| Reports: filters, CSV export | D19, D21b | PASS (D19 rows above; repeated in the D21b table below) |

Not fixed, noted: Signup still shows "(c) 2024 EcoTrack Sustainability. All rights reserved." (stale year). The insight for a mid-month date uses the server's UTC day count (day 18 while local day was 19).

### Findings from D19
- **F21 (Med, claims) FIXED D21a:** the Landing page still makes claims that are not true: "Seamlessly integrates with your banking and utility apps", "AI-Powered Tips ... powered by machine learning", "Generate beautiful PDF reports to share ... on your social community" (the PDF endpoint was deleted today), plus a "(c) 2024 EcoTracking" footer. The plan says never to claim ML. Not touched (outside D19 scope). VERIFIED (Landing.tsx lines 10-35, 309). Proposed: D21.
- The Dockerfile comment still mentions PDF libraries (harmless). `backend/backend/settings.py` has an upload-limit comment mentioning PDF (cosmetic).
- Removing reportlab also removed its pip dependencies from the image (checked: reportlab not importable).

## D20 factor sourcing (2026-11-21)
- C1/factors: all 5 factors are now sourced (no `TODO(user)` left). Energy 0.727 (CEA India, CO2 Baseline Database, FY 2023-24); fuel 2.075, transport 0.16591, water 0.19130, waste 0.49729 (UK DESNZ/DEFRA 2026). Food dropped.
- Verified in browser (fresh account, 1 unit each): stored co2e = factor exactly (0.72700, 2.07500, 0.49729, 0.16591, 0.19130); Dashboard "category emissions" 3.66 and Reports total 3.66 = sum 3.6565.
- Known: Reports entry rows show 2 dp each (0.73+2.08+0.50+0.19+0.17 = 3.67) while the total is 3.66 (exact 3.6565). Display rounding only.
- Known: old dev rows with unknown categories remain (food 6, banana 2, electricity 10). They are still listed and summed, show the raw key as label, and cannot be edited (PATCH returns 400 "Unknown category"). No rows deleted; waiting for user OK.
- Not verified: the CEA page lists "Version 20.0"; that it equals FY 2023-24 comes from the user's sourcing, not from my check.

## D21a cleanup (2026-11-21)
- F21 fixed: Landing rewritten with true claims only (no stats, integrations, AI, PDF, community, user counts, year, fake buttons). Sign up / Log in links verified.
- Old dev rows deleted (categories not in `CATEGORIES`): food 6, banana 2, electricity 10 = 18 rows; 159 -> 141. Backup CSV outside the repo: `~/Projects/ecotracker-dev-rows-backup.csv`. Old account d18full: 29.595 - 2.4 (its food row) = 27.195 (Reports 27.20).
- `/kpis/monthly/` deleted (no caller). Returns 404 JSON. Tests 88 -> 85, smoke 38 -> 37.
- `source_url`s checked in the browser: UK page 200 "Greenhouse gas reporting: conversion factors 2026 - GOV.UK"; CEA link 200 `application/pdf` (the v20 User Guide, not the data file).
- 360 px pass (DevTools device emulation): the 288 px sidebar left the Logs form 61 px wide (unusable) -> fixed (top bar below md); Dashboard Recent Activity table was clipped -> now scrolls. Landing, Login, Signup, Logs, Dashboard, Reports: no sideways page scroll, all readable.
- Findings, NOT fixed:
  - [x] F22 FIXED D21b (397a3a9). Dashboard category-donut caption showed "Total category emissions: 27.19 kg" for an exact 27.195 (float `toFixed(2)`); Reports showed 27.20. Now one `formatKg` in `services/format.ts` is used by Dashboard, Reports, Logs and both charts. `grep -rn "toFixed(" sustainability-frontend/src` returns only the helper line. Browser: donut caption 25.52 = Reports 25.52 for exact 25.51542.
  - [x] F23 FIXED D21b (8e609ff). `/` shows Landing to anonymous visitors, Dashboard to logged-in users. `/landing` now REDIRECTS to `/` (and so to the Dashboard when logged in). Browser: both cases PASS.
  - [x] F24 FIXED D21b (c8e3305). Reports at 360 px: title (y 218), then filters (y 410), then results (y 686). At 1280 px filters stay on the left, level with the title.
  - [x] F25 FIXED D21b (0b40e41) for Signup: show-password button is 40 x 40 px. Login has NO show-password button (checked), so nothing to change there.
  - [x] F26 FIXED D21b (442347b). "Emissions by month" is now a bar chart (about 12 lines changed in Reports.tsx). Browser: one bar for 2026-11.
  - [x] F27 CHECKED D21b (no code change, no factor changed). 0.727 found in the CEA PDF: Appendix C - Grid Emission Factors, Table B (incl. cross-border transfers), PDF page 31 (printed "Page 28"), row "Weighted Average Emission Rate Incl RES (2)", column 2023-24*. The PDF at the linked URL is the User Guide v20.0 (Dec 2024) and DOES contain the value (my D21a note that it sits only in separate database files was wrong). Table A (excl. imports) gives 0.729. Details in `docs/KNOWN-LIMITATIONS.md`.

## D21b final walkthrough (2026-11-21)
**Method (differs from earlier days):** the Chrome DevTools MCP could not start (another Chrome from an earlier session held its profile and I did not kill it). I drove a separate headless Google Chrome with `puppeteer-core` (installed only in a scratch folder, not in the repo), clean profile, real Vite dev server (localhost:5173), real API and Postgres. Desktop 1280x800; phone = 360x740 device emulation (mobile, touch, DPR 2). Fresh throwaway accounts (`d21b-*@example.com`). 56 checks, all PASS; one earlier run of the 360 px script stopped on a bug in my script (a CSS-uppercased label), fixed and re-run clean. Screenshots (untracked): `docs/screenshots/d21b-*.png` (21 files). NOT a human eye on every pixel: I looked at the Reports screenshots myself; the rest are checked by DOM measurements (text, positions, scrollWidth).

| Flow | Width | Result |
|---|---|---|
| Landing at `/`, anonymous | 1280, 360 | PASS. Landing shows, links go to /signup and /login only, no "AI/ML/PDF/community/bank" words. 360: scrollWidth 360 = innerWidth. |
| `/landing`, anonymous | 1280 | PASS. Redirects to `/`. |
| Logged-in `/` and `/landing` | 1280 | PASS. Both land on /dashboard. (Not run at 360: same code, no layout.) |
| Signup, weak password `1234` | 1280, 360 | PASS. Server messages shown: too short (min 8), too common, entirely numeric. 360: no sideways scroll. |
| Signup, existing email (valid password) | 360 | PASS. "A user with this email already exists." No sideways scroll. (Not run at 1280.) |
| Signup, valid | 1280, 360 | PASS. Lands on /dashboard, empty account. |
| Signup show-password button | 360 | PASS. 40 x 40 px, toggles input type to text. |
| Login, wrong password | 1280, 360 | PASS. Inline "Wrong email or password.", no tokens saved, stays on /login. |
| Login, right password | 1280, 360 | PASS. Lands on /dashboard. |
| Login show-password button | 360 | N/A, not a failure: the page has none. |
| Logout | 1280 (sidebar), 360 (top-bar menu) | PASS. Lands on /login, both tokens removed; at 1280 also /dashboard bounces to /login. (Browser Back was tested in D17.) |
| Log 1 entry in each of 5 categories via the form | 1280 | PASS. Electricity 10 kWh -> 7.27, Petrol 5 L -> 10.38, Waste 8 kg -> 3.98, Car 20 km -> 3.32, Water 3 m3 -> 0.57 (messages). API stored 7.27000, 10.37500, 3.97832, 3.31820, 0.57390 = quantity x factor to 5 dp. Source links all https (CEA PDF for Electricity, GOV.UK page for the rest). |
| Preview vs saved | 360 | PASS for Water: preview "about 0.38 kg CO2e (estimate)", saved "0.38 kg". (At 1280 my script did not capture the preview text; D16 compared it for all categories.) |
| Logs validation: empty, 0, 1,000,001 | 1280 | PASS. Inline "Enter a quantity", "greater than 0", "must not exceed". |
| Logs page layout | 360 | PASS. No sideways scroll; category cards 270 px wide. |
| Dashboard, empty account | 1280, 360 | PASS. "No activity yet", insight "Log some activity to see insights." No sideways scroll. |
| Dashboard, account with data | 1280, 360 | PASS. API sum 25.51542: tiles show 25.5 kg, donut caption 25.52 kg (half-up), labels from the API, "Rule-based insight", no "Add New Log". 360: no page scroll, recent-activity table scrolls inside its own wrapper (375 px content in 310 px box). |
| Reports, empty account | 1280, 360 | PASS. "No entries yet". |
| Reports totals | 1280, 360 | PASS. 25.52 kg = API sum 25.51542 half-up, 5 entries, footnote "Totals are calculated from unrounded values." visible. |
| Reports category filters (each alone, then all) | 1280 | PASS. 7.27, 10.38, 3.98, 3.32, 0.57 = each stored value; all re-selected = 25.52. (Not run at 360.) |
| Reports CSV export | 1280 | PASS. Real downloaded file `sustainability-report-2026-11-21.csv`: header `date,category,value,unit,co2e_kg`, 5 rows, sum 25.51542 = screen 25.52. |
| Reports layout order and bar chart | 360, 1280 | PASS. 360: title (y 218), filters (410), results (686). 1280: filters left (x 337), title right (x 625), same top. One bar for 2026-11. No sideways scroll at 360. |
| 404 page | 1280, 360 | PASS. "Page not found" with a link to /dashboard. No sideways scroll. |
| Backend down: Dashboard error + Retry | 1280 | PASS. `docker stop django_backend`: "Could not load your data" + Retry shown. Backend started again, Retry loaded the data. (Not run at 360. Reports error state was tested in D17.) |
| Console (all runs) | both | Only expected lines: 400 on the deliberate weak-password / existing-email / 1,000,001 submits, 401 on the wrong-password login, and `ERR_CONNECTION_REFUSED` while the backend was stopped, plus the app's own `console.error` for those failed calls. No uncaught JavaScript errors (`pageerror`). The recharts "width(-1)" warning was NOT seen this time (headless). |

### Findings from D21b (not fixed)
- **F28 (Low, cosmetic):** Reports "Category split" legend wraps tightly at 360 px ("Household waste (landfill)" on three lines, kg on its own line). Readable, not pretty.
- **F29 (Low, docs):** the old root commands file was out of date: it said `cd frontend` (the folder is `sustainability-frontend`, same as the Docs item above) and used the old `docker-compose` command. It has since been deleted.
- **F30 (Info, FIXED in D24b via F36):** "Total emissions" on Dashboard tiles is 1-decimal and the donut caption is 2-decimal (25.5 vs 25.52 in the same screen). Intended, but can look like a mismatch.
- Not tested in D21b: Safari/Firefox, a real phone, a production build, widths other than 360 and 1280, a real month rollover, Dashboard Retry at 360, signup existing-email at 1280.

## D23 CI findings (2026-11-21)
- **F31 (fixed):** `backend/requirements.txt` did not install `packaging`. kombu 5.7.0 imports it in its redis transport but does not declare it, so a clean install failed every upload test (`ModuleNotFoundError: No module named 'packaging'`). The Docker image only had it through pip/wheel tooling. Pinned `packaging==26.3` (exists on PyPI, uploaded 2026-08-04). Found by the first CI run; D24 production containers would have hit it if the base image changed.

## Owner visual check findings (2026-11-22), fixed on D24b
All items fixed and verified on 2026-11-22 (D24b); evidence per item is in the commit messages and `docs/screenshots/final/` (untracked).
- F32 FIXED Signup: empty dark-green box above the form.
- F33 FIXED Logo differs between sidebar, phone header, Landing, Signup and Login (no shared component).
- F34 FIXED Dashboard: donut clipped at the right edge, card-in-card double borders, chart cards of unequal height.
- F35 FIXED Brand text: "EcoTrack", "Sustainability Tracker" and "SaaS Dashboard" instead of "EcoTracker"; page title is "sustainability-frontend".
- F36 FIXED kg values use 1 and 2 decimals (Dashboard tiles/Recent Activity/trend total 1 dp). Closes F30 when fixed.
- F37 FIXED 7-day chart drops day labels (SUN missing) and has no y-axis.
- F38 FIXED Logs category cards cramped and uneven at desktop width.
- F39 FIXED Reports legend values wrap ("662.30 / kg"); phone table does not scroll inside its card.
- F40 FIXED Oversized quantity: no client check against 1,000,000; the digit-limit server error has a generic message.
- F41 FIXED Dashboard empty state shows two "Log activity" buttons.
- F42 FIXED Reports and Logs use the same nav icon.
- F43 FIXED Donut shows "0%" for a tiny non-zero share.
- F44 FIXED Landing: headline breaks after "Reduce"; the 3+2 card grid leaves a hole.
- Not a bug: the CSV category column stays as internal keys on purpose (exports can be re-imported). Noted in KNOWN-LIMITATIONS.
- F45 FIXED (found while checking number consistency) Dashboard trend total summed rounded daily values and read 29.90 beside tiles saying 29.89; it now sums unrounded values.
- Open, not fixed (polish): the recharts console warning "width(-1) and height(-1) of chart" on Dashboard and Reports (harmless, first render); on a 390 px phone the "CO2 Consumption Trends" title wraps to 3 lines and the total "29.89 kg" wraps; "SUN" sits tight against the chart edge on a phone; Logs category cards are 3 + 2 at desktop (last row not centered).
- Checks that were skipped before and are now done (D24b): Login wrong password -> "Wrong email or password." and no token stored; right password -> /dashboard; duplicate-email Signup -> "A user with this email already exists." and no token; Back after logout -> lands on /login, no app data.

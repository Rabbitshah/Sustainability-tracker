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
| I4 | Low | No default permission class, no pagination, no throttling in DRF settings. | D8 (permission part FIXED; pagination and throttling still open, not planned) |

## Frontend
| ID | Sev | Problem | Fix |
|---|---|---|---|
| F1 | Med | Route guard checks a `localStorage` flag (`isAuthenticated`), not token validity. | D16 |
| F2 | Med | Fake pages: Community, Notifications, Goals, SetGoals (saves to localStorage only). | D15 (FIXED: pages, routes and links deleted, plus Settings and ForgotPassword) |
| F3 | Low | Login failure uses `alert()`. | D17 |

## Frontend contract audit (Day 14, static + real requests)
**This is a partial substitute for the manual UI pass, NOT a replacement.** Nothing here was run in a browser. VERIFIED = I ran the request against the real API and/or read the exact line. SUSPECTED = reasoning only. Nothing was fixed today. `npm ci` + `npm run build` + `npm run lint` all pass (only the existing >500 kB chunk warning).

Existing items F1 (route guard), F2 (fake pages), F3 (login alert) stay as listed above; this audit adds evidence to them.

| ID | file:line | Frontend assumes | Backend does (checked) | Sev | Fix day (proposed) | Status |
|---|---|---|---|---|---|---|
| F4 | `Logs.tsx:491`, `services/emissions.ts:19-20` | `co2e_impact` / `value` are numbers: `(log.co2e_impact \|\| log.value).toFixed(1)` | `GET /api/emissions/` returns both as JSON **strings** (`"8.6800"`). `"x".toFixed` is not a function, so the Logs page throws when it renders the first saved record. No error boundary exists, so the whole app tree unmounts. Dashboard and Reports wrap with `Number()` and are fine. | High | D15 (FIXED: `emissionsApi` converts to numbers; Logs.tsx:491 simplified; seen working in a real browser with 4 records) | VERIFIED data type + line; crash itself not seen in a browser |
| F5 | `Logs.tsx:93, 298, 171-181` | Bike/Walk (or distance 0) can be saved with value 0 | `POST` with value 0 returns 400 `{"value":["Value must be greater than 0."]}` (D10 rule). UI shows only "Failed to save entry". A zero-emission commute can never be logged. | High | D16 (FIXED: UI blocks empty/0/negative with an inline message; server errors shown inline; browser-verified) | VERIFIED |
| F6 | `AddLogForm.tsx:84`, `Dashboard.tsx:511-513` | "Emission Value (kg CO2e)" is the final CO2e | `value` is the activity amount (km, kWh, kg); server multiplies by the factor. Entering 10 "kg CO2e" for Transport stores co2e 2.1. Unit is never shown. | High | D16 (FIXED: Dashboard form removed, "Log activity" link to /logs) | VERIFIED (request) |
| F7 | `api.ts:27-32, 54-59`, `App.tsx:25-26` | Clearing tokens on 401 is enough | Refresh endpoint matches (`POST /api/auth/refresh/` returns `{"access"}`; bad token returns 401 JSON). But after a failed refresh the interceptor only clears storage: no redirect. With a stale `isAuthenticated` flag the guard still renders the page, requests 401, pages only `console.error`, user sees an empty dashboard. Overlaps F1. | Med | D16 | VERIFIED (code + endpoint shape) |
| F8 | `Dashboard.tsx:124-126, 514`, `Reports.tsx:85, 259-275`, `Logs.tsx:83, 180`, `Login.tsx:27` | Errors are shown to the user | Load failures only `console.error` (blank UI, no message). 400 field errors are never shown (backend returns `{field:[msgs]}`). Login shows "Invalid credentials" for any error, even network down. PDF export failure silently downloads a fake `.txt` instead. Dashboard says "check if you are logged in" for every failure. | Med | D17 | VERIFIED |
| F9 | `api.ts:4, 38` | API is always `http://127.0.0.1:8000` | Hardcoded in two places, not env-based, so deploy needs a code edit. CORS allows only `http://localhost:5173`: preflight from `http://127.0.0.1:5173` has no allow-origin header, so opening the app on 127.0.0.1 fails every call. | Med | D25 (env var); note for D16 | VERIFIED (preflight) |
| F10 | `Dashboard.tsx:52-58, 457-460, 488`; `Reports.tsx:42-47, 571` | Labels describe the real activity | Backend stores only category/value/unit. UI invents text: "Public Transit (Metro)", "Plant-based Meal", "Bicycle Commute", "Solar Grid Feed-in", "Zero Waste Grocery Run". Every non-energy record is shown green with "-" (a reduction), so a Transport entry reads as CO2 saved. | Med | D16 PARTIAL: fixed on Logs and Dashboard (invented names and green "-" removed). STILL OPEN on Reports (`activityText`, "-" sign) until D18 | VERIFIED |
| F11 | `Reports.tsx:131-134, 138-153`; `Dashboard.tsx:42, 243-247, 267-269`; `Logs.tsx:141, 226-233` | Derived numbers are real | "Water saved" = energy value x 0.48; "waste diversion" = share of waste records; "eco score" = made-up formula; fallback tip "save 5.2 kg" shown when no advice was requested; "45% accuracy" tip; fixed daily goal 12 kg / limit 20 kg. None come from data or sources. | Med | D15 (remove or label) / D18 | VERIFIED |
| F12 | `Logs.tsx:98-129` | Form inputs are measured activity | Food = 6.2/4.1/2.8 kg constants by diet; Waste = `4 - actions x 0.9`; "renewable" multiplies kWh by 0.7 (changes the amount, not the factor); Transit = distance x 0.6. The saved `value` is an invented number, so CO2e is only as good as these guesses. Needs a product decision, not just a bug fix. | Med | D16 (FIXED: all invented constants deleted; value is a plain quantity) | VERIFIED |
| F13 | `CategoryDonut.tsx:72-74, 93`; `Reports.tsx:127, 494` | Category names | Backend returns lowercase (`energy`, `transport`). All colour/badge/label maps and filters in Dashboard/Reports lowercase before lookup (`Dashboard.tsx:455`, `Reports.tsx:98-100, 178`), so **nothing breaks**. Cosmetic only: donut legend and tooltip show `energy`. UI cannot log `fuel` or `water` (backend has them; CSV can). `KPI /category/` returns `{category, value}` as Dashboard reads. | Low | D16 PARTIAL: labels come from the API on Logs and Dashboard (donut, table). STILL OPEN on Reports (donut/table show lowercase keys) until D18 | VERIFIED (request + read). Suspected capitalisation bug: NOT found |
| F14 | `AIInsights.tsx:29-127, 143, 191-226` | AI page shows real analysis | Hardcoded recommendations and plan; "AI model updated 2 hours ago" is a constant; chat is fake (`initialChat` says "I've analyzed your utility bills"; every message gets the same canned reply, line 223). Only "Regenerate" calls `/kpis/ai_advice/` (real, rule-based). | Med | D18 (OPEN: nothing removed in D15; AIInsights untouched) | VERIFIED |
| F15 | `Settings.tsx:40-41, 192, 73` | Settings show the user | Hardcoded "Alex Green / alex.green@eco-workspace.com"; avatar loaded from third-party `api.dicebear.com` (a request to an outside service on every visit). No API calls at all. | Low | D15 (FIXED: Settings page and route deleted) | VERIFIED |
| F16 | `Login.tsx:17-27`, `api.ts:15-60` | A 401 on login means bad password | The response interceptor treats any 401 as "token expired". If a stale `refreshToken` is still in localStorage, a failed login first triggers a refresh attempt. Probably harmless, not run. | Low | D16 | SUSPECTED |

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
- `Commands` says `cd frontend`. The folder is `sustainability-frontend`.
- The `.docx` files and `project_overview.md` describe features that do not exist.

## UI pass (browser walkthroughs by Claude; the user's final 10-minute visual check at D21 still gates deploy)
Screenshots: `docs/screenshots/` (untracked until D26). Method: Chrome DevTools, isolated profile, real API and worker.

| Flow | Day | Result |
|---|---|---|
| Signup, weak password "1234" | D16 | PASS. Red list with the 3 server messages (too short, too common, entirely numeric). |
| Signup, valid password | D16 | PASS. Redirected to /dashboard, no console error. |
| Login / logout | | NOT RUN yet (D17) |
| Log one entry in EACH of the 6 categories via the UI, compare preview with stored co2e | D16 | PASS. Preview vs server (read back through the API): Electricity 12.5 kWh 10.25 / 10.2500; Fuel 7.3 L 16.86 / 16.8630; Waste 4.4 kg 2.29 / 2.2880; Car travel 33.3 km 6.99 / 6.9930; Water 2.75 m3 0.96 / 0.9625; Food 1.2 kg 0.72 / 0.7200. No difference at 2 decimals. Unit shown read-only and never sent. |
| Quantity empty | D16 | PASS. Inline "Enter a quantity." |
| Quantity 0 | D16 | PASS. Inline "Quantity must be greater than 0." (blocked in the UI, no request) |
| Quantity -5 | D16 | PASS. Same message. |
| Quantity 1000001 | D16 | PASS. Server error shown inline: "Value must not exceed 1,000,000." |
| Date in the future (2099-01-01 via script, the picker blocks it with `max`) | D16 | PASS. Server error shown inline: "Date cannot be in the future." |
| Recent logs list (Logs page) | D16 | PASS. Newest first; label, date, quantity + unit, co2e; real data only. |
| Dashboard after logging | D16 | PARTIAL. Donut legend and recent-activity table show API labels ("Electricity", "Car travel (average)"), amounts with units, no green "-", "Log activity" link goes to /logs, no "Add New Log". KPI tiles, eco score and trend NOT checked (D18). |
| Reports: filters, CSV export, PDF download | | NOT RUN yet (D18) |
| Expired token behaviour | | NOT RUN yet (D17) |
| Console errors during D16 flows | D16 | Only the browser's own "400 Bad Request" lines for the two deliberately rejected submits, plus the pre-existing recharts "width(-1)" warning on Dashboard. No JavaScript errors. |

### Findings from the D16 walkthrough
- **F17 (Low-Med, time zone):** the date field defaults to the UTC date (`toISOString`), and the server also uses UTC. At 00:30 local time in India the form shows "yesterday" and the Dashboard says "Yesterday" for entries logged today. Using the local date would be wrong in the other direction (the server would reject it as a future date). Needs a decision: allow +1 day on the server, or send the user's time zone. Not fixed. VERIFIED (saw it in the browser at 2026-11-19 local, entries dated 2026-11-18).
- **F18 (Low):** Dashboard "Recent Activity" sorts by date only, so entries on the same day appear in arbitrary order. The Logs page sorts by date then id. VERIFIED.

## D15 notes
- Deleted pages leave no route: any unknown URL (e.g. `/settings`) now renders a completely blank page (no catch-all route). Add a "not found" route in D17.
- Still fake after D15: Topbar search box (does nothing), Landing page marketing copy, Dashboard/Reports/Logs/AIInsights content (F10, F11, F12, F14), Dashboard `Add New Log` form (F6).
- Orphans that already existed (not caused by D15, not deleted): `components/cards/KpiCard.tsx`, `hooks/useDarkMode.ts`, `styles/globals.css`, `App.css`.
- Browser check (D15): Chrome DevTools in an isolated profile, real API, seeded user. Routes /login /signup /landing /dashboard /logs /reports /ai-insights loaded with no console errors; /dashboard and /reports show a recharts "width(-1)" warning that existed before. Not a full UI pass (that is D21, yours).

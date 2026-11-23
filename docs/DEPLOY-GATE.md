# Deploy gate (D25 must not start until the owner items are ticked)

Written 2026-11-21 (D21b). Claude ticks nothing in the "Owner" rows. Tick a box only after you have done the check yourself.

| Done | Item | Owner | How to check |
|---|---|---|---|
| [x] | Factors verified against BOTH official files: CEA CO2 Baseline Database (electricity 0.727, FY 2023-24, Table B, PDF page 31) and the UK DESNZ/DEFRA 2026 conversion factors spreadsheet (fuel 2.075, transport 0.16591, water 0.19130, waste 0.49729). Waste is the "OWNER TO CONFIRM" item in `docs/KNOWN-LIMITATIONS.md`. | Maanav | Open both files, compare each number with `backend/core/conversions.py`. Ticked 2026-11-21 at the owner's explicit request in chat, after the owner read `docs/FACTOR-CHECK.md` (evidence commit `b133cf2`); the owner accepted the waste rounding (0.49729 from 497.28993 per tonne). |
| [x] | 10-minute visual check at desktop width AND phone width (see list below) | Maanav | Run the app, use the list below. Ticked 2026-11-22 at the owner's request in chat, after Claude reviewed `docs/screenshots/final/` (11 of 16 shots viewed: landing-desktop, signup both, login-phone, dashboard-data both, dashboard-empty-phone, logs both, reports both, 404-phone) plus a live Chrome pass on 2026-11-21 (1 kWh = 0.73 preview, `0.72700` stored; both source links 200; CSV total = screen total). The five blockers from that pass are fixed in the shots. Still open (polish, not blockers): "SUN" label slightly clipped at the chart's right edge; Reports desktop legend labels wrap in a narrow column; Reports period box wraps onto two lines; 0.0001 m3 shows as 0.00 kg. NOTE 2026-11-22: the owner completed the remaining checks himself (Back button after logout shows no app data; duplicate-email signup shows the error; last 5 screenshots viewed). Polish accepted: SUN label, Reports legend/period wrap, tiny values show 0.00 kg (D28). |
| [ ] | Real CORS origin set (`CORS_ALLOWED_ORIGINS` = the deployed frontend URL, https, no wildcard; `CORS_ALLOW_ALL_ORIGINS` stays false; `DJANGO_ALLOWED_HOSTS` set to the real API host) | Maanav + Claude at D25/D26 | Browser call from the live frontend works; a call from another origin is blocked (smoke check "CORS blocks unknown origin"). |
| [ ] | `DJANGO_SECRET_KEY` set on the host, at least 32 characters, not the dev key | Maanav | The backend refuses to boot without it. Never paste the value in chat or in a file in the repo. |
| [ ] | `DJANGO_DEBUG` is false (or unset; default false) on the host | Maanav | A bad URL returns the JSON 404, not Django's yellow debug page. |
| [ ] | `DATABASE_SSL_REQUIRE` decided (true if the host's Postgres needs SSL; default is false) | Maanav | Write the decision and the reason here: ____ |
| [ ] | `VITE_API_URL` set for the deploy build (the frontend is built with the live API URL) | Maanav + Claude at D26 | Built files contain the live API URL, not `127.0.0.1`. |
| [ ] | Dev database backup note: the dev DB is throwaway and is not migrated to production. Backup CSV of deleted dev rows: `~/Projects/ecotracker-dev-rows-backup.csv`. Decide if you keep or delete it. Also delete `backend/tokens.txt` and `backend/media/uploads/tokens.txt` yourself. | Maanav | `ls` shows them gone. |
| [ ] | Repo set to PRIVATE (owner decided 2026-11-21; it is still PUBLIC until you change it). Then check: Actions still run (private repos have a monthly minutes limit, not verified by Claude) and the chosen hosts can read a private repo. | Maanav | GitHub > Settings > Danger zone, or `gh repo view --json visibility`. |
| [ ] | CI is green on the release commit (backend and frontend jobs). | Claude checks, Maanav confirms | `gh run list --branch hardening --limit 1` shows `success`; the same commit hash as the release. |
| [ ] | Free-tier limits of the chosen hosts verified AT DEPLOY TIME (sleep behaviour, database size and expiry, build minutes). Not checked now on purpose. | Maanav + Claude at D25 | Read the host's pricing/limits page that day. |

## The 10-minute visual check (desktop 1280 px, then phone width ~360 px)
Use a throwaway account. At each page, look for: text cut off, things overlapping, sideways page scroll, buttons too small to tap, wrong numbers.

1. **Landing (`/`, logged out):** every sentence is true; "Sign up" and "Log in" work; no empty sections; no sideways scroll at phone width.
2. **Signup:** weak password (for example `1234`) shows the red server messages; an existing email shows an error; the show-password button is easy to tap on a phone.
3. **Logs:** the form, the five category cards (factor, unit, source line), the "source" links open the right pages (UK page, CEA PDF), the live estimate matches the saved value, 0 / empty / too-large quantity shows an inline error, recent entries list.
4. **Dashboard with data:** the three kg tiles, donut, 7-day chart, recent activity table (scrolls sideways on a phone, the page itself does not), insight text says "Rule-based insight". Also look at an empty account.
5. **Reports:** the title comes first, then the filters (phone); each category filter changes the totals; "Export CSV" downloads a file whose total equals the screen total; the footnote about unrounded totals is visible.
6. **404:** open `/nothing-here`; the page says "Page not found" and the link goes back.
7. **Logout:** log out from the top bar/sidebar; you land on `/login`; Back does not show dashboard data.


## Environment variables the host must set (names only, never values in the repo)
Backend (`backend/Dockerfile.prod`, see `.env.prod.example`):

| Name | Required | Note |
|---|---|---|
| `DJANGO_SECRET_KEY` | yes | 32+ characters. The app refuses to start without it. |
| `DJANGO_ALLOWED_HOSTS` | yes | The API host name(s), no scheme. The first one is used by the container healthcheck. |
| `CORS_ALLOWED_ORIGINS` | yes | The frontend origin with `https://`, no wildcard. |
| `CSRF_TRUSTED_ORIGINS` | yes | Same origin as above. |
| `DATABASE_URL` | yes | `postgres://user:password@host:5432/dbname`. |
| `DATABASE_SSL_REQUIRE` | decide | `True` if the host's Postgres needs SSL. |
| `DJANGO_BEHIND_HTTPS_PROXY` | decide | `True` only if the host's proxy terminates HTTPS and sets `X-Forwarded-Proto` itself (Django docs: strip the client's header first). Turns on the proxy header, HTTPS redirect, secure cookies and 1 hour HSTS. |
| `DJANGO_DEBUG` | no | Leave unset or `False`. |
| `CSV_IMPORT_ENABLED` | yes in the demo | `False` (no worker). The compose file sets it. |
| `PORT`, `WEB_CONCURRENCY` | no | Defaults 8000 and 2. Many hosts set `PORT` themselves. |

Frontend: build argument `VITE_API_URL` (must end with `/api`). The build fails without it.
Database container (compose only): `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`.

## D25 live backend: final env names and rollback (2026-11-22)
Render service `ecotracker-api` (free, Singapore, Docker, Dockerfile `backend/Dockerfile.prod`, context `backend`, branch `hardening`, auto-deploy OFF). Neon project `ecotracker` (free, Singapore, Postgres 16).
Env names set on the service (values are only in Render): `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, `DATABASE_URL`, `DATABASE_SSL_REQUIRE`, `DJANGO_BEHIND_HTTPS_PROXY`, `DJANGO_DEBUG`, `CSV_IMPORT_ENABLED`. `PORT` is set by Render. `WEB_CONCURRENCY` is not set; Render chose 1.
`CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` are still `https://placeholder.invalid` until D26 (the real frontend origin).
**Rollback:** in the Render dashboard open the service, then Events or Deploys, and redeploy an earlier commit (free services keep the 2 most recent previous deploys: [render.com/docs/free](https://render.com/docs/free), [render.com/docs/rollbacks](https://render.com/docs/rollbacks)). Or push a revert commit to `hardening` and trigger a manual deploy. Database changes are not rolled back by this.
No Owner row ticked on D25.

## D26a: real CORS origin (2026-11-22)
The API (`ecotracker-api`) now has `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` set to the exact frontend origin `https://ecotracker-web.onrender.com` (https, no trailing slash, no path, no wildcard). Checked with curl: real origin gets `access-control-allow-origin`; an unlisted origin gets none. The "real CORS origin" row stays UNTICKED: it is an Owner row.
Frontend: Render static site `ecotracker-web`; env `VITE_API_URL` (API URL ending in `/api`) and `NODE_VERSION=22.22.0`. Owner step still open: add the SPA rewrite rule `/*` to `/index.html` in the Render dashboard (see KNOWN-LIMITATIONS). Rollback: redeploy an earlier deploy from the Render dashboard (static sites keep deploy history there; limit for free services is the 2 most recent previous deploys per render.com/docs/free, read for web services).

## D26b: demo account and env names (2026-11-23)
Env NAMES added on the Render dashboard by the owner (values are not in the repo or in chat): API service `ecotracker-api`: `SEED_DEMO` (True) and `DEMO_PASSWORD`. Static site `ecotracker-web`: `VITE_DEMO_PASSWORD` (build time, same value as `DEMO_PASSWORD`; the demo password is public by design and shown on the Login page). Names are inferred from behaviour (the Render tools cannot list env vars): the API log shows the seed ran, and the new static bundle contains the demo box. The SPA rewrite `/*` to `/index.html` is set (checked with curl).
Rollback for the demo: set `SEED_DEMO` to anything other than True (or delete it) and redeploy; the command then does nothing. The demo user and its entries stay in the database until deleted by hand.
Smoke accounts (`smoke_a_*`, `smoke_b_*`, `smoke_ui_*` at example.com) are left in the Neon database until the owner approves a cleanup by exact username. No Owner row ticked on D26b.

## D27: README and cleanup (2026-11-24)
Smoke accounts (`smoke_a_*`, `smoke_b_*`, `smoke_ui_*`) were deleted from the Neon database by exact username after the owner approved (users 12 to 1, records 92 to 86); only `demo@example.com` (86 records) remains. Do not re-run the live smoke script without cleaning up again: it creates new throwaway accounts. `README.md` and `docs/README-EVIDENCE.md` added; no deploy, no env change, no tag. No Owner row ticked on D27.

## D28a: server day and redeploy (2026-11-24)
Deployed commit `ae95654` (CI run 45261308454 green on that exact commit) to `ecotracker-api` (deploy dep-dc2a8l2jnfac73f8dr60) and then `ecotracker-web` (dep-dc2a9iafngtc73asa8n0), both manual. No env var was set or changed. The API's day is now Asia/Kolkata (`TIME_ZONE` in settings); stored dates are untouched. The demo seed on the live API now writes 96 entries (the IST day is included).
**CEA check (report only, no factor changed):** the official page https://cea.nic.in/cdm-co2-baseline-view?mappingId=234&lang=en lists User Guide Version 22.0 (August 2026) and Version 21.0 (November 2025), newer than the Version 20.0 (December 2024) used in `docs/FACTOR-CHECK.md`. In v22.0 Appendix C Table B (incl. imports) the FY 2023-24 weighted average is still 0.727 (Table A, excl. imports, 0.729), so the app's value is unchanged for that year. Newer years are published: FY 2024-25 = 0.710 and FY 2025-26 = 0.675 (Table B), both marked with an asterisk about BM/CM and RE generation. The app uses FY 2023-24, so it is two fiscal years behind the latest published year. Owner decision needed: keep FY 2023-24 or update (a factor change needs its own check against the Excel database and a docs update).
No Owner row ticked on D28a.

## D28b: pre-publication audit (2026-11-24)
Read-only audit before any change of repo visibility. Nothing was changed on GitHub or Render; no tag, no merge, no branch deleted, no force-push. The repo is still PRIVATE (checked with `gh repo view`). Findings that the owner must decide on before making it public (details in the D28b report): the 55 old screenshots in history (one shows a plaintext test-account password), three author identities in commit metadata (two of them personal Gmail addresses), a third person's name in the metadata of three tracked `.docx` files, personal wording in `docs/PLAN.md` (another project, resume bullets), the old Django dev key in the first commit, `main` is 135 commits behind `hardening` (the default branch has no README), and the text of the "Repo set to PRIVATE" row above is stale. No Owner row ticked on D28b.


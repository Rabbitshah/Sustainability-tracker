# EcoTracker: Security

Written 2026-12-13 from the code at commit 5771fad. Not a penetration test. Items marked "verify" were not re-checked on this date.

## Assets
| Asset | Why it matters |
|---|---|
| User accounts (email, password hash) | Personal data |
| Emission records | Daily activity data of a person |
| `DJANGO_SECRET_KEY` | Signs JWTs; leak means forged logins |
| `DATABASE_URL` (Neon) | Full database access |
| `DEMO_PASSWORD` / `VITE_DEMO_PASSWORD` | Public by design; demo account only |
| Render and Neon accounts, GitHub repo | Control of hosting and code |

## Permission matrix
| Role | Register/login/health | Own records | Other users' records | Categories | Admin |
|---|---|---|---|---|---|
| Anonymous | yes | no | no | no (needs JWT) | none exists |
| Logged-in user | yes | read, create, edit, delete | no (querysets filter by owner; tests in `test_isolation.py`, `test_files_isolation.py`) | read | none |
| Demo visitor | same as user, on the public demo account | edits are lost at next wake-up | no | read | none |

The Django admin and the browsable API login are not routed in production. Clients cannot set `company`, `owner` or `co2e_impact` (read-only in serializers).

## Threats and controls
| Threat | Control | Gap |
|---|---|---|
| Reading another user's data (IDOR) | Owner-filtered querysets, isolation tests | None known |
| Fake CO2e values | Server calculates; field is read-only | None |
| Bad input | Quantity greater than 0 and at most 1,000,000, date limit, unit forced by category, password validators | None known |
| Weak or missing secret key | App refuses to boot with a key under 32 characters | None |
| Secrets in git | `.gitignore` covers env files; gitleaks 8.30.1 over history found 0 findings (2026-11-24). Old Django dev key exists in the first commit and was never used in production | Re-run before any public release |
| Token theft by XSS | No user HTML rendered; React escapes by default | Tokens are in `localStorage` (accepted risk) |
| Brute force on login | Django password hashing only | No rate limiting or lockout (TODO v1.1) |
| Account enumeration | none | Register says when an email exists (accepted) |
| Cross-origin abuse | CORS allow-list from env; wildcard off; unlisted origin gets no header (curl-checked) | None |
| Clear-text traffic | HTTPS at Render edge, Django redirect on, HSTS 1 hour, secure cookies | Proxy header behaviour proven by curl, not documented by Render (verify) |
| Debug page leak | `DJANGO_DEBUG` defaults False; JSON 404 | None |
| Unsafe upload | CSV only, 2 MB, 5,000 rows, all-or-nothing; import off in the demo | If import is on and Redis is down, endpoint is not guarded (TODO v1.1) |
| Supply chain | Python deps pinned; `npm ci` with lockfile; CI builds both prod images | Floating base image tags; no dependency scanner (verify) |
| No CSP or security headers on the frontend | none | Not built |

## Secrets handling
- Real values only in the Render and Neon dashboards and in local `backend/.env` and `.env.prod` (both git-ignored). The committed `.env.prod.example` and `backend/.env.example` hold names and safe defaults only.
- Never paste a secret in chat, issues, docs or logs. Docs name variables, not values.
- The demo password is public on purpose and is not stored in git ("see the Login page").
- CI uses dummy values that are not secrets.
- Rotate if exposed: `DJANGO_SECRET_KEY` (logs everyone out), Neon role password (update `DATABASE_URL`).

## Data privacy rules
- Store only email, password hash and activity records. No names, phone numbers or location.
- The demo account must never hold real data. Throwaway accounts use `@example.com`.
- Live smoke runs create `smoke_*` accounts; delete them by exact username after each run.

## API keys and scopes
No third-party API keys are used. Render and Neon access for tooling is by the owner's account tokens; keep them out of the repo.

## Pre-launch checklist (before making the repo public)
- [ ] Re-run a full-history secret scan and read the result.
- [ ] Owner decides on the old screenshots, the `.docx` files and personal commit emails in history (rewrite or accept).
- [ ] Confirm old keys from the earlier public period were rotated (owner answer pending).
- [ ] GitHub: secret scanning and push protection on; commit email privacy set.
- [ ] Tracked docs contain no home-folder paths, personal plans or secrets.
- [ ] LICENSE decided.
- [ ] CI green on the release commit; Render deploys come from that commit.
- [ ] Owner rows in `docs/DEPLOY-GATE.md` ticked by the owner only.

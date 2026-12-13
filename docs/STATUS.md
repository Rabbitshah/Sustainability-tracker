# EcoTracker: Status (2026-12-13)

One page: what is done, what is open. Day-by-day history is in `docs/PLAN.md`. Written from repo commit 5771fad. Items marked "verify" were not re-checked today.

## Done
| Area | State |
|---|---|
| Secrets, env-only settings, 32+ char key required | Done |
| Auth, per-user isolation, validation | Done, 105 backend tests |
| Five sourced factors, one `CATEGORIES` table | Done (checked 2026-11-21) |
| Frontend: Landing, Signup, Login, Dashboard, Logs, Reports, 404 | Done |
| CI: backend, frontend, prod-images | Done (green on the release candidate per earlier runs; re-check on the final commit) |
| Production containers, live API (Render) + DB (Neon) + frontend (Render) | Live, free tier, manual deploys |
| Demo account (`seed_demo`) and Login demo box | Live |
| README with screenshots, `docs/README-EVIDENCE.md`, KNOWN-LIMITATIONS, DEPLOY-GATE | Done |
| Server day = Asia/Kolkata; `<0.01 kg` display rule | Done (D28a) |
| Pre-publication audit | Done, report only (D28b) |
| Outdated planning files removed from the tree | Done (commit 5771fad) |
| This docs pack (PRD, ARCHITECTURE, DATABASE_SCHEMA, SECURITY, DATA_AND_MODEL_CARDS, COMPLIANCE) | Done 2026-12-13 |

## Open before the v1.0 tag (owner and release steps)
| # | Item | Who |
|---|---|---|
| 1 | Switch Render deploy branch from `hardening` to `main` on both services (verify current branch) | Owner |
| 2 | Confirm `main` equals the release commit and CI is green on it | Owner, with a review session |
| 3 | Tick the Owner rows in `docs/DEPLOY-GATE.md` that you checked yourself; reword the stale "still PUBLIC" row (do not tick for the owner) | Owner |
| 4 | Delete leftover `backend/tokens.txt` and `backend/media/uploads/tokens.txt` if they still exist; decide on the dev backup CSV | Owner |
| 5 | Remove stale mentions of the deleted `Commands` file in KNOWN-LIMITATIONS and bugs.md | Docs task |
| 6 | One cold-start figure everywhere (README says about 30 s; KNOWN-LIMITATIONS lists 22.8 s, 18.1 s, about 1 min) | Docs task |
| 7 | Add the CI badge to the README for `main` (needs the repo URL) | Owner gives URL |
| 8 | Explain the gitleaks gap (reported 133 commits scanned, repo had 139 at the time); re-run on the final history | Review session |
| 9 | Check Render Billing shows $0 (API fields showed `buildPlan: starter` while the service plan is free; meaning not verified) | Owner |
| 10 | Tag `v1.0` | Owner |

## Open only if the repo goes public (owner decisions)
- Old screenshots in history (one shows a throwaway test password), `.docx` files with a third person's name in metadata, personal commit emails, old Django dev key in the first commit: rewrite history or accept. No rewrite is approved.
- Were the old keys from the earlier public period rotated?
- LICENSE choice (none exists).
- Remove personal wording and local paths from tracked `docs/PLAN.md`, `docs/bugs.md`, `docs/DEPLOY-GATE.md`, or stop tracking them.
- GitHub: secret scanning, push protection, email privacy.

## v1.1 candidates (not started)
- Newer CEA electricity factor (FY 2024-25 0.710 or FY 2025-26 0.675, Table B, v22.0) after the owner cross-checks the Excel database and updates FACTOR-CHECK.
- Login and register rate limiting.
- Guard the import endpoint when the broker is down.
- Run the smoke script in CI with `SMOKE_NO_WORKER=1`.
- Rename or alias the `ai_advice` endpoint (it is plain arithmetic).
- Frontend tests (needs a new dev dependency; owner decision).

## Reported but not re-run today
Live demo status and deployed commit, smoke 33/33, cold-start time, test count of 105 (counted from the test files: 105 `def test_` entries; not executed today).

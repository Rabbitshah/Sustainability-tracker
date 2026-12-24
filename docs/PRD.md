# EcoTracker: Product Requirements (PRD)

Written 2026-12-13 from the repo at commit 5771fad. Status words: DONE = shipped and live in the demo; TODO = not built.
This is a portfolio project, not a certified carbon-accounting tool.

## Assumptions
- Single developer, about 1 hour per day, no deadline, free hosting only.
- Users are individuals logging their own household activity. No companies, no teams.
- The repo stays private until the owner decides at release (not recorded here).

## Problem
People who want a rough idea of their own carbon footprint have to use generic calculators with no history, or spreadsheets with unsourced factors. They want to log daily activity and see totals and a trend, with every factor traceable to a source.

## Goals
1. Log an activity in 5 categories and store the CO2e the server calculated from a sourced factor.
2. Show today, this month and all-time totals, a 7-day trend and a category split.
3. Show an honest month-over-month comparison (only when there is enough data).
4. Export the user's records as CSV.
5. Be safe to put on the internet: per-user isolation, no committed secrets, CI, live demo.

## Non-goals (decided, do not build in v1)
- Machine learning, LLM advice, chat. The insight is plain arithmetic and is labelled "Rule-based insight".
- Food category (no honest single factor), goals, notifications, community, settings page, PDF reports.
- Companies or teams (the `Company` table exists internally, one per user).
- Password reset, social login, 2FA, mobile app, i18n.
- Performance tuning, load testing.

## Personas
| Persona | Need |
|---|---|
| Home user in India | Log electricity, petrol, car km, waste, water; see the monthly trend |
| Reviewer (recruiter, engineer) | Open the live demo in 1 click, read the code, check the factor sources and the tests |

## Core capabilities
| # | Capability | Status |
|---|---|---|
| C1 | Sign up and log in (JWT access 60 min, refresh 1 day) | DONE |
| C2 | Five categories with unit, factor and source served by `GET /api/categories/` | DONE |
| C3 | Create, list, edit, delete emission records; server calculates CO2e | DONE |
| C4 | Dashboard: Today, month, all-time, 7-day trend, category donut, insight | DONE |
| C5 | Reports: category filter, totals, monthly bars, entries table, CSV export | DONE |
| C6 | Month comparison, shown only with at least 7 logged days last month | DONE |
| C7 | Demo account rebuilt at every server start (`seed_demo`) | DONE |
| C8 | CSV import API with Celery worker (no UI, off in the demo) | DONE (API only) |
| C9 | Login and register rate limiting | TODO |
| C10 | Newer CEA grid factor (FY 2024-25 or FY 2025-26) | TODO, owner decision |

## Inputs and outputs
- Input: category key, quantity (greater than 0, at most 1,000,000, at most 4 decimals), date (not later than UTC today + 1 day), email and password at signup.
- Output: stored `co2e_impact` in kg CO2e (5 decimals), KPI totals, comparison, rule-based insight text, CSV with columns `date,category,value,unit,co2e_kg`.

## Success metrics (numbers that can be checked)
| Metric | Target | Where measured |
|---|---|---|
| Backend tests passing | 105 of 105 (do not go below) | `manage.py test`, CI |
| CI on the release commit | green (3 jobs: backend, frontend, prod-images) | GitHub Actions |
| API smoke checks, live, no worker | 33 of 33 | `SMOKE_NO_WORKER=1 python scripts/smoke_api.py` |
| Stored CO2e of 1 unit equals the factor | 5 of 5 categories | test_conversions |
| Cold start of the free API | measured, not promised (samples: 22.8 s, 18.1 s, 29.3 s) | manual, verify |
| Every shown kg value uses one formatter | `grep -rn "toFixed(" sustainability-frontend/src` returns only `format.ts` | grep |

## Constraints
- Free tiers only: Render free web service and static site, Neon Free Postgres. No card on file on Render.
- Free API sleeps after 15 minutes idle; the demo account is rebuilt at each wake-up.
- Four of five factors are UK DESNZ/DEFRA 2026 values used in an India app. Electricity is CO2 only (CEA FY 2023-24, 0.727).
- No frontend tests. Manual checks were done in Chrome only.

## Release plan
| Version | Scope | State |
|---|---|---|
| v1.0 | Everything marked DONE above, live demo, docs, CI | Code done. Open: tag, merge/branch switch on Render, release decisions in DEPLOY-GATE |
| v1.1 | Newer CEA factor after owner cross-checks the Excel database; login throttling; import guard when the broker is down; smoke in CI | TODO |
| v2 | Only if there is a real reason: httpOnly cookie auth, password reset, frontend tests | Not planned |

## Risks
| Risk | Effect | Mitigation |
|---|---|---|
| UK factors used for India | Numbers may be off for Indian conditions | Stated in README and KNOWN-LIMITATIONS; sources shown on every card |
| Cold start of 20 to 30 s | Bad first impression | "Server is waking up" notice after 5 s; README says first load can take about 30 s |
| Tokens in localStorage | XSS could steal tokens | Documented; no user HTML is rendered; httpOnly cookies are a v2 option |
| Old commits hold test data and personal commit emails | Awkward if the repo goes public | Owner decision in DEPLOY-GATE (history rewrite not approved) |
| Render proxy header is not documented by Render | HTTPS redirect behaviour could change | Proven by curl only; re-check after Render changes (verify) |

## Open questions (owner)
1. Keep CEA FY 2023-24 (0.727) in v1.0 and move to a newer year in v1.1? (Current decision: yes.)
2. Make the repo public at release? If yes: LICENSE choice and history rewrite or not.
3. Were the old keys from the time the repo was public rotated?

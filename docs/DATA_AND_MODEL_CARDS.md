# EcoTracker: Data and model cards

Written 2026-12-13.

## Models
**There is no machine learning, no LLM and no trained model in EcoTracker.** The "Rule-based insight" is plain arithmetic (`generate_emission_insight` in `backend/core/utils.py`): this month's daily average versus last month's daily average, shown only when last month has at least 7 logged days. No model card is needed. Never describe it as AI or ML.

## Data card: emission factors (the only dataset that matters)
Stored in `backend/core/conversions.py` (`CATEGORIES`). kg CO2e per unit. Checked against the official files on 2026-11-21 (`docs/FACTOR-CHECK.md`).

| Key | Unit | Factor | Source | Notes |
|---|---|---|---|---|
| energy | kWh | 0.727 | CEA India, CO2 Baseline Database User Guide v20.0, Appendix C Table B, weighted average FY 2023-24 | CO2 only, not CO2e. Includes cross-border transfers (excluding them gives 0.729) |
| fuel | L | 2.075 | UK DESNZ/DEFRA GHG conversion factors 2026, petrol (average biofuel blend) | Direct emissions only |
| transport | km | 0.16591 | Same UK set, average car, unknown fuel | Direct only |
| water | m3 | 0.19130 | Same UK set, water supply | |
| waste | kg | 0.49729 | Same UK set, household residual waste to landfill (497.28993 per tonne, rounded to 5 decimals) | Owner accepted the rounding |

Limits: four of five factors are UK values in an India app. Upstream (well-to-tank) emissions are not counted. Factors are fixed in code; old records keep their stored value.

Newer CEA data exists (User Guide v22.0, August 2026): FY 2023-24 still 0.727, FY 2024-25 0.710, FY 2025-26 0.675 (Table B). These were read from the PDF only and not cross-checked against the Excel database. Verify before use. Planned for v1.1 by owner decision.

## Data card: user records
Source: entered by the user. Fields: date, category, quantity, unit, stored CO2e. No labels, no sensitive fields. Retention: until the user or the database owner deletes the account (no self-service delete exists).

## Data card: demo data
Synthetic, from `seed_demo` (fixed random seed 2026, dates relative to the start day, about 96 rows, all five categories, at least 8 logged days last month). Not real activity. Rebuilt at each server start.

## Other small parts
- No prompts, no TTS, no embeddings.
- Screenshots in `docs/img/` were taken from the live demo account.

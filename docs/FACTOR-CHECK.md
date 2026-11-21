# Factor check: conversions.py vs the official files

Generated 2026-11-21 08:43 UTC by a read-only script (openpyxl 3.1.5, pdfplumber 0.11.8 in a scratch venv outside the repo). Nothing was changed in `backend/core/conversions.py`. No Owner row in `docs/DEPLOY-GATE.md` was ticked.

## 1. Files

| File | URL | Size (bytes) | SHA-256 |
|---|---|---|---|
| `uk-flat-revised.xlsx` | https://assets.publishing.service.gov.uk/media/6a6c9748862aaf18d9c62ac9/ghg-conversion-factors-2026-flat-format-revised.xlsx | 515,426 | `a9a455ab396dae226d510c7be6233748416d490c41a5d20f3dc7a0c45feecd5e` |
| `uk-full-set.xlsx` | https://assets.publishing.service.gov.uk/media/6a29392bade52dc0882218a8/ghg-conversion-factors-2026-full-set.xlsx | 2,109,334 | `b5c4f2f86cdc74707337b2fb013b44ded189a1b528f5e29ea99856ba65ae0205` |
| `cea-user-guide-v20.pdf` | https://cea.nic.in/api/cdm-report-version/view-pdf/en/76 | 1,171,206 | `b881c258f58fd77c8faeb36479ccd1ed8bd111c45e708196df8a66ff7b29afc6` |

Retrieved 2026-11-21 (about 08:41 UTC) with curl over HTTPS, no TLS bypass. HTTP 200 for all three.

Flat file front page: Next publication date:  June 2027 | Factor set: Flat file; Version: 1.2 | Year: 2026.
Full set (sheet `Fuels`, cells B6:F6): Scope: Scope 1 Version: 1 Year: 2026.

## 2. Flat file (`Factors by Category`, header row 6)

Columns: ID | Scope | Level 1 | Level 2 | Level 3 | Level 4 | Column Text | UOM | GHG/Unit | GHG Conversion Factor 2026. Row numbers are Excel sheet rows.

### fuel: Petrol (average biofuel blend), litres (all four GHG/Unit rows)

| Sheet row | Scope | Level 1 | Level 2 | Level 3 | Level 4 | Column Text | UOM | GHG/Unit | GHG Conversion Factor 2026 |
|---|---|---|---|---|---|---|---|---|---|
| 283 | Scope 1 | Fuels | Liquid fuels | Petrol (average biofuel blend) |  |  | litres | kg CO2e | 2.075 |
| 284 | Scope 1 | Fuels | Liquid fuels | Petrol (average biofuel blend) |  |  | litres | kg CO2e of CO2 per unit | 2.06107 |
| 285 | Scope 1 | Fuels | Liquid fuels | Petrol (average biofuel blend) |  |  | litres | kg CO2e of CH4 per unit | 0.00806 |
| 286 | Scope 1 | Fuels | Liquid fuels | Petrol (average biofuel blend) |  |  | litres | kg CO2e of N2O per unit | 0.00587 |

Check: CO2 + CH4 + N2O parts = 2.07500 (total row 2.075).

### transport: Average car, Unknown fuel, km (every section that has it)

| Sheet row | Scope | Level 1 | Level 2 | Level 3 | Level 4 | Column Text | UOM | GHG/Unit | GHG Conversion Factor 2026 |
|---|---|---|---|---|---|---|---|---|---|
| 1816 | Scope 1 | Passenger vehicles | Cars (by size) | Average car |  | Unknown | km | kg CO2e | 0.16591 |
| 1817 | Scope 1 | Passenger vehicles | Cars (by size) | Average car |  | Unknown | km | kg CO2e of CO2 per unit | 0.16474 |
| 1818 | Scope 1 | Passenger vehicles | Cars (by size) | Average car |  | Unknown | km | kg CO2e of CH4 per unit | 0.00019 |
| 1819 | Scope 1 | Passenger vehicles | Cars (by size) | Average car |  | Unknown | km | kg CO2e of N2O per unit | 0.00098 |
| 2771 | Scope 1 | SECR kWh pass & delivery vehs | Cars (by size) | Average car |  | Unknown | km | kWh (Net CV) | 0.68472 |
| 5353 | Scope 3 | Business travel- land | Cars (by size) | Average car |  | Unknown | km | kg CO2e | 0.16591 |
| 5354 | Scope 3 | Business travel- land | Cars (by size) | Average car |  | Unknown | km | kg CO2e of CO2 per unit | 0.16474 |
| 5355 | Scope 3 | Business travel- land | Cars (by size) | Average car |  | Unknown | km | kg CO2e of CH4 per unit | 0.00019 |
| 5356 | Scope 3 | Business travel- land | Cars (by size) | Average car |  | Unknown | km | kg CO2e of N2O per unit | 0.00098 |
| 5674 | Scope 3 | WTT- pass vehs & travel- land | WTT- cars (by size) | Average car |  | Unknown | km | kg CO2e | 0.04399 |
| 8242 | Scope 3 | Managed assets- vehicles | Managed cars (by size) | Average car |  | Unknown | km | kg CO2e | 0.16591 |
| 8243 | Scope 3 | Managed assets- vehicles | Managed cars (by size) | Average car |  | Unknown | km | kg CO2e of CO2 per unit | 0.16474 |
| 8244 | Scope 3 | Managed assets- vehicles | Managed cars (by size) | Average car |  | Unknown | km | kg CO2e of CH4 per unit | 0.00019 |
| 8245 | Scope 3 | Managed assets- vehicles | Managed cars (by size) | Average car |  | Unknown | km | kg CO2e of N2O per unit | 0.00098 |

The tank-to-wheel total (`kg CO2e`) is the same 0.16591 in Passenger vehicles (Scope 1), Business travel- land and Managed assets- vehicles. The `WTT- pass vehs & travel- land` row (0.04399) is the well-to-tank add-on, a separate category the app does not use. The app uses the Passenger vehicles total only.

### water: Water supply

| Sheet row | Scope | Level 1 | Level 2 | Level 3 | Level 4 | Column Text | UOM | GHG/Unit | GHG Conversion Factor 2026 |
|---|---|---|---|---|---|---|---|---|---|
| 3944 | Scope 3 | Water supply | Water supply | Water supply |  |  | cubic metres | kg CO2e | 0.1913 |
| 3945 | Scope 3 | Water supply | Water supply | Water supply |  |  | million litres | kg CO2e | 191.30156 |

### waste: Waste disposal / Refuse / Household residual waste (all treatment routes, unit as in the file)

| Sheet row | Scope | Level 1 | Level 2 | Level 3 | Level 4 | Column Text | UOM | GHG/Unit | GHG Conversion Factor 2026 |
|---|---|---|---|---|---|---|---|---|---|
| 4228 | Scope 3 | Waste disposal | Refuse | Household residual waste |  | Re-use | tonnes | kg CO2e |  |
| 4229 | Scope 3 | Waste disposal | Refuse | Household residual waste |  | Open-loop | tonnes | kg CO2e | 4.65358 |
| 4230 | Scope 3 | Waste disposal | Refuse | Household residual waste |  | Closed-loop | tonnes | kg CO2e | 4.65358 |
| 4231 | Scope 3 | Waste disposal | Refuse | Household residual waste |  | Combustion | tonnes | kg CO2e | 4.65358 |
| 4232 | Scope 3 | Waste disposal | Refuse | Household residual waste |  | Composting | tonnes | kg CO2e |  |
| 4233 | Scope 3 | Waste disposal | Refuse | Household residual waste |  | Landfill | tonnes | kg CO2e | 497.28993 |
| 4234 | Scope 3 | Waste disposal | Refuse | Household residual waste |  | Anaerobic digestion | tonnes | kg CO2e | 9.00687 |

Exactly one row has Column Text = Landfill. Unit in the file: **tonnes** (per tonne). Division by 1000: 497.28993 / 1000 = **0.49728993** kg CO2e per kg.

Nearest other rows with "landfill" for a refuse stream: none with the label "Household residual waste" other than the row above, so the choice is not ambiguous. (Other Refuse streams exist; they are different waste types.)

Waste types under `Refuse` in the flat file: Commercial and industrial waste, Household residual waste, Organic: food and drink waste, Organic: garden waste, Organic: mixed food and garden waste.

## 3. Full set (the cells that hold the same values)

| Factor | Cell | Value | Labels read from the same row/column |
|---|---|---|---|
| fuel | `Fuels!D96` | 2.075 | row B95 'Petrol (average biofuel blend)', C96 'litres', column D header 'kg CO2e' (cells D94:G94 belong to the row above) |
| transport | `Passenger vehicles!X54` | 0.16591 | B54 'Average car', C54 'km', group header X46 'Unknown', X47 'kg CO2e' |
| water | `Water supply!D18` | 0.1913 | A18 'Water supply', C18 'cubic metres', D17 'kg CO2e' |
| waste | `Waste disposal!I48` | 497.28993 | B48 'Household residual waste', C48 'tonnes', column header I46 'Landfill', I47 'kg CO2e' |

## 4. Flat file vs full set

| Factor | Flat file | Full set | Identical? |
|---|---|---|---|
| fuel | 2.075 | 2.075 | yes |
| transport | 0.16591 | 0.16591 | yes |
| water | 0.1913 | 0.1913 | yes |
| waste | 497.28993 | 497.28993 | yes |

Result: all four UK values are identical in both files. Version labels differ (flat file 1.2, full set 1), so the "revised" flat file did not change these four values.

## 5. CEA user guide (electricity)

PDF page 31 of 33 (printed page number "Page | 28"). Appendix C - Grid Emission Factors. Values are rounded in the PDF (it says: "Values are rounded off at two decimals here. See Database (Excel File, Worksheet "Re-sults") for additional decimals."), but the 2022-23 and 2023-24 columns show three decimals.

Extracted lines (verbatim):

```
Appendix C – Grid Emission Factors
Table A: Values for FY 2019-20 to 2023-24, excluding cross-border electricity transfers.
Emission Factors (tCO 2 /MWh) (excl. Imports) 2019-20 2020-21 2021-22 2022-23 2023-24*
Weighted Average Emission Rate (Incl RES) 0.713 0.703 0.715 0.719 0.729
Table B: Values for FY 2019-20 to 2023-24, including cross-border electricity transfers.
Emission Factors (tCO 2 /MWh) (incl. Imports) 2019-20 2020-21 2021-22 2022-23 2023-24*
Weighted Average Emission Rate Incl RES (2) 0.71 0.70 0.71 0.716 0.727
```

- Table A header: "excluding cross-border electricity transfers" (excl. Imports): 2023-24* = **0.729** tCO2/MWh.
- Table B header: "including cross-border electricity transfers" (incl. Imports): 2023-24* = **0.727** tCO2/MWh. This is the value the app uses.
- Unit: tCO2/MWh = kg CO2/kWh (1 t = 1000 kg, 1 MWh = 1000 kWh). It is CO2, not CO2e.
- The asterisk footnote in the PDF reads: "*BM and CM calculation for 2023-24 is accounted for RE generation into the grid". It does not say "provisional".
- Searching all 33 pages for "provisional": 2 lines, all on PDF page(s) 10. Verbatim lines:
  - p.10: `(provisional figure) 7.The estimated Energy injection into the grid by captive plants is 17560`
  - p.10: `MUs (provisional figure) in FY 2023-24. The details of captive plants could not be added in this`
  Context (PDF page 10, Captive power stations): the FY 2023-24 captive generation (214,581 MUs) and the energy injected into the grid by captive plants (17,560 MUs) are called "provisional figure", and the text says this injection "is accounted for calculation of Weighted Average emission factor of the Indian Grid (Table S)". So some FY 2023-24 inputs behind the weighted average are provisional estimates. The PDF never labels the 0.727 value itself as provisional; "the factor is provisional" is the owner's statement, supported only indirectly by this page.

## 6. Final table

Official value = computed from the file (UK rows: file value; waste: tonne value / 1000; electricity: parsed from the PDF text). Code value = read from `backend/core/conversions.py`.

| Category | Value in conversions.py | Value in the official file | Unit in file | Exact match | Match at the 5 decimals the code stores |
|---|---|---|---|---|---|
| energy | 0.727 | 0.727 | tCO2/MWh (= kg CO2/kWh) (tCO2/MWh) | yes | yes |
| fuel | 2.075 | 2.075 | litres (kg CO2e) | yes | yes |
| waste | 0.49729 | 0.49728993 | tonnes (divide by 1000 for per kg) (kg CO2e) | no | yes |
| transport | 0.16591 | 0.16591 | km (kg CO2e) | yes | yes |
| water | 0.19130 | 0.1913 | cubic metres (kg CO2e) | yes | yes |

Notes:
- waste: the factor is stored as 0.49729, rounded to 5 decimals from 497.28993 kg per tonne (0.49728993 per kg). The file gives 497.28993 kg CO2e per tonne. 497.28993 / 1000 = 0.49728993. The code stores 0.49729, which is that value rounded to 5 decimals (difference 0.00000007 kg per kg, a relative difference of about 1.4e-7). It is not bit-for-bit equal; it is the 5-decimal rounding.
- The UK factors are for the UK. The file labels them "Scope 1/3" company-reporting factors. See `docs/KNOWN-LIMITATIONS.md` for the UK-in-India caveat.
- Not checked here: the Excel database file behind the CEA PDF (it has more decimals than the PDF).

**Overall: all five factors match the official files (waste only after rounding to 5 decimals).**

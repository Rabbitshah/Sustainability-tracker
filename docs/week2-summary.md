# Week 2 summary (D8-D14)
1. **Shipped:** auth by default + per-user isolation, one category/unit/factor table, validation and password rules, JSON errors, CSV upload hardening (all-or-nothing, status field), email normalisation, 79 tests (mutation-checked) and a 39/39 API smoke script.
2. **Repo:** https://github.com/Rabbitshah/Sustainability-traker (branch `hardening`).
3. **What broke / found:** the D10 value rule now blocks zero-value logs from the UI (F5); the frontend has a likely crash on saved records (F4: decimals arrive as strings) and a misleading "kg CO2e" label (F6). Details in `docs/bugs.md`, "Frontend contract audit". Not browser-verified.
4. **Hours spent:** [YOU FILL IN]
5. **Left:** UI pass (yours), factor sources `TODO(user)` (yours), then frontend cleanup D15-D17, AI decision D18, CI and deploy weeks 3-4.

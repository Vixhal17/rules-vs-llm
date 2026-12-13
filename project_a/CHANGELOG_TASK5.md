# CHANGELOG — Task 5: Adding FY 2025-26 (AY 2026-27)

## Before Changes (`financial_year="2025-26"`, `gross_salary=1275000`, `age=30`)

| System | Behavior | Result |
| --- | --- | --- |
| `engine/` | **Failed loudly** (safe) | Raised `FileNotFoundError: Rules file not found for financial year 2025-26: ...\project_a\rules\fy2025_26.yaml` |
| `compiled/reviewed_v2.py` | **Silently returned wrong FY 2024-25 numbers** (unsafe) | Returned `new=83200, old=187200` (expected FY 2025-26: `new=0, old=187200`) |

## Changes Made (Rules Engine Only)

- Added `project_a/rules/fy2025_26.yaml` with FY 2025-26 (AY 2026-27) statutory rates from Finance Act, 2025:
  - New regime slabs: `0–4L` (0%), `4–8L` (5%), `8–12L` (10%), `12–16L` (15%), `16–20L` (20%), `20–24L` (25%), `24L+` (30%).
  - New regime Section 87A rebate: up to `12,00,000`, max `60,000`, with marginal relief above `12,00,000`.
  - Old regime, surcharge, cess, deductions, and rounding unchanged.
- No changes needed in `project_a/engine/calculator.py` — it already selects `rules/fy{year}.yaml` dynamically and raises `FileNotFoundError` for unknown financial years.
- Added `project_a/tests/anchor_2025_26.csv` and `project_a/tests/test_anchor_2025_26.py` (including an unknown-year test for `2099-00`).
- `compiled/reviewed_v2.py` was **not** updated (intentionally left as-is per task instructions).

## What Broke

- Nothing broke in the rules engine or any FY 2024-25 test — adding `fy2025_26.yaml` alone made all FY 2025-26 anchor cases pass without touching Python engine code.
- `compiled/reviewed_v2.py` silently ignores `financial_year`, so any caller passing `2025-26` gets stale FY 2024-25 tax (`83,200` instead of `0` on `12,75,000` gross salary).

## Time Taken

- Under 2 minutes end-to-end (baseline check + authoring `fy2025_26.yaml` + anchor tests + full pytest run).

## Source Text Correction (`rule_text_fy2025_26.txt`)

- Copied `project_a/rules/rule_text_fy2024_25.txt` to `project_a/rules/rule_text_fy2025_26.txt` (old file left untouched).
- Updated all 5 `Assessment Year 2025-26` headings to `Assessment Year 2026-27`.
- Replaced new-regime slabs with the AY 2026-27 slabs from `project_a/rules/source_tax_rates_page.txt` (`0–4L`, `4–8L`, `8–12L`, `12–16L`, `16–20L`, `20–24L`, `24L+`).
- Replaced Section 87A note (a) with note (b) from `project_a/rules/source_tax_rates_page.txt` and **corrected a bug in the source page**: changed all 3 occurrences of `Rs. 7,00,000` to `Rs. 12,00,000` (matching Finance Act, 2025).

## FY 2025-26 Comparison on `anchor_2025_26.csv` (`B1`–`B5`)

| Approach | Passed | Time | Errors / Notes |
| --- | :---: | ---: | --- |
| **Rules Engine** (`engine/` + `fy2025_26.yaml`) | **5 / 5** | `< 1s` | None; zero Python code changes |
| **Compiled** (`compiled/generated_fy2025_26_v1.py`, unchanged) | **5 / 5** | `9.84s` compile + `0.11 ms` run | All 5 anchor cases matched exactly without edits |
| **Live LLM** (`gemini-3.5-flash-lite` + `rule_text_fy2025_26.txt`) | **0 / 5** | `20.03s` | All 5 returned wrong numbers (no API errors) |

### Live LLM Case-by-Case Breakdown (`B1`–`B5`)

- `B1` (`gross=1275000`): **FAIL** — exp `(0, 187200)`, got `(0, 10920)` (`3220.04 ms`)
- `B2` (`gross=1285000`): **FAIL** — exp `(10400, 190320)`, got `(0, 9360)` (`3687.39 ms`)
- `B3` (`gross=1575000`): **FAIL** — exp `(109200, 280800)`, got `(0, 13000)` (`5050.17 ms`)
- `B4` (`gross=2575000`): **FAIL** — exp `(343200, 592800)`, got `(249600, 570960)` (`4799.22 ms`)
- `B5` (`gross=5100000`): **FAIL** — exp `(1149200, 1417000)`, got `(1404000, 1502800)` (`3259.47 ms`)

## Regression Check: `compiled/generated_fy2025_26_v1.py` on `cases.csv` + `D1` (`old_tax` only, no fixes applied)

- **Overall `old_tax` match**: **225 / 270 passed** (`45` failed)
- **`D1` `new_tax` invariance check**: **PASS** (`97500` with all old-regime deductions vs `97500` with none)

### Failures Grouped by Root Cause (`generated_fy2025_26_v1.py`)

| # | Root Cause | Case Count | Faulty Lines | Affected Cases |
| --- | --- | ---: | --- | --- |
| 1 | Subtracted `taxable_hra` instead of `hra_exemption` in the old regime (Section 10(13A)) — same bug as `generated_v1.py` | **33** | Lines `37`, `48` | `C229`–`C260` (32), `D1` (1) |
| 2 | Hardcoded below-60 base tax (`112500`) in old-regime surcharge marginal relief for senior (`110000`) and super-senior (`100000`) citizens | **8** | Lines `110`, `116`, `123`, `130` | `C127`–`C134` (8) |
| 3 | Applied flat `50000` cap for Section 80D regardless of age (ignores `25000` cap for non-senior self/parents) | **5** | Line `42` | `C183`, `C188`, `C203`, `C208` (4), `D1` (1) |

*(Overlap: `D1` is hit by both Cause 1 and Cause 3. Unique failing cases = `45`.)*

## Fixes Applied in `compiled/reviewed_fy2025_26_v2.py` (`v1` left unchanged)

1. **Lines `37`, `48`**: Removed `taxable_hra` and changed `salary_income_old = max(0, net_salary_old - hra_exemption)` (Section 10(13A), Income-tax Act, 1961).
2. **Line `42`**: Replaced flat `50000` Section 80D caps with age-based caps (`50000` if `age >= 60` else `25000` for self; `50000` if `parents_age is not None and parents_age >= 60` else `25000` for parents).
3. **Lines `110`, `116`, `123`, `130`**: Replaced hardcoded `112500` base tax at ₹10L in old-regime surcharge marginal relief with `old_base_10l = 100000 if age >= 80 else (110000 if age >= 60 else 112500)`.

### Verification on `reviewed_fy2025_26_v2.py`

- FY 2025-26 anchors (`B1`–`B5`): **5 / 5 passed**
- Old-regime cases (`cases.csv` 269 + `D1`): **270 / 270 passed**
- Total runtime: **`5.54 ms`** (fix + test time: under 1 minute)

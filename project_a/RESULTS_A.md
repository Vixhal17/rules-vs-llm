# Project A — Indian Income Tax Calculator: Final Results (`RESULTS_A.md`)

**Model tested:** `gemini-3.5-flash-lite` (`temperature=0`, JSON mode) · **Tax years:** FY 2024–25 (`AY 2025–26`) & FY 2025–26 (`AY 2026–27`)  
**Reproduced run ID:** `20261217_113617` (`results/pytest_counts.json`, `results/compiled_counts.json`, `results/costs.csv`, `project_a/eval/*.csv`)

## 1. Comparison Table (Saved CSV/JSON Outputs Only)

| Approach | Accuracy (FY 2024–25) | Accuracy (FY 2025–26) | 10-Run Determinism (`A2`, `A3`, `D1`) | Latency | Tokens (Avg In / Out) | Cost / 1,000 Requests\* | Clause Traceability |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Rules Engine** (`engine/` + YAML) | `281` total pytest pass (`6.18 s`, `results/pytest_counts.json`) | Included in `281` pytest pass (`5/5` anchors + unknown-year `FileNotFoundError`) | `10/10` pass, `1` distinct answer on all 3 cases | `16.70–17.62 ms` avg (`14.49–26.21 ms` range) | `0 / 0` | `$0.00` | **Yes** — every step cites statutory section from YAML |
| **Compiled Rules v1** (`generated_v1.py`, unedited) | `229/269` `cases.csv` (`both_passed`, `compiled_counts.json`); `0/1` `D1`, `5/5` anchors | `generated_fy2025_26_v1.py`: `225/269` `old_tax` (`compiled_counts.json`); `5/5` anchors | `not measured` | `0.11 ms` (`5` anchors, `CHANGELOG_TASK5.md`); `9.84 s` FY 2025–26 compile | `not measured` | `$0.00` runtime | **Partial** — summary trace only (`4–9` steps) |
| **Compiled Rules v2** (human-reviewed) | `269/269` `cases.csv` (`compiled_counts.json`), `1/1` `D1`, `5/5` anchors | `269/269` `old_tax` (`compiled_counts.json`), `5/5` anchors | `10/10` pass, `1` distinct answer on all 3 cases | `0.01 ms` avg (`0.00–0.05 ms` range) | `0 / 0` runtime | `$0.00` runtime | **Partial** — summary trace only |
| **Direct Live LLM** (`llm/query_calculator.py`) | `1/6` (`A1`–`A5` + `D1`, `results_llm.csv`) | `0/5` (`B1`–`B5`, `CHANGELOG_TASK5.md`) | `0/10` pass on all 3 cases; `3`, `5`, `6` distinct answers | `3023.64–4174.59 ms` (`A1`–`A5`/`D1`); 10-run per-case avg `3271.21–4509.78 ms` (full range `2818.58–12600.41 ms`) | `5606.33 / 687.0` (`costs.csv`) | `$3.3994` (`~$3.40`) | **No** — vague clauses, totals may not follow steps |
| **NL Parser → Rules Engine** (`parser/parse.py`, v3) | `51/52` (`28/29` calculate, `23/23` ask; `0` false calculates, `results_parser.csv`) | Included in `52`-row set | `not measured` | `2129.07 ms` avg (`1709.49–2567.13 ms` range) | `471.73 / 202.37` (`costs.csv`) | `$0.6474` (`~$0.65`) | **Yes** — full statutory trace from rules engine |

*\*Paid-rate estimate saved in `results/costs.csv` at `$0.30 / 1M` input tokens and `$2.50 / 1M` output tokens (test runs used the free tier).*

**Estimated cost for `100,000` users (`1` request each, saved in `results/costs.csv`):**
- **Parser (`parser/parse.py` → `engine/`):** **`$64.74`** (`~$65`)
- **Direct Live LLM (`llm/query_calculator.py`):** **`$339.94`** (`~$340`)
- **Rules Engine / Compiled runtime:** **`$0.00`** API cost

### Parser Progression (Saved Runs + Historical Note)

| Run | `calculate` | `ask` | Total | Calculated When Should Ask | Avg Latency | Avg Tokens (In / Out) |
| --- | :---: | :---: | :---: | --- | ---: | --- |
| **Run 1** (baseline) | *(see `results/historical_notes.md` — from an unsaved log; not reproducible by `run_all.py`)* | | | | | |
| **Run 2** (`v2_salary_source_count`, `results_parser.csv`) | `29/29` | `22/23` | `51/52` | `1` (`P35`) | `2141.78 ms` | `371.7 / 191.6` |
| **Run 3** (`v3_salary_period`, `results_parser.csv`) | `28/29` | **`23/23`** | `51/52` | **`0`** (`P09` asked safely: `"gross salary 1500000"` didn't state annual/monthly) | `2129.07 ms` | `471.73 / 202.37` |

## 2. Task 5 Log — Adding FY 2025–26 (`AY 2026–27`)

- **Change time per implementation:**
  - Rules engine (`rules/fy2025_26.yaml` + anchor tests): **not timed** (`run_all.py` pytest duration `6.18 s` for `281` tests — not change time).
  - Compiled FY 2025–26 (`generated_fy2025_26_v1.py`): compile call logged at **`9.84 s`** (`CHANGELOG_TASK5.md`); anchor test run time was `0.11 ms`.
  - Compiled FY 2025–26 fix (`reviewed_fy2025_26_v2.py`): **not timed** (test run time was `5.54 ms` — not change time).
  - Live LLM on `B1`–`B5`: **not timed** as a code change (`5`-call eval run time was `20.03 s`).
- **Silent failures observed:**
  - `compiled/reviewed_v2.py` ignored `financial_year="2025-26"` and **silently returned FY 2024–25 tax** (`new=83200, old=187200` instead of `new=0, old=187200`, `CHANGELOG_TASK5.md`).
  - `engine/` **failed loudly** with `FileNotFoundError` until `rules/fy2025_26.yaml` was added.
  - `compiled/generated_v1.py` (FY 2024–25) silently returned wrong values on `41` cases (`review_log.md`) across `3` overlapping root causes: **`33` HRA** (`hra_taxable` subtracted instead of `hra_exempt`), **`9` `80CCD(1B)`** (allowed in new regime), and **`1` city spelling** (`"kolcutta"` instead of `"kolkata"`).
  - **Live Gemini on `A2`**: its cached raw response steps summed to `59800` (`57500` + `2300` cess), yet its reported `old_tax` in `results_llm.csv` was `10920`.
  - Raw source page (`source_tax_rates_page.txt`) contained a **wrong AY 2026–27 rebate threshold** in note `(b)`: `Rs. 7,00,000` instead of `Rs. 12,00,000` (corrected in `rule_text_fy2025_26.txt`).
- **Compiled FY 2025–26 (`generated_fy2025_26_v1.py`) regression:** `225/269` `old_tax` on `cases.csv` (`compiled_counts.json`) + `D1` failure (`45` total failures in `CHANGELOG_TASK5.md`) across `3` root causes — subtracted `taxable_hra` instead of `hra_exemption` (`33` cases), hardcoded below-`60` base tax `112500` in surcharge marginal relief (`8` cases), and flat `50000` Section 80D cap (`5` cases). After those `3` fixes in `reviewed_fy2025_26_v2.py`: `269/269` `old_tax` (`compiled_counts.json`) and `5/5` anchors passed.

## 3. Recommended Final Design

```text
User message (English / Hinglish)
  → 1. Parser [hybrid: LLM extraction + Python guardrails] (`parser/parse.py`):
       Gemini extracts structured fields (unstated = null), salary_source_count, salary_period, ambiguities, contradictions;
       Python blocks missing required fields, unsupported years, missing HRA/80D dependencies, >1 salary source, unstated salary_period.
  → 2. User Confirmation [proposed, not built]:
       user confirms extracted fields before calculation (mitigates residual parser slips).
  → 3. Tax Calculator [rule] (`engine/calculator.py` + `rules/fyXXXX_YY.yaml`):
       deterministic calculation + full statutory clause trace.
```

Why:
- Arithmetic by rules: the engine was correct and identical in all `30` repeat runs (`results_determinism.csv`); live Gemini was correct in `0` of `30`.
- LLM only for reading text: the parser scored `51/52` with `0` false calculations on its own test set (`results_parser.csv`).
- Not compiled code: reviewed FY 2024–25 code passed (`269/269` in `compiled_counts.json`), but the FY 2025–26 recompile needed fresh fixes (`225/269` `old_tax` before fixes).

## 4. Next Budget Rollout Checklist

1. Add a new `rules/fyXXXX_YY.yaml` with a `source` citation on every value (zero Python engine code changes expected).
2. Check all section numbers against the **Income-tax Act, 2025** for **tax year 2026–27 onward** (not only the Income-tax Act, 1961).
3. Hand-check and add new anchor cases (`tests/anchor_XXXX_YY.csv`) verified against the official Income Tax Department calculator.
4. Run the full pytest suite covering all prior years, the new anchors, and unknown-year rejection (`FileNotFoundError`).

## 5. Limits

- **Small LLM sample:** Live LLM tax calculation was tested on `6` FY 2024–25 cases (`results_llm.csv`) and `5` FY 2025–26 cases (`CHANGELOG_TASK5.md`); determinism ran `10` repetitions on `3` cases (`results_determinism.csv`).
- **Single model:** All reported evaluation numbers use `gemini-3.5-flash-lite`.
- **Parser tuned on its own test set:** `salary_source_count` and `salary_period` were added after inspecting failures in `descriptions.csv`; no held-out evaluation set was run.
- **AI-written test generator & official check scope:** `tests/generate_cases.py` was generated independently without reading `engine/` or `rules/`, and the `24` rows in `official_checks.csv` cover **tax on taxable income only — not deductions**.
- **Unmeasured items:** 10-run determinism for unedited `v1` and `parser/parse.py` was **not measured**.
- `24` cases in `official_checks.csv` plus `5` rows in `anchor_cases.csv` are marked `verified=yes` (FY 2024–25); FY 2025–26 anchors were worked out by hand and not verified there.

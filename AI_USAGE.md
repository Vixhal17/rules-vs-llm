# AI Usage & Error Log (`AI_USAGE.md`)

## Tools Used

- **Coding assistant:** Antigravity (used to draft rules YAML, Python modules, independent test generators, profilers, and evaluation scripts; all outputs were verified by running pytest, CSV comparisons, and manual spot-checks).
- **LLM under test:** Google Gemini `gemini-3.5-flash-lite` via REST (`temperature=0`, JSON mode / `responseSchema`) in `project_a/llm/client.py`, plus a single-prompt smoke check on Groq `openai/gpt-oss-120b`.
- **Verification tools:** `pytest` (281 Project A tests, 13 Project B tests), NYC Open Data Socrata API (`erm2-nwe9`), local SHA-256 disk cache (`project_a/llm/cache/`), and manual review of random flagged samples (`review_samples.md`).

## AI Mistakes & How Each Was Caught

1. **Biased first NYC 311 download sample (`15 / 365` days)**
   - *What went wrong:* Initial `project_b/download.py` ordered each month by `created_date ASC` and took the first `4,167` rows, capturing only the first 1–2 days of each month (`15 / 365` distinct days).
   - *How caught:* Manual review of the sampling strategy prompted adding a day-and-hour coverage check (`report_coverage`), immediately exposing `15 / 365` distinct days. Switching to `20` evenly spaced offsets of `208` rows across each month's total count raised coverage to **`244 / 365` distinct days** (`49,920` rows).

2. **`caller_name` regex causing `2,381` false PII matches (`0/30` precision)**
   - *What went wrong:* `CALLER_NAME_RE` matched phrases like `"contact information"` or `"reported by another"` case-insensitively inside standard HPD/DEP resolution templates (`2,381` hits), alongside `1,619` agency phone hits.
   - *How caught:* Exporting `30` random flagged rows with masked snippets (`baseline_review_samples.md`) and manually reviewing them revealed **`0/30` precision** for both PII and status contradictions (`0/22` for ZIPs). Removing `CALLER_NAME_RE` and filtering repeating agency contacts cut PII flags from `2,460` → **`23`** rows (`ZIP` `22` → **`0`**, `status` `1,113` → **`100`**).

3. **Near-duplicates chaining past `600s`**
   - *What went wrong:* `profile.py` checked `(dt - cluster[-1][0]) <= 600s` instead of anchoring to `cluster[0][0]`, allowing chains of 9-minute gaps to accumulate far beyond 10 minutes (`gap > 600s`).
   - *How caught:* Inspecting the `rule` column (`gap=...s`) in `review_samples.md` showed gaps exceeding `600s`. Fixed to compare against `cluster[0][0]` (`max_gap = 598s`, reducing count `2,762` → `2,663`) and added regression unit test `test_near_duplicates_do_not_chain_past_600s`.

4. **`generated_v1.py` HRA subtraction bug (`33` silent failures)**
   - *What went wrong:* Gemini-compiled `generated_v1.py` subtracted `hra_taxable` instead of `hra_exempt` from `gross_salary` under the old regime (`lines 100, 114`), alongside allowing `80CCD(1B)` in the new regime (`9` cases) and misspelling `"kolcutta"` (`1` case). Interestingly, the FY 2025–26 recompile (`generated_fy2025_26_v1.py`) repeated the **exact same HRA bug** (`33` cases).
   - *How caught:* Automated comparison against the independent `cases.csv` (`269` rows) and `D1` caught all `41` failures immediately (`229/269` + `0/1` `D1`), which were grouped by root cause and fixed cleanly in `reviewed_v2.py` (`275/275`).

5. **Wrong Section 87A rebate figure on the official source page (`Rs. 7,00,000` vs `Rs. 12,00,000`)**
   - *What went wrong:* In `project_a/rules/source_tax_rates_page.txt` (copied from the Income Tax Department portal), note `(b)` for AY 2026–27 erroneously repeated `Rs. 7,00,000` instead of `Rs. 12,00,000` (while stating the `Rs. 60,000` rebate).
   - *How caught:* Cross-checking the statutory AY 2026–27 slab/rebate threshold (`12,00,000` for `60,000` max rebate) and anchor tests (`B1`–`B2` at `12,75,000` / `12,85,000` gross) exposed the source-page typo, which was corrected in `rule_text_fy2025_26.txt` and logged in `CHANGELOG_TASK5.md`.

# AI Usage & Error Log (`AI_USAGE.md`)

## Tools Used

- **Antigravity (coding assistant):** drafted the rules YAML, the
  Python modules, the independent test generator, the profiler,
  injector, detectors and evaluation scripts, and the compiled-rules
  experiment.
- **Claude (chat assistant):** planned the order of work, wrote the
  prompts I gave to Antigravity, and reviewed outputs I pasted back,
  flagging problems. It did not run my code or access my repo.
- **Gemini gemini-3.5-flash-lite:** the LLM under test (temperature 0,
  JSON mode). Groq gpt-oss-120b was used once as a smoke test only.
- **Checking:** pytest, the Income Tax Department's online calculator,
  and my own reading of sampled rows (see "My own checks").

## AI Mistakes & How Each Was Caught

1. **Biased first NYC 311 download sample (`15 / 365` days)**
   - *What went wrong:* Initial `project_b/download.py` ordered each month by `created_date ASC` and took the first `4,167` rows, capturing only the first 1–2 days of each month (`15 / 365` distinct days).
   - *How caught:* Claude pointed out that taking the earliest rows of each month would cover only the first days. I added a day-coverage check, which showed 15 of 365 days, then switched to evenly spaced blocks (244 of 365 days, 49,920 rows).

2. **`caller_name` regex causing `2,381` false PII matches (`0` of `10` read)**
   - *What went wrong:* `CALLER_NAME_RE` matched phrases like `"reported by another tenant"` case-insensitively inside standard HPD/DEP resolution templates (`2,381` hits), alongside `1,619` agency phone hits.
   - *How caught:* Exporting `30` random flagged rows with masked snippets (`baseline_review_samples.md`) and manually reviewing initial rows (`results/manual_review.md`, small sample sizes of `10` to `22` rows) found **`0` of `10` read** for PII, **`0` of `15` read** for status contradictions, and **`0` of `22` read (`1` unverifiable)** for ZIPs (with near duplicates `15` read, not scored, and rare combinations `15` read, `0` errors — valid but uncommon). Removing `CALLER_NAME_RE` and filtering repeating agency contacts cut PII flags from `2,460` → **`23`** rows (`ZIP` `22` → **`0`**, `status` `1,113` → **`100`**).

3. **Near-duplicates chaining past `600s`**
   - *What went wrong:* `profile.py` checked `(dt - cluster[-1][0]) <= 600s` instead of anchoring to `cluster[0][0]`, allowing chains of 9-minute gaps to accumulate far beyond 10 minutes (`gap > 600s`).
   - *How caught:* Claude noticed gaps of 622 s and 3122 s in the sample I pasted, above the 600 s limit. Antigravity found the cause (comparing with the previous row instead of the first row of the group), fixed it (max gap 598 s, count 2,762 → 2,663) and added a regression test.

4. **`generated_v1.py` HRA subtraction bug (`33` silent failures)**
   - *What went wrong:* Gemini-compiled `generated_v1.py` subtracted `hra_taxable` instead of `hra_exempt` from `gross_salary` under the old regime (`lines 100, 114`), alongside allowing `80CCD(1B)` in the new regime (`9` cases) and misspelling `"kolcutta"` (`1` case). Interestingly, the FY 2025–26 recompile (`generated_fy2025_26_v1.py`) repeated the **exact same HRA bug** (`33` cases).
   - *How caught:* The 5 anchor cases passed, so only the edge-case tests (`cases.csv`, `D1`) caught it: `229/269` and `0/1` `D1` caught all `41` failures immediately (`229/269` + `0/1` `D1`), which were grouped by root cause and fixed cleanly in `reviewed_v2.py` (`275/275`).

5. **Wrong Section 87A rebate figure on the official source page (`Rs. 7,00,000` vs `Rs. 12,00,000`)**
   - *What went wrong:* In `project_a/rules/source_tax_rates_page.txt` (copied from the Income Tax Department portal), note `(b)` for AY 2026–27 erroneously repeated `Rs. 7,00,000` instead of `Rs. 12,00,000` (while stating the `Rs. 60,000` rebate).
   - *How caught:* Claude noticed the page showed a 60,000 rebate next to a 7,00,000 limit; the Finance Act figure is 12,00,000. I corrected my copy and logged it in CHANGELOG_TASK5.md. The anchor tests did not catch this, because the engine used its own YAML, not the page text.

6. **Test generator used the wrong marginal relief boundary**
   - *What went wrong:* The generator treated 727,780 as the end of new-regime marginal relief for FY 2024-25.
   - *How caught:* Claude pointed out the correct figure is about 722,222. I then added three cases around it.

7. **Parser fix broke another case**
   - *What went wrong:* Adding a salary-source count fixed P42, but P35 ("salary 1 lakh") started calculating instead of asking.
   - *How caught:* Rerunning all 52 cases showed the regression. A general salary-period field fixed it.

8. **Reported numbers that were not saved**
   - *What went wrong:* Some figures in the reports existed only in old logs.
   - *How caught:* A cross-file number audit listed them. I made results append-only and removed unsupported numbers.

## My Own Checks

- Checked tax results on the official Income Tax Department
  calculator: [30] cases, all
  FY 2024-25. The calculator takes net taxable income, so these
  checks cover slabs, rebate, surcharge and cess, not deductions.
  FY 2025-26 anchor values were worked out by hand, not checked there.
- Copied the law text from the Income Tax Department's pages myself.
- Read flagged rows from the baseline sample: PII 10, status 15,
  ZIP 22 (1 unverifiable); looked up the full text for the PII and
  status rows. Near duplicates were not scored: the table did not
  show enough to decide.
- Ran the full pipeline from a clean environment.
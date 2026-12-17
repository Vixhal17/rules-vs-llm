# Project B — NYC 311 Data Quality Auditing: Final Results (`RESULTS_B.md`)

**Dataset:** `nyc311_2023_sampled.csv` (`49,920` raw rows across `244 / 365` distinct days; `4,160` rows/month across all 12 months of 2023; SHA-256 `96c62a518c9728be3110f1cc86d04d517f54eed325c81522263a10337a3ed44c`).  
**Model tested:** `gemini-3.5-flash-lite` (`temperature=0`, JSON mode). Paid-rate estimates use `$0.30/1M` input and `$2.50/1M` output tokens.

---

## 1. Real Problems Found in the Raw Data (`49,920` rows)

Manual review of `30` random flagged rows (`baseline_review_samples.md`) exposed high false-positive rates in the baseline rules (**PII `0/30`**, **status `0/30`**, **ZIP `0/22`**). Refining the rules (without altering raw data) produced the true counts:

| Category | Baseline Rules (Reviewed Precision) | Refined Rules | Why Refined Changed |
| --- | --- | ---: | --- |
| **Missing / placeholder values** | `location_type` `5,650` (`11.32%`), `city` `2,568` (`5.14%`), `street_name` `1,868` (`3.74%`), `incident_address` `1,865` (`3.74%`), `descriptor` `1,459` (`2.92%`) | Same | Unchanged |
| **Exact duplicates** | `0` (`0` duplicate `unique_key`s) | `0` | Unchanged |
| **Near duplicate candidates** | `2,762` (`2,018` groups) | **`2,663`** (`2,052` groups, `max_gap=598s`) | Anchored to `cluster[0][0]` (`<= 600s`); fixed >600s chaining bug |
| **Closed before created** | `24` | `24` | Unchanged |
| **ZIP not matching borough** | `22` *(reviewed precision **`0/22`**)* | **`0`** | Allowed Manhattan `10463` (Marble Hill) & Bronx `11370` (Rikers Island) |
| **Rare `type`/`descriptor` combos** | `697` (`<= 5x`, not errors) | `697` | Informational only (not flagged as errors) |
| **Status contradicting resolution** | `1,113` *(reviewed precision **`0/30`**)* | **`100`** | Excluded Closed duplicates noting `"original/existing complaint/request still open"` |
| **PII in text fields** | `2,460` *(reviewed precision **`0/30`**)* | **`23`** | Removed noisy `caller_name` regex (`2,381` hits); excluded `5` agency phones (`1,619` hits) & `2` agency emails (`74` hits) |

---

## 2. Per-Problem Detector Comparison (Saved Results Only)

### Sample Sizes & Clean-Batch Note
- **Split:** `clean.py` removed `2,805` flagged rows from `49,920`, leaving `47,115` clean rows split into `23` dev batches (`1,000` rows each) and `24` test batches (`1,000` rows each). **Important:** the clean test batches were filtered using the **same profile rules being tested**.
- **Rules & Statistics (`detectors.csv`):** `10` clean + `10` injected test batches per problem (`2%` injection rate, fixed seeds; column problems affect the whole column). Cost = `$0.00`.
- **LLM Batch (`llm_batch.csv`):** `5` clean + `5` injected test batches per problem (`50` random rows + summaries per call).
- **LLM Row (`llm_row.csv`):** `40` shuffled rows per problem (`20` damaged + `20` clean, 1 call each; tested only on `type_descriptor_mismatch`, `status_resolution_contradiction`, `fake_pii`).
- **Pipeline (`pipeline.csv`):** `10` clean + `10` injected test batches per problem (`2%` rate); failed LLM calls counted as `unknown` and rerun once (`unknown_batches=0`, `clean_unknown_batches=0`, `267` unique pairs cached).

| Problem Type | Rules (`det / fa / rps / $`) | Stat (`det / fa / rps / $`) | LLM Batch (`det / fa / rps / $`) | LLM Row (`rec / fa / rps / $`) | Pipeline (`det / fa / rps / $`) |
| --- | --- | --- | --- | --- | --- |
| `renamed_or_dropped_column` | `1.00 / 0.00 / 1040.5 / $0` | `1.00 / 0.00 / 3807.6 / $0` | `0.00 / 0.00 / 494.1 / $4.69` | `not tested` | `1.00 / 0.00 / 878.3 / $0.00` |
| `numbers_as_strings` | `1.00 / 0.00 / 691.4 / $0` | `1.00 / 0.00 / 2202.5 / $0` | `0.40 / 0.00 / 439.2 / $5.02` | `not tested` | `1.00 / 0.00 / 487.4 / $0.00` |
| `date_format_switch` | `1.00 / 0.00 / 700.2 / $0` | `1.00 / 0.00 / 2009.7 / $0` | `0.40 / 0.00 / 402.7 / $4.86` | `not tested` | `1.00 / 0.00 / 539.7 / $0.00` |
| `lat_lon_swapped` | `1.00 / 0.00 / 681.2 / $0` | `1.00 / 0.00 / 1974.0 / $0` | `0.80 / 0.00 / 416.0 / $4.87` | `not tested` | `1.00 / 0.00 / 484.7 / $0.00` |
| `exact_duplicates` | `1.00 / 0.00 / 790.8 / $0` | `0.00 / 0.00 / 2096.5 / $0` | `0.20 / 0.00 / 456.4 / $4.68` | `not tested` | `1.00 / 0.00 / 473.4 / $0.00` |
| `near_duplicates` | `1.00 / 0.00 / 751.5 / $0` | `0.00 / 0.00 / 1883.4 / $0` | `0.00 / 0.00 / 438.7 / $4.73` | `not tested` | `1.00 / 0.00 / 452.5 / $0.00` |
| `null_spike_one_agency` | `0.20 / 0.20 / 670.4 / $0` | `0.40 / 0.40 / 2039.8 / $0` | `0.00 / 0.00 / 430.6 / $4.77` | `not tested` | `0.50 / 0.50 / 483.3 / $0.00` |
| `closed_before_created` | `1.00 / 0.00 / 683.1 / $0` | `0.00 / 0.00 / 1837.9 / $0` | `0.60 / 0.20 / 449.9 / $4.84` | `not tested` | `1.00 / 0.00 / 497.1 / $0.00` |
| `zip_borough_mismatch` | `1.00 / 0.00 / 829.6 / $0` | `1.00 / 0.20 / 1727.1 / $0` | `0.00 / 0.00 / 449.5 / $4.81` | `not tested` | `1.00 / 0.00 / 522.9 / $0.00` |
| `type_descriptor_mismatch` | `0.00 / 0.00 / 815.0 / $0` | `1.00 / 1.00 / 1911.2 / $0` | `0.00 / 0.00 / 459.8 / $4.77` | `0.800 / 0.000 / 13.46 / $47.47` | `1.00 / 0.80 / 469.8 / $2.18` |
| `status_resolution_contradiction` | `1.00 / 0.00 / 722.0 / $0` | `0.00 / 0.00 / 1923.3 / $0` | `0.20 / 0.00 / 427.5 / $4.77` | `1.000 / 0.000 / 13.56 / $62.06` | `1.00 / 0.00 / 456.8 / $0.00` |
| `fake_pii` | `1.00 / 0.90 / 715.2 / $0` | `0.00 / 0.00 / 1929.5 / $0` | `0.20 / 0.00 / 431.5 / $4.82` | `0.700 / 0.000 / 17.82 / $31.54` | `1.00 / 0.60 / 510.9 / $0.00` |

*(Pipeline row recall on non-column problems: `1.000` on 8 problems, `0.955` on `near_duplicates`, `0.868` on `type_descriptor_mismatch`, `0.000` on `null_spike_one_agency`. Standalone `evaluate.py` earlier measured rules at `1,136–1,731 rows/s`; during the full `run_all.py` run rules measured `670–1,041 rows/s`.)*

---

## 3. The Three Unsolved Problems

1. **`null_spike_one_agency` (`det=0.50`, `recall=0.000`, `fa=0.50`):** A `2%` null spike inside one agency sits within normal batch-to-batch null-rate variance across agencies, so per-batch z-score/SE thresholds cannot separate a 2% spike from natural noise without triggering 50% false alarms.
2. **`type_descriptor_mismatch` (`det=1.00`, `recall=0.868`, `fa=0.80`):** Even when sending only dev-unseen `(complaint_type, descriptor)` pairs to Gemini, `80%` of clean test batches still had at least one rare legitimate pair flagged as mismatched (`fa=0.80`), while `13.2%` of injected mismatched pairs were accepted as plausible.
3. **`fake_pii` (`det=1.00`, `recall=1.000`, `fa=0.60`):** Filtering against `batches_dev/` learned only `3` repeating agency phones (`>= 10` rows in dev), missing `2` agency numbers that crossed the `10`-row threshold only across the full 50k dataset — causing `0.60` false alarms on clean test batches.

---

## 4. Scale Design: `50M rows / day` & `120 customers` (Measured Rates Only)

### Capacity & Cost Math from Measured Numbers
- **Volume:** `50,000,000 rows / day` ≈ `578.7 rows / sec` sustained average across `86,400 s` (split across `120` customers).
- **Rules + stats layer (per-core):** Measured rules throughput on 1 core was **`1,136–1,731 rows/s`** (~`1,200–1,500 rows/s` typical in standalone evaluation, `670–1,041 rows/s` under full-suite run); statistical checks run at **`1,727–5,556 rows/s`**; combined pipeline without uncached LLM runs at **`452–878 rows/s`** (`$0.00` API cost).
  - At `1,200–1,500 rows/s` per core, sustained `578.7 rows/s` fits on **1 active CPU core** (or ~`2–5` cores to absorb `3–5x` daytime/batch peaks and the `~452–540 rows/s` combined pipeline rate).
- **If LLM row mode ran on every row:** Measured at **`13.46–17.82 rows/s`** (`$31.54–$62.06 / 1M` rows).
  - At `50M rows/day`, running row-mode LLM on every row would cost **`~$1,577–$3,103 / day`** (`~$47,310–$93,090 / month`) and require `~32–43` parallel LLM request streams continuously just to keep up with `578.7 rows/s`.
- **Hybrid pipeline architecture (recommended):**
  1. **Per-customer dev baselines:** Fit statistical baselines (schema, coord bounds, per-agency null rates, repeating agency contacts, valid lookup pairs) independently for each of the `120` customers so one customer's schema/contacts never leak into another's.
  2. **Deterministic + statistical screening on 100% of rows:** Runs inline at `$0` API cost (`363–688 rows/s` single-core in current Python; easily scaled horizontally per customer partition).
  3. **Targeted cached LLM only for unseen categorical pairs:** In `pipeline.py`, only `10` clean batches produced `10` unseen pairs (`0` unknown batches) and `type_descriptor_mismatch` cost `$2.18 / 1M` rows (`$109/day` if 100% of 50M rows hit that path, and trending near `$0` once each customer's valid pair cache warms up). Any transient LLM failure is marked `unknown` and queued for one retry rather than silently dropped.

### What Could Not Be Measured
- **Multi-customer concurrency (`120` customers):** Memory footprint, cache lock contention, and per-customer baseline drift across `120` distinct schemas were **not measured**.
- **Peak burst & multi-core scaling:** Only single-process local Python throughput on `1,000`-row CSV batches was measured (`10` batches per problem).
- **API rate-limit ceiling at 50M/day:** Free-tier `gemini-3.5-flash-lite` hit transient `503`s even during small runs; paid-tier RPM/TPM quotas under sustained burst load were **not measured**.
- **Cross-row duplicate detection at 50M/day:** Measured `exact_duplicates` and `near_duplicates` inside `1,000`-row batches only (`O(batch)` in memory); cross-batch / cross-day deduplication over 50M rows requires a partitioned rolling index whose latency/memory was **not measured**.

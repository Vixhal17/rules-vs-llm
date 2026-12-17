# Project B — NYC 311 Data Quality Auditing: Final Results (`RESULTS_B.md`)

**Dataset:** `nyc311_2023_sampled.csv` (`49,920` raw rows across `244 / 365` distinct days; `4,160` rows/month across all 12 months of 2023; SHA-256 `96c62a518c9728be3110f1cc86d04d517f54eed325c81522263a10337a3ed44c`).  
**Model tested:** `gemini-3.5-flash-lite` (`temperature=0`, JSON mode). Paid-rate estimates use `$0.30/1M` input and `$2.50/1M` output tokens.  
**Reproduced run ID:** `20261217_113617` (`project_b/results/detectors.csv`, `llm_batch.csv`, `llm_row.csv`, `pipeline.csv`, `pipeline_dev_stats.json`, `results/pytest_counts.json`).

---

## 1. Real Problems Found in the Raw Data (`49,920` rows)

Manual review of baseline samples (`baseline_review_samples.md`, recorded in `results/manual_review.md`) found: **PII `0` of `10` read** (`0/10`), **status `0` of `15` read** (`0/15`), **ZIP `0` of `22` read (`1` unverifiable — blank address)**, **near duplicates `15` read (not scored)**, and **rare combinations `15` read (`0` errors — valid but uncommon)**. Sample sizes are small (`10` to `22` rows), so these are rough precision estimates, not exact figures. Refining the rules (without altering raw data) produced the **refined counts (not yet manually reviewed)**.

**Confirmed real problems:** missing/placeholder values (across `13` of `18` columns) and **`24` `closed_before_created` rows**.

| Category | Baseline Rules (`baseline_profile.md`) | Manual Review (`results/manual_review.md`) | Refined Counts (`profile.md`, Not Yet Manually Reviewed) | Why Refined Changed |
| --- | --- | --- | ---: | --- |
| **Missing / placeholder values** *(confirmed)* | `location_type` `5,650` (`11.32%`), `city` `2,568` (`5.14%`), `street_name` `1,868` (`3.74%`), `incident_address` `1,865` (`3.74%`), `descriptor` `1,459` (`2.92%`) | — | Same | Unchanged |
| **Exact duplicates** | `0` (`0` duplicate `unique_key`s) | — | `0` | Unchanged |
| **Near duplicate candidates** | `2,762` (`2,018` groups) | `15` read (**not scored**) | **`2,663`** (`2,052` groups, `max_gap=598s`) | Anchored to `cluster[0][0]` (`<= 600s`); fixed >600s chaining bug |
| **Closed before created** *(confirmed)* | `24` | — | `24` | Unchanged |
| **ZIP not matching borough** | `22` | **`0` of `22` read (`1` unverifiable)** | **`0`** | Allowed Manhattan `10463` (Marble Hill) & Bronx `11370` (Rikers Island) |
| **Rare `type`/`descriptor` combos** | `697` (`<= 5x`, not errors) | `15` read (`0` errors — **valid but uncommon**) | `697` | Informational only (not flagged as errors) |
| **Status contradicting resolution** | `1,113` | **`0` of `15` read** | **`100`** | Excluded Closed duplicates noting `"original/existing complaint/request still open"` |
| **PII in text fields** | `2,460` | **`0` of `10` read** | **`23`** | Removed noisy `caller_name` regex (`2,381` hits); excluded `5` agency phones (`1,619` hits) & `2` agency emails (`74` hits) |

*(Small sample sizes of `10` to `22` rows per category in `results/manual_review.md` give rough precision estimates only.)*

---

## 2. Per-Problem Detector Comparison (`run_id=20261217_113617`)

### Sample Sizes & Clean-Batch Note
- **Split (`clean_summary.json`):** `clean.py` removed `2,805` flagged rows from `49,920`, leaving `47,115` clean rows split into `23` dev batches (`1,000` rows each) and `24` test batches (`1,000` rows each). **Important:** the clean test batches were filtered using the **same profile rules being tested**.
- **Rules (without dev-learned agency contacts) & Statistics (`detectors.csv`):** `10` clean + `10` injected test batches per problem (`2%` injection rate, fixed seeds; column problems affect the whole column). Cost = `$0.00`.
- **LLM Batch (`llm_batch.csv`):** `5` clean + `5` injected test batches per problem (`50` random rows + summaries per call). *Note: LLM batch `rows/s` and cost per `1M` rows count **rows covered** (`1,000` per batch), not **rows examined** (`50` per `1,000`).* *(An earlier LLM batch run hit a transient HTTP 503 on `fake_pii` before retrying cleanly in the reproducible run.)*
- **LLM Row (`llm_row.csv`):** `40` shuffled rows per problem (`20` damaged + `20` clean, 1 call each; tested only on `type_descriptor_mismatch`, `status_resolution_contradiction`, `fake_pii`).
- **Pipeline (`pipeline.csv`, includes dev-learned agency contacts, `pipeline_dev_stats.json`):** `10` clean + `10` injected test batches per problem (`2%` rate); `585` valid pairs, `3` agency phones, `1` agency email learned from dev; `10` clean unseen-pair LLM calls, `267` unique pairs cached; failed LLM calls counted as `unknown` and rerun once (`unknown_batches=0`, `clean_unknown_batches=0`).

| Problem Type | Rules (without dev-learned agency contacts) (`det / fa / rps / $`) | Stat (`det / fa / rps / $`) | LLM Batch (`det / fa / rps / $`) | LLM Row (`rec / fa / rps / $`) | Pipeline (includes dev-learned contacts) (`det / fa / rps / $`) |
| --- | --- | --- | --- | --- | --- |
| `renamed_or_dropped_column` | `1.00 / 0.00 / 1689.5 / $0` | `1.00 / 0.00 / 8477.3 / $0` | `0.00 / 0.00 / 494.1 / $4.69` | `not tested` | `1.00 / 0.00 / 1947.6 / $0.00` |
| `numbers_as_strings` | `1.00 / 0.00 / 1324.5 / $0` | `1.00 / 0.00 / 4749.7 / $0` | `0.40 / 0.00 / 439.2 / $5.02` | `not tested` | `1.00 / 0.00 / 1186.8 / $0.00` |
| `date_format_switch` | `1.00 / 0.00 / 854.5 / $0` | `1.00 / 0.00 / 5049.5 / $0` | `0.40 / 0.00 / 402.7 / $4.86` | `not tested` | `1.00 / 0.00 / 1264.8 / $0.00` |
| `lat_lon_swapped` | `1.00 / 0.00 / 615.9 / $0` | `1.00 / 0.00 / 4711.8 / $0` | `0.80 / 0.00 / 416.0 / $4.87` | `not tested` | `1.00 / 0.00 / 1243.5 / $0.00` |
| `exact_duplicates` | `1.00 / 0.00 / 686.9 / $0` | `0.00 / 0.00 / 4544.5 / $0` | `0.20 / 0.00 / 456.4 / $4.68` | `not tested` | `1.00 / 0.00 / 1105.1 / $0.00` |
| `near_duplicates` | `1.00 / 0.00 / 725.0 / $0` | `0.00 / 0.00 / 4616.0 / $0` | `0.00 / 0.00 / 438.7 / $4.73` | `not tested` | `1.00 / 0.00 / 1117.5 / $0.00` |
| `null_spike_one_agency` | `0.20 / 0.20 / 701.4 / $0` | `0.40 / 0.40 / 4569.0 / $0` | `0.00 / 0.00 / 430.6 / $4.77` | `not tested` | `0.50 / 0.50 / 1168.5 / $0.00` |
| `closed_before_created` | `1.00 / 0.00 / 714.3 / $0` | `0.00 / 0.00 / 5014.8 / $0` | `0.60 / 0.20 / 449.9 / $4.84` | `not tested` | `1.00 / 0.00 / 1166.0 / $0.00` |
| `zip_borough_mismatch` | `1.00 / 0.00 / 1058.7 / $0` | `1.00 / 0.20 / 5336.2 / $0` | `0.00 / 0.00 / 449.5 / $4.81` | `not tested` | `1.00 / 0.00 / 1103.7 / $0.00` |
| `type_descriptor_mismatch` | `0.00 / 0.00 / 687.4 / $0` | `1.00 / 1.00 / 4720.7 / $0` | `0.00 / 0.00 / 459.8 / $4.77` | `0.800 / 0.000 / 13.46 / $47.47` | `1.00 / 0.80 / 1090.9 / $2.18` |
| `status_resolution_contradiction` | `1.00 / 0.00 / 1040.6 / $0` | `0.00 / 0.00 / 4979.0 / $0` | `0.20 / 0.00 / 427.5 / $4.77` | `1.000 / 0.000 / 13.56 / $62.06` | `1.00 / 0.00 / 1099.0 / $0.00` |
| `fake_pii` | `1.00 / 0.90 / 1745.0 / $0` | `0.00 / 0.00 / 4652.4 / $0` | `0.20 / 0.00 / 431.5 / $4.82` | `0.700 / 0.000 / 17.82 / $31.54` | `1.00 / 0.60 / 1100.6 / $0.00` |

*(Pipeline row recall on non-column problems: `1.000` on 8 problems, `0.955` on `near_duplicates`, `0.868` on `type_descriptor_mismatch`, `0.000` on `null_spike_one_agency`.)*

### How Each Alert Explains Itself (Real Alert Output)
- **Rules (`rules.py`):** names the exact column, row count, and violated invariant — e.g. `"Found 20 row(s) with non-numeric strings in numeric column(s) latitude."` or `"Found 20 row(s) where closed_date is earlier than created_date."`
- **Statistical (`statistical.py`):** cites the dev-learned baseline vs batch observation — e.g. `"Batch is missing column(s) learned from dev batches: descriptor."` or `"Found 20 row(s) with complaint_type/descriptor pairs unseen in dev batches."`
- **LLM Batch / Row (`llm_review.py`):** lists `_row_id`s and a model-written summary — e.g. `"Sample row 995 contains synthetic phone and email PII in the resolution description field."`
- **Pipeline (`pipeline.py`):** passes through deterministic/statistical reasons for free checks, and for unseen pairs logs `"LLM flagged N unseen complaint_type/descriptor pair(s) as mismatched."` backed by per-pair verdicts like `"Hitting Power Lines is not a descriptor of Street Condition."`

---

## 3. The Three Unsolved Problems

1. **`null_spike_one_agency` (`det=0.50`, `recall=0.000`, `fa=0.50`):** A `2%` null spike inside one agency sits within normal batch-to-batch null-rate variance across agencies, so per-batch z-score/SE thresholds cannot separate a 2% spike from natural noise without triggering 50% false alarms.
2. **`type_descriptor_mismatch` (`det=1.00`, `recall=0.868`, `fa=0.80`):** Even when sending only dev-unseen `(complaint_type, descriptor)` pairs to Gemini, `80%` of clean test batches still had at least one rare legitimate pair flagged as mismatched (`fa=0.80`), while `13.2%` of injected mismatched pairs were accepted as plausible.
3. **`fake_pii` (`det=1.00`, `recall=1.000`, `fa=0.60`):** Only **`3` of `5` agency phones and `1` of `2` agency emails were learned from `batches_dev/`** (`pipeline_dev_stats.json` vs `profile.md`); the remaining `2` agency phones and `1` agency email crossed the `10`-row threshold only across the full `50k` dataset, causing `0.60` false alarms on clean test batches.

---

## 4. Scale Design: `50M rows / day` & `120 customers` *(derived from measured rates and a stated scenario)*

### Capacity & Cost Math (Derived from Measured Rates and a Stated Scenario)
- **Stated scenario:** `50,000,000 rows / day` ≈ `578.7 rows / sec` sustained average across `86,400 s` (split across `120` customers).
- **Measured per-core rates (`run_id=20261217_113617`):**
  - **Rules alone (`detectors.csv`):** **`615.9–1,745.0 rows/s`** across the 12 problems (`10` batches per problem).
  - **Statistical alone (`detectors.csv`):** **`4,544.5–8,477.3 rows/s`**.
  - **Combined `pipeline.py` (`pipeline.csv`):** **`1,090.9–1,947.6 rows/s`** (higher on `renamed_or_dropped_column` when a column is missing; `1,090.9–1,264.8 rows/s` across full row-checked batches). Even though `1,090.9 rows/s` exceeds `578.7 rows/s` sustained average on one core, **at least `2` active CPU cores** (plus burst capacity) are needed so daytime peaks above `578.7 rows/s` do not back up. *(Note: earlier `run_all.py` runs under heavier host CPU contention measured `452.5–878.3 rows/s`, which also requires at least `2` cores at `578.7 rows/s`.)*
- **If LLM row mode ran on every row:** Measured at **`13.46–17.82 rows/s`** (`$31.54–$62.06 / 1M` rows in `llm_row.csv`).
  - Derived for `50M rows/day`: running row-mode LLM on every row would cost **`~$1,577–$3,103 / day`** (`~$47,310–$93,090 / month`) and require `~32–43` parallel LLM request streams continuously to match `578.7 rows/s`.
- **Hybrid pipeline architecture (recommended):**
  1. Run rules + per-batch stats inline on 100% of rows (`>= 2` CPU cores, `$0.00` API cost).
  2. Call cached LLM **only** for unseen categorical pairs (`type_descriptor_mismatch` measured `$2.18 / 1M` rows in `pipeline.csv`, or `$109/day` if every day matched that rate — **expected, not measured**, to drop near `$0` once each customer's valid pair cache warms up).
  3. Route any failed LLM checks to `unknown` with one automatic retry instead of silently passing or raising false alarms.

### What Changes at `50M rows/day` and `120 customers`
- **Tenant isolation:** Separate `batches_dev/` baselines, agency contact lists, valid `(type, descriptor)` pair caches, and alert thresholds per customer (`120` isolated profiles) so one customer's vocabulary or contacts never poison another's.
- **Cross-batch state & deduplication:** `1,000`-row in-memory batch deduplication misses duplicates across batch boundaries; needs a partitioned rolling index (by customer + key + time window) for `exact_duplicates`, `near_duplicates`, and cross-day agency null rates.
- **Traffic skew & burst queueing:** A few large customers will drive peak hours well above `578.7 rows/s`, requiring horizontally sharded workers and an async queue with backpressure for the `unknown`-retry / LLM-verdict path.
- **Automated baseline refresh & feedback loop:** New customer codes, seasonal complaint types, and operator-confirmed false positives must update each customer's valid-pair cache and agency-contact allowlist automatically rather than staying static.

### What Could Not Be Measured
- **Multi-customer concurrency (`120` customers):** Memory footprint, cache lock contention, and per-customer baseline drift across `120` distinct schemas were **not measured**.
- **Peak burst & multi-core scaling:** Only single-process local Python throughput on `1,000`-row CSV batches was measured (`10` batches per problem).
- **API rate-limit ceiling at 50M/day:** Free-tier `gemini-3.5-flash-lite` hit transient `503`s on an earlier run; paid-tier RPM/TPM quotas under sustained burst load were **not measured**.
- **Cross-row duplicate detection at 50M/day:** Measured `exact_duplicates` and `near_duplicates` inside `1,000`-row batches only (`O(batch)` in memory); cross-batch / cross-day deduplication latency and memory over `50M rows/day` were **not measured**.

# NYC 311 (2023) Data Quality Profile (Refined Rules)

- **Source file:** `nyc311_2023_sampled.csv` (unmodified raw values)
- **Total rows:** `49,920`
- **Columns:** `18`
- **Baseline review template:** see `results/manual_review.md` (`baseline_profile.md` preserved as baseline)
- **Random review samples:** see `review_samples.md` (`seed=42`, up to `30` rows per category, PII masked)

## Monthly Distribution

| Month | Rows |
| --- | ---: |
| `2023-01` | `4,160` |
| `2023-02` | `4,160` |
| `2023-03` | `4,160` |
| `2023-04` | `4,160` |
| `2023-05` | `4,160` |
| `2023-06` | `4,160` |
| `2023-07` | `4,160` |
| `2023-08` | `4,160` |
| `2023-09` | `4,160` |
| `2023-10` | `4,160` |
| `2023-11` | `4,160` |
| `2023-12` | `4,160` |

## 1. Missing / Placeholder Values (`""`, `N/A`, `NULL`, `Unspecified`)

| Column | Count | % |
| --- | ---: | ---: |
| `location_type` | `5,650` | `11.32%` |
| `city` | `2,568` | `5.14%` |
| `street_name` | `1,868` | `3.74%` |
| `incident_address` | `1,865` | `3.74%` |
| `descriptor` | `1,459` | `2.92%` |
| `closed_date` | `876` | `1.75%` |
| `resolution_description` | `866` | `1.73%` |
| `latitude` | `737` | `1.48%` |
| `longitude` | `737` | `1.48%` |
| `incident_zip` | `583` | `1.17%` |
| `resolution_action_updated_date` | `361` | `0.72%` |
| `borough` | `148` | `0.30%` |
| `status` | `17` | `0.03%` |
| `unique_key` | `0` | `0.00%` |
| `created_date` | `0` | `0.00%` |
| `agency` | `0` | `0.00%` |
| `agency_name` | `0` | `0.00%` |
| `complaint_type` | `0` | `0.00%` |

**Examples (top columns with missing values):**
- unique_key=56415422 (location_type='')
- unique_key=56417527 (city='')
- unique_key=56409451 (street_name='')

## 2. Exact Duplicates

- **Count:** `0`
- **Duplicate `unique_key` rows:** `0`
- **Examples:** None found.

## 3. Near Duplicate Candidates (same type, descriptor, ZIP, normalized address, <= 600s from cluster anchor)

- **Count:** `2,663`
- **Groups:** `2,052` | **Max gap observed:** `598s`
- **Examples (up to 3):**
  - unique_key=56414067 | same_type_desc_zip_addr_within_600s (gap=36s from 56416825) | type=NOISE - STREET/SIDEWALK, desc=LOUD MUSIC/PARTY, zip=11232, addr=859 42 STREET
  - unique_key=56417235 | same_type_desc_zip_addr_within_600s (gap=0s from 56417105) | type=NOISE - RESIDENTIAL, desc=LOUD MUSIC/PARTY, zip=11229, addr=2071 HARING STREET
  - unique_key=56417140 | same_type_desc_zip_addr_within_600s (gap=18s from 56417105) | type=NOISE - RESIDENTIAL, desc=LOUD MUSIC/PARTY, zip=11229, addr=2071 HARING STREET

## 4. Closed Before Created (`closed_date < created_date`)

- **Count:** `24`
- **Examples (up to 3):**
  - unique_key=56619660 created=2023-01-25T14:58:00.000 closed=2022-08-01T14:58:00.000
  - unique_key=56770206 created=2023-02-10T10:05:00.000 closed=2023-02-09T10:04:00.000
  - unique_key=56776016 created=2023-02-10T10:06:00.000 closed=2023-02-09T10:05:00.000

## 5. ZIP Not Matching Borough (allowing Manhattan 10463 Marble Hill & Bronx 11370 Rikers Island)

- **Count:** `0`
- **Examples:** None found.

## 6. Rare Combinations (complaint_type / descriptor seen <= 5x — not errors)

- **Count:** `697`
- **Examples (up to 3):**
  - unique_key=56441457 | rare_combo_count<=5 (seen 5x) | type='Street Sign - Dangling', descriptor='One Way', agency=DOT
  - unique_key=56444708 | rare_combo_count<=5 (seen 4x) | type='Hazardous Materials', descriptor='Oil Spill On Street, Small (HQS)', agency=DEP
  - unique_key=56442931 | rare_combo_count<=5 (seen 5x) | type='Street Sign - Missing', descriptor='Bus Stop', agency=DOT

## 7. Status Contradicting Resolution Text (excluding 'original/existing complaint/request still open')

- **Count:** `100`
- **Examples (up to 3):**
  - unique_key=56526186 | status=Closed but resolution mentions 'pending' (no closed keyword) | The condition you reported was investigated.  The results are pending.   If you need more information, you may call [PHONE].
  - unique_key=56584298 | status=Closed but resolution mentions 'open' (no closed keyword) | The Department of Sanitation found an open service request already exists for the same location.
  - unique_key=56583781 | status=Closed but resolution mentions 'open' (no closed keyword) | The Department of Sanitation found an open service request already exists for the same location.

## 8. Personal Data (PII) in Text Fields (phone/email/SSN only; agency contacts excluded)

- **Flagged rows:** `23`
- **Excluded repeating agency phones:** `5` distinct (`>= 10` rows), `1,619` hits ignored
- **Excluded repeating agency emails:** `2` distinct (`>= 10` rows), `74` hits ignored

| Column | Pattern | Rows Matched |
| --- | --- | ---: |
| `resolution_description` | `phone` | `23` |

**Examples (up to 3):**
- unique_key=56526186 | resolution_description:phone | resolution_description: The condition you reported was investigated.  The results are pending.   If you need more information, you may call [PHONE].
- unique_key=57066881 | resolution_description:phone | resolution_description: The Department of Sanitation (DSNY) found an open Service Request already exists for the same location.   DSNY's system can't accept more than one complaint per address at a time. 
- unique_key=57163843 | resolution_description:phone | resolution_description: HPD attempted to conduct an inspection in response to this complaint, but was unable to complete the inspection. Please submit a new service request with 311 if the condition still

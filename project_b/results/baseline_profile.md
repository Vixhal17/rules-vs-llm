# NYC 311 (2023) Data Quality Profile

- **Source file:** `nyc311_2023_sampled.csv` (unmodified raw values)
- **Total rows:** `49,920`
- **Columns:** `18`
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

## 3. Near Duplicates (same type, descriptor, ZIP, normalized address, within 10 minutes)

- **Count:** `2,762`
- **Groups with 2+ records within 10 minutes:** `2,018`
- **Examples (up to 3):**
  - unique_key=56414067 | same_type_desc_zip_addr_within_10min (gap=36s from 56416825) | type=NOISE - STREET/SIDEWALK, desc=LOUD MUSIC/PARTY, zip=11232, addr=859 42 STREET
  - unique_key=56417235 | same_type_desc_zip_addr_within_10min (gap=0s from 56417105) | type=NOISE - RESIDENTIAL, desc=LOUD MUSIC/PARTY, zip=11229, addr=2071 HARING STREET
  - unique_key=56417140 | same_type_desc_zip_addr_within_10min (gap=18s from 56417105) | type=NOISE - RESIDENTIAL, desc=LOUD MUSIC/PARTY, zip=11229, addr=2071 HARING STREET

## 4. Closed Before Created (`closed_date < created_date`)

- **Count:** `24`
- **Examples (up to 3):**
  - unique_key=56619660 created=2023-01-25T14:58:00.000 closed=2022-08-01T14:58:00.000
  - unique_key=56770206 created=2023-02-10T10:05:00.000 closed=2023-02-09T10:04:00.000
  - unique_key=56776016 created=2023-02-10T10:06:00.000 closed=2023-02-09T10:05:00.000

## 5. ZIP Not Matching Borough

- **Count:** `22`
- **Examples (up to 3):**
  - unique_key=56525088 | borough=MANHATTAN, zip=10463, type=HEAT/HOT WATER, addr=150 WEST  225 STREET
  - unique_key=56720752 | borough=MANHATTAN, zip=10463, type=HEAT/HOT WATER, addr=11 JACOBUS PLACE
  - unique_key=56791903 | borough=MANHATTAN, zip=10463, type=HEAT/HOT WATER, addr=1 JACOBUS PLACE

## 6. Rare Combinations (complaint_type / descriptor seen <= 5x — not errors)

- **Count:** `697`
- **Examples (up to 3):**
  - unique_key=56441457 | rare_combo_count<=5 (seen 5x) | type='Street Sign - Dangling', descriptor='One Way', agency=DOT
  - unique_key=56444708 | rare_combo_count<=5 (seen 4x) | type='Hazardous Materials', descriptor='Oil Spill On Street, Small (HQS)', agency=DEP
  - unique_key=56442931 | rare_combo_count<=5 (seen 5x) | type='Street Sign - Missing', descriptor='Bus Stop', agency=DOT

## 7. Status Contradicting Resolution Text

- **Count:** `1,113`
- **Examples (up to 3):**
  - unique_key=56417406 | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA
  - unique_key=56419100 | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA
  - unique_key=56419991 | status=Closed but resolution mentions 'open' (no closed keyword) | The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA

## 8. Personal Data (PII) in Text Fields (masked; agency phone numbers excluded)

- **Flagged rows:** `2,460`
- **Excluded repeating agency phones:** `5` distinct numbers (threshold `>= 10` rows), `1,619` field occurrences ignored

| Column | Pattern | Rows Matched |
| --- | --- | ---: |
| `resolution_description` | `caller_name` | `2,381` |
| `resolution_description` | `email` | `74` |
| `resolution_description` | `phone` | `23` |

**Examples (up to 3):**
- unique_key=56417406 | resolution_description:caller_name | resolution_description: The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA
- unique_key=56419100 | resolution_description:caller_name | resolution_description: The complaint you filed is a duplicate of a condition already reported by [NAME] for a building-wide condition. The original complaint is still open. HPD may attempt to contact [NA
- unique_key=56414079 | resolution_description:caller_name | resolution_description: Your request can not be processed at this time because of insufficient contact [NAME]. Please create a new Service Request on NYC.gov and provide more detailed contact [NAME].

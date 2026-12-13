# Compiled Rules Review Log (`FY 2024-25` / `AY 2025-26`)

## Compile Attempts

1. **Attempt 1 (failed)** — Asked Gemini (`gemini-3.5-flash-lite`) for `{"code": "<complete Python module source>"}` with `responseMimeType: "application/json"` only.
   - Error: `json.decoder.JSONDecodeError: Invalid control character at: line 2 column 55 (char 56)` (Gemini emitted unescaped raw newlines inside the JSON string).
2. **Attempt 2 (failed)** — Changed prompt to request `{"code_lines": ["<line 1>", ...]}`.
   - Error: `json.decoder.JSONDecodeError: Expecting value: line 3 column 5 (char 24)` (invalid JSON array output).
3. **Attempt 3 (succeeded)** — Added optional `response_schema` parameter to `project_a/llm/client.py` enforcing `{"type": "OBJECT", "properties": {"code": {"type": "STRING"}}, "required": ["code"]}`.
   - Output saved unchanged as `project_a/compiled/generated_v1.py` (`9433` chars).

## Baseline Test Results on `generated_v1.py` (unchanged)

- Anchor (`A1`–`A5`): **5/5 passed**
- `D1`: **0/1 passed** (`exp=(130000, 61880)`, `got=(119600, 111800)`)
- `cases.csv` (269 cases): **229/269 passed** (40 failed)
- Total failures: **41** (`40` in `cases.csv` + `D1`, with `D1` hit by both Cause 1 and Cause 2)

## Failure Root Causes (Grouped)

| # | Root Cause | Failing Case Count | Faulty Lines in `generated_v1.py` | Affected Cases |
| --- | --- | ---: | --- | --- |
| 1 | Subtracted `hra_taxable` instead of `hra_exempt` from `gross_salary` in the old regime (violates Section 10(13A)) | **33** | Lines `100`, `114` | `C229`–`C260` (32), `D1` (1) |
| 2 | Allowed `section_80ccd_1b` deduction in the new regime (only Section `80CCD(2)` employer contribution is allowed under Section 115BAC) | **9** | Lines `163`–`164` | `C170`–`C173` (4), `C175`–`C178` (4), `D1` (1) |
| 3 | Typo `"kolcutta"` instead of `"kolkata"` in metro city list (missed 50% metro limit under Rule 2A(c)) | **1** | Line `13` | `C239` (1, also affected by Cause 1) |

*(Note: Cause 1 + Cause 2 overlap on `D1`; Cause 1 + Cause 3 overlap on `C239`. Unique failing cases = 41.)*

## Minimal Fixes Applied in `reviewed_v2.py`

1. **Line `13`**: `"kolcutta"` → `"kolkata"` (Rule 2A(c), Income-tax Rules, 1962).
2. **Lines `100`, `114`**: Removed `hra_taxable` subtraction and changed `net_salary_old = gross_salary - std_ded_old - hra_taxable` → `net_salary_old = gross_salary - std_ded_old - hra_exempt` (Section 10(13A), Income-tax Act, 1961).
3. **Lines `163`–`164`**: Changed `deductions_new = sec_80ccd_1b` → `deductions_new = 0.0` (Section 115BAC(1A) / (2), Income-tax Act, 1961 — `80CCD(1B)` is disallowed in the new regime).

## Non-Failing Observations (Left Unchanged)

- **Line `88`**: `inputs.get(' hra_received', inputs.get('hra_received', 0.0))` has a harmless fallback key with a leading space.
- **Line `175`**: `total_income_new <= 727770` uses a slightly high upper guard (the true FY 2024–25 crossover is `722222.22`), but the inner check `if tax_before_rebate_new > excess_income` already prevents relief above `722222`.

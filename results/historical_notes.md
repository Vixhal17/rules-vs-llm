# Historical Notes

> **Notice:** The excerpt below is **from an unsaved log; not reproducible by `run_all.py`**. Before `project_a/eval/results_parser.csv` tracked a `run` column, Run 1 was overwritten on disk by Run 2 (`v2_salary_source_count`).

## Project A — NL Parser Run 1 (Baseline, Before `salary_source_count`)

Source: `task-265.log` (recorded prior to adding `salary_source_count` and `salary_period` to `project_a/parser/parse.py`)

```text
P01–P28: PASS (exp=calculate, got=calculate)
P29–P41: PASS (exp=ask, got=ask)
P42: FAIL (exp=ask, got=calculate) | 1818.54ms | CALCULATED WHEN SHOULD ASK (new=215800, old=351000)
P43–P51: PASS (exp=ask, got=ask)
P52: PASS (exp=calculate, got=calculate)

=== SUMMARY (52 rows) ===
  calculate: 29/29 passed
  ask:       22/23 passed
  total:     51/52 passed
  calculated when should have asked: 1
    - P42 (two salaries ambiguous): CALCULATED WHEN SHOULD ASK (new=215800, old=351000)
```

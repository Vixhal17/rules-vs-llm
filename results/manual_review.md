# Manual Review Log

**Date:** `2026-12-17`  
**Reviewer:** *(fill in)*  
**Sample files reviewed:**
- Baseline samples: `project_b/results/baseline_review_samples.md` (`seed=42`, up to `30` rows per category)
- Refined samples: `project_b/results/review_samples.md` (`seed=42`, up to `30` rows per category)

Fill in the reviewed precision counts (`true positives / sample size`) after reading the sampled rows:

## Baseline Rules Precision (`project_b/results/baseline_review_samples.md`)

| Category | Sample Reviewed | True Positives | Reviewed Precision | Notes |
| --- | ---: | ---: | --- | --- |
| PII in text fields (`2,460` flagged) | `30` | | | |
| Status contradicting resolution (`1,113` flagged) | `30` | | | |
| ZIP not matching borough (`22` flagged) | `22` | | | |
| Near duplicates (`2,762` flagged) | `30` | | | |
| Rare combinations (`697` flagged) | `30` | | | |

## Refined Rules Precision (`project_b/results/review_samples.md`)

| Category | Sample Reviewed | True Positives | Reviewed Precision | Notes |
| --- | ---: | ---: | --- | --- |
| PII in text fields (`23` flagged) | `23` | | | |
| Status contradicting resolution (`100` flagged) | `30` | | | |
| Near duplicate candidates (`2,663` flagged) | `30` | | | |
| Rare combinations (`697` flagged) | `30` | | | |

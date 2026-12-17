# Manual review (done by me, 2026-12-17)

I read the first rows of each baseline category in
baseline_review_samples.md, and looked up the full text in the data.

| Category | Rows read | Real problems | Notes |
|---|---|---|---|
| PII (caller_name etc.) | 10 | 0 | Standard HPD/DEP wording such as "reported by another tenant" |
| Status contradiction | 15 | 0 | Closed duplicates saying the ORIGINAL complaint is open; one DSNY closure |
| ZIP/borough | 22 | 0 (1 unverifiable) | 10463 addresses are Marble Hill, Manhattan. One address is Rikers Island. One blank |
| Near duplicates | 15 | not scored | The table doesn't show apartment or caller. Gaps of 0 to 90 s at one address look like double submissions; building-wide complaints may be different tenants |
| Rare combinations | 15 | 0 errors | Valid but uncommon pairs; these explain the type/descriptor false alarms |

Samples are small (10 to 22 rows), so these are rough precision
estimates, not exact figures.
from __future__ import annotations

from datetime import datetime, timedelta

from project_b.profile import find_near_duplicate_candidates


def test_near_duplicates_do_not_chain_past_600s() -> None:
    t0 = datetime(2023, 6, 1, 10, 0, 0)
    # 4 records spaced 9 minutes (540s) apart: old chaining bug grouped all 4 (max gap 1620s!)
    items = [
        (t0 + timedelta(seconds=540 * i), {"unique_key": f"K{i}"})
        for i in range(4)
    ]
    buckets = {("NOISE", "LOUD", "10001", "1 MAIN ST"): items}
    flagged, groups = find_near_duplicate_candidates(buckets, window_seconds=600)

    assert groups == 2  # (K0, K1) and (K2, K3)
    assert len(flagged) == 2
    for row in flagged:
        assert int(row["gap_seconds"]) <= 600

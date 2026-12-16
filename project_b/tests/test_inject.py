from __future__ import annotations

import pandas as pd
import pytest

from project_b.inject import PROBLEM_TYPES, inject


def _sample_df() -> pd.DataFrame:
    rows = []
    pairs = [
        ("HEAT/HOT WATER", "ENTIRE BUILDING", "MANHATTAN", "10001", "HPD", "Closed", "Heat restored."),
        ("NOISE - RESIDENTIAL", "Loud Music/Party", "BROOKLYN", "11201", "NYPD", "Open", "Officer dispatched."),
        ("ILLEGAL PARKING", "Blocked Hydrant", "QUEENS", "11354", "NYPD", "Closed", "Summons issued."),
        ("PLUMBING", "WATER LEAK", "BRONX", "10451", "HPD", "Closed", "Repair completed."),
        ("Rodent", "Rat Sighting", "STATEN ISLAND", "10301", "DOHMH", "Open", "Inspection pending."),
    ]
    for i in range(20):
        ct, desc, boro, z, agency, st, res = pairs[i % len(pairs)]
        rows.append(
            {
                "unique_key": str(100000 + i),
                "created_date": f"2023-06-{(i % 20) + 1:02d}T10:{i:02d}:00.000",
                "closed_date": f"2023-06-{(i % 20) + 1:02d}T12:{i:02d}:00.000",
                "agency": agency,
                "complaint_type": ct,
                "descriptor": desc,
                "incident_zip": z,
                "borough": boro,
                "status": st,
                "resolution_description": res,
                "latitude": 40.70 + i * 0.001,
                "longitude": -74.00 + i * 0.001,
            }
        )
    return pd.DataFrame(rows)


@pytest.mark.parametrize("problem_type", PROBLEM_TYPES)
def test_inject_type(problem_type: str) -> None:
    df = _sample_df()
    snapshot = df.copy(deep=True)
    damaged, manifest = inject(df, problem_type=problem_type, rate=0.25, seed=7)

    # Never modify input
    pd.testing.assert_frame_equal(df, snapshot)

    assert manifest["problem_type"] == problem_type
    assert manifest["changed_columns"]
    if problem_type == "renamed_or_dropped_column":
        assert list(damaged.columns) != list(df.columns)
    elif problem_type in ("exact_duplicates", "near_duplicates"):
        assert len(damaged) == len(df) + len(manifest["changed_rows"])
        assert len(manifest["changed_rows"]) >= 1
    else:
        assert len(manifest["changed_rows"]) >= 1
        col = manifest["changed_columns"][0]
        changed_any = False
        for idx in manifest["changed_rows"]:
            old_v = df.at[idx, col]
            new_v = damaged.at[idx, col]
            assert str(old_v) != str(new_v) or (pd.isna(new_v) and pd.notna(old_v))
            changed_any = True
        assert changed_any

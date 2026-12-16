from __future__ import annotations

import random
from datetime import datetime, timedelta
from typing import Any

import numpy as np
import pandas as pd

PROBLEM_TYPES = (
    "renamed_or_dropped_column",
    "numbers_as_strings",
    "date_format_switch",
    "lat_lon_swapped",
    "exact_duplicates",
    "near_duplicates",
    "null_spike_one_agency",
    "closed_before_created",
    "zip_borough_mismatch",
    "type_descriptor_mismatch",
    "status_resolution_contradiction",
    "fake_pii",
)

# Representative non-exception ZIPs per borough for guaranteed mismatch injection
BOROUGH_SAMPLE_ZIPS = {
    "MANHATTAN": "10001",
    "BRONX": "10451",
    "BROOKLYN": "11201",
    "QUEENS": "11354",
    "STATEN ISLAND": "10301",
}


def _parse_dt(val: Any) -> datetime | None:
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return None
    s = str(val).strip()
    if not s:
        return None
    for fmt in ("%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S", "%m/%d/%Y %H:%M:%S"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def _select_indices(candidates: list[Any], rate: float, rng: random.Random) -> list[Any]:
    if not candidates or rate <= 0:
        return []
    k = max(1, int(round(len(candidates) * min(rate, 1.0))))
    k = min(k, len(candidates))
    return sorted(rng.sample(candidates, k))


def inject(
    df: pd.DataFrame,
    problem_type: str,
    rate: float,
    seed: int = 42,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Return a damaged copy of df and a manifest listing exact changed rows/columns. Never modifies df."""
    if problem_type not in PROBLEM_TYPES:
        raise ValueError(f"Unknown problem_type {problem_type!r}. Supported: {PROBLEM_TYPES}")
    if not (0.0 <= rate <= 1.0):
        raise ValueError(f"rate must be between 0.0 and 1.0 (got {rate})")

    rng = random.Random(seed)
    out = df.copy(deep=True)
    changed_rows: list[Any] = []
    changed_columns: list[str] = []
    details: dict[str, Any] = {}

    if problem_type == "renamed_or_dropped_column":
        target_col = "descriptor" if "descriptor" in out.columns else str(out.columns[-1])
        action = rng.choice(["rename", "drop"])
        if action == "rename":
            new_name = f"{target_col}_v2"
            out = out.rename(columns={target_col: new_name})
            details = {"action": "rename", "from": target_col, "to": new_name}
        else:
            out = out.drop(columns=[target_col])
            details = {"action": "drop", "column": target_col}
        changed_columns = [target_col]

    elif problem_type == "numbers_as_strings":
        col = "latitude" if "latitude" in out.columns else "unique_key"
        candidates = [idx for idx in out.index if pd.notna(out.at[idx, col]) and str(out.at[idx, col]).strip() != ""]
        picked = _select_indices(candidates, rate, rng)
        out[col] = out[col].astype(object)
        for idx in picked:
            old_val = out.at[idx, col]
            new_val = f"'{old_val} deg'" if col == "latitude" else f"{int(float(old_val)):,}"
            if new_val == str(old_val):
                new_val = f" {old_val}"
            out.at[idx, col] = new_val
        changed_rows = picked
        changed_columns = [col]

    elif problem_type == "date_format_switch":
        col = "created_date"
        candidates = [idx for idx in out.index if _parse_dt(out.at[idx, col]) is not None]
        if candidates and rate > 0:
            n_switch = max(1, int(round(len(candidates) * min(rate, 1.0))))
            picked = candidates[-n_switch:]
            for idx in picked:
                dt = _parse_dt(out.at[idx, col])
                assert dt is not None
                out.at[idx, col] = dt.strftime("%m/%d/%Y %H:%M:%S")
            changed_rows = picked
            changed_columns = [col]
            details = {"new_format": "%m/%d/%Y %H:%M:%S", "switch_start_index": picked[0]}

    elif problem_type == "lat_lon_swapped":
        candidates = [
            idx
            for idx in out.index
            if pd.notna(out.at[idx, "latitude"])
            and pd.notna(out.at[idx, "longitude"])
            and str(out.at[idx, "latitude"]).strip() != ""
            and str(out.at[idx, "longitude"]).strip() != ""
            and str(out.at[idx, "latitude"]) != str(out.at[idx, "longitude"])
        ]
        picked = _select_indices(candidates, rate, rng)
        for idx in picked:
            lat, lon = out.at[idx, "latitude"], out.at[idx, "longitude"]
            out.at[idx, "latitude"] = lon
            out.at[idx, "longitude"] = lat
        changed_rows = picked
        changed_columns = ["latitude", "longitude"]

    elif problem_type == "exact_duplicates":
        picked = _select_indices(list(out.index), rate, rng)
        if picked:
            dup_df = out.loc[picked].copy(deep=True)
            start_idx = int(out.index.max()) + 1 if pd.api.types.is_integer_dtype(out.index) else len(out)
            dup_df.index = range(start_idx, start_idx + len(dup_df))
            out = pd.concat([out, dup_df])
            changed_rows = list(dup_df.index)
            changed_columns = list(out.columns)
            details = {"source_rows": picked}

    elif problem_type == "near_duplicates":
        candidates = [idx for idx in out.index if _parse_dt(out.at[idx, "created_date"]) is not None]
        picked = _select_indices(candidates, rate, rng)
        if picked:
            dup_df = out.loc[picked].copy(deep=True)
            start_idx = int(out.index.max()) + 1 if pd.api.types.is_integer_dtype(out.index) else len(out)
            dup_df.index = range(start_idx, start_idx + len(dup_df))
            max_uk = int(pd.to_numeric(out["unique_key"], errors="coerce").dropna().max())
            for offset, idx in enumerate(dup_df.index, 1):
                dt = _parse_dt(dup_df.at[idx, "created_date"])
                assert dt is not None
                shift_s = rng.randint(1, 300)
                new_dt = dt + timedelta(seconds=shift_s)
                dup_df.at[idx, "created_date"] = new_dt.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]
                dup_df.at[idx, "unique_key"] = str(max_uk + offset)
            out = pd.concat([out, dup_df])
            changed_rows = list(dup_df.index)
            changed_columns = ["unique_key", "created_date"]
            details = {"source_rows": picked}

    elif problem_type == "null_spike_one_agency":
        col = "resolution_description" if "resolution_description" in out.columns else "location_type"
        agency_counts = out.loc[
            out[col].notna() & (out[col].astype(str).str.strip() != ""),
            "agency",
        ].value_counts()
        if not agency_counts.empty:
            target_agency = str(agency_counts.index[0])
            candidates = [
                idx
                for idx in out.index
                if str(out.at[idx, "agency"]) == target_agency
                and pd.notna(out.at[idx, col])
                and str(out.at[idx, col]).strip() != ""
            ]
            picked = _select_indices(candidates, rate, rng)
            for idx in picked:
                out.at[idx, col] = np.nan
            changed_rows = picked
            changed_columns = [col]
            details = {"agency": target_agency}

    elif problem_type == "closed_before_created":
        candidates = [
            idx
            for idx in out.index
            if _parse_dt(out.at[idx, "created_date"]) is not None
        ]
        picked = _select_indices(candidates, rate, rng)
        for idx in picked:
            cd = _parse_dt(out.at[idx, "created_date"])
            assert cd is not None
            new_closed = cd - timedelta(hours=rng.randint(1, 48))
            out.at[idx, "closed_date"] = new_closed.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]
        changed_rows = picked
        changed_columns = ["closed_date"]

    elif problem_type == "zip_borough_mismatch":
        candidates = [
            idx
            for idx in out.index
            if str(out.at[idx, "borough"]).strip().upper() in BOROUGH_SAMPLE_ZIPS
        ]
        picked = _select_indices(candidates, rate, rng)
        for idx in picked:
            boro = str(out.at[idx, "borough"]).strip().upper()
            other_boros = [b for b in BOROUGH_SAMPLE_ZIPS if b != boro]
            wrong_zip = BOROUGH_SAMPLE_ZIPS[rng.choice(other_boros)]
            out.at[idx, "incident_zip"] = wrong_zip
        changed_rows = picked
        changed_columns = ["incident_zip"]

    elif problem_type == "type_descriptor_mismatch":
        unique_pairs = (
            out[["complaint_type", "descriptor"]]
            .dropna()
            .drop_duplicates()
        )
        all_descs = [str(d).strip() for d in unique_pairs["descriptor"].unique() if str(d).strip()]
        type_to_descs: dict[str, set[str]] = {}
        for _, row in unique_pairs.iterrows():
            ct = str(row["complaint_type"]).strip()
            ds = str(row["descriptor"]).strip()
            if ct and ds:
                type_to_descs.setdefault(ct, set()).add(ds)
        candidates = [
            idx
            for idx in out.index
            if str(out.at[idx, "complaint_type"]).strip() in type_to_descs
            and len(all_descs) > len(type_to_descs[str(out.at[idx, "complaint_type"]).strip()])
        ]
        picked = _select_indices(candidates, rate, rng)
        for idx in picked:
            ct = str(out.at[idx, "complaint_type"]).strip()
            valid = type_to_descs[ct]
            invalid = [d for d in all_descs if d not in valid]
            out.at[idx, "descriptor"] = rng.choice(invalid)
        changed_rows = picked
        changed_columns = ["descriptor"]

    elif problem_type == "status_resolution_contradiction":
        candidates = [
            idx
            for idx in out.index
            if str(out.at[idx, "status"]).strip().upper() in ("CLOSED", "OPEN", "IN PROGRESS", "ASSIGNED", "PENDING")
        ]
        picked = _select_indices(candidates, rate, rng)
        for idx in picked:
            st = str(out.at[idx, "status"]).strip().upper()
            if st == "CLOSED":
                out.at[idx, "resolution_description"] = "Request is still pending inspection and remains open."
            else:
                out.at[idx, "resolution_description"] = "This service request has been closed and resolved."
        changed_rows = picked
        changed_columns = ["resolution_description"]

    elif problem_type == "fake_pii":
        candidates = list(out.index)
        picked = _select_indices(candidates, rate, rng)
        out["resolution_description"] = out["resolution_description"].astype(object)
        for i, idx in enumerate(picked):
            base = "" if pd.isna(out.at[idx, "resolution_description"]) else str(out.at[idx, "resolution_description"])
            fake_phone = f"555-010-{1000 + (i % 9000):04d}"
            fake_email = f"synthetic.user{i}@example.test"
            out.at[idx, "resolution_description"] = f"{base} Contact: {fake_phone} / {fake_email}".strip()
        changed_rows = picked
        changed_columns = ["resolution_description"]

    manifest = {
        "problem_type": problem_type,
        "rate": rate,
        "seed": seed,
        "changed_rows": changed_rows,
        "changed_columns": changed_columns,
        "details": details,
    }
    return out, manifest

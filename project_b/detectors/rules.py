from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import datetime
from typing import Any

import pandas as pd

from project_b.profile import (
    BOROUGH_ZIP_EXCEPTIONS,
    BOROUGH_ZIP_PREFIXES,
    CLOSED_TEXT_RE,
    EMAIL_RE,
    NEAR_DUP_WINDOW_SECONDS,
    OPEN_TEXT_RE,
    ORIGINAL_STILL_OPEN_RE,
    PHONE_RE,
    SSN_RE,
    _norm_email,
    _norm_phone,
    find_near_duplicate_candidates,
)

EXPECTED_COLUMNS = [
    "unique_key",
    "created_date",
    "closed_date",
    "agency",
    "agency_name",
    "complaint_type",
    "descriptor",
    "location_type",
    "incident_zip",
    "incident_address",
    "street_name",
    "city",
    "status",
    "resolution_description",
    "resolution_action_updated_date",
    "borough",
    "latitude",
    "longitude",
]

ISO_DT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")
NUMERIC_COLS = ("unique_key", "latitude", "longitude")


def _parse_dt(val: Any) -> datetime | None:
    if pd.isna(val):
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


def _alert(problem_type: str, flagged_rows: list[Any], flagged_columns: list[str], reason: str) -> dict[str, Any]:
    return {
        "problem_type": problem_type,
        "flagged_rows": flagged_rows,
        "flagged_columns": flagged_columns,
        "reason": reason,
    }


def detect(
    df: pd.DataFrame,
    dev_agency_phones: set[str] | None = None,
    dev_agency_emails: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Run deterministic rule-based checks on one batch DataFrame."""
    alerts: list[dict[str, Any]] = []
    cols = set(df.columns)

    # 1. Renamed or dropped column
    missing_cols = [c for c in EXPECTED_COLUMNS if c not in cols]
    if missing_cols:
        alerts.append(
            _alert(
                "renamed_or_dropped_column",
                [],
                missing_cols,
                f"Expected schema columns are missing: {', '.join(missing_cols)}.",
            )
        )

    # 2. Numbers as strings
    num_bad_rows: list[Any] = []
    num_bad_cols: list[str] = []
    for col in NUMERIC_COLS:
        if col not in cols:
            continue
        series = df[col]
        non_null = series.notna() & (series.astype(str).str.strip() != "")
        parsed = pd.to_numeric(series[non_null], errors="coerce")
        bad = list(parsed[parsed.isna()].index)
        if bad:
            num_bad_rows.extend(bad)
            num_bad_cols.append(col)
    if num_bad_rows:
        alerts.append(
            _alert(
                "numbers_as_strings",
                sorted(set(num_bad_rows)),
                num_bad_cols,
                f"Found {len(set(num_bad_rows))} row(s) with non-numeric strings in numeric column(s) {', '.join(num_bad_cols)}.",
            )
        )

    # 3. Date format switch
    if "created_date" in cols:
        non_null = df["created_date"].notna() & (df["created_date"].astype(str).str.strip() != "")
        vals = df.loc[non_null, "created_date"].astype(str).str.strip()
        is_iso = vals.str.match(ISO_DT_RE)
        if is_iso.any() and (~is_iso).any():
            non_iso_idx = list(vals[~is_iso].index)
            alerts.append(
                _alert(
                    "date_format_switch",
                    non_iso_idx,
                    ["created_date"],
                    f"Detected mixed timestamp formats in created_date ({len(non_iso_idx)} non-ISO rows).",
                )
            )

    # 4. Lat/lon swapped (NYC bbox rule: lat > 0, lon < 0)
    if "latitude" in cols and "longitude" in cols:
        lat = pd.to_numeric(df["latitude"], errors="coerce")
        lon = pd.to_numeric(df["longitude"], errors="coerce")
        swapped = list(df.index[(lat.notna() & lon.notna()) & ((lat < 0) | (lon > 0))])
        if swapped:
            alerts.append(
                _alert(
                    "lat_lon_swapped",
                    swapped,
                    ["latitude", "longitude"],
                    f"Found {len(swapped)} row(s) with swapped or out-of-hemisphere latitude/longitude coordinates.",
                )
            )

    # 5. Exact duplicates
    dup_mask = df.duplicated(keep="first")
    dup_rows = list(df.index[dup_mask])
    if dup_rows:
        alerts.append(
            _alert(
                "exact_duplicates",
                dup_rows,
                list(df.columns),
                f"Found {len(dup_rows)} exact duplicate row(s) in the batch.",
            )
        )

    # 6. Near duplicates (anchored <= 600s)
    if all(c in cols for c in ("complaint_type", "descriptor", "incident_zip", "incident_address", "created_date")):
        near_buckets = defaultdict(list)
        for idx, row in df.iterrows():
            cd = _parse_dt(row["created_date"])
            addr = re.sub(r"\s+", " ", "" if pd.isna(row["incident_address"]) else str(row["incident_address"]).strip().upper())
            z = "" if pd.isna(row["incident_zip"]) else str(row["incident_zip"]).strip()
            if cd and addr and z:
                ct = "" if pd.isna(row["complaint_type"]) else str(row["complaint_type"]).strip().upper()
                ds = "" if pd.isna(row["descriptor"]) else str(row["descriptor"]).strip().upper()
                near_buckets[(ct, ds, z, addr)].append((cd, {"unique_key": str(idx)}))
        nd_flagged, _ = find_near_duplicate_candidates(near_buckets, NEAR_DUP_WINDOW_SECONDS)
        if nd_flagged:
            nd_idx = [int(x["unique_key"]) if x["unique_key"].isdigit() else x["unique_key"] for x in nd_flagged]
            alerts.append(
                _alert(
                    "near_duplicates",
                    nd_idx,
                    ["unique_key", "created_date"],
                    f"Found {len(nd_idx)} near-duplicate candidate row(s) within 10 minutes of an earlier matching request.",
                )
            )

    # 7. Null spike in one agency (simple rule: cannot robustly detect 2% drop without dev baseline; flag only extreme >40% agency null)
    if "agency" in cols and "resolution_description" in cols:
        null_col = df["resolution_description"].isna() | (df["resolution_description"].astype(str).str.strip() == "")
        bad_rows: list[Any] = []
        for agency, grp in df.groupby("agency"):
            if len(grp) >= 10 and null_col.loc[grp.index].mean() >= 0.40:
                bad_rows.extend(list(grp.index[null_col.loc[grp.index]]))
        if bad_rows:
            alerts.append(
                _alert(
                    "null_spike_one_agency",
                    bad_rows,
                    ["resolution_description"],
                    f"One or more agencies exceeded a 40% null rate in resolution_description ({len(bad_rows)} rows).",
                )
            )

    # 8. Closed before created
    if "created_date" in cols and "closed_date" in cols:
        cb_rows: list[Any] = []
        for idx, row in df[["created_date", "closed_date"]].iterrows():
            cd = _parse_dt(row["created_date"])
            cld = _parse_dt(row["closed_date"])
            if cd and cld and cld < cd:
                cb_rows.append(idx)
        if cb_rows:
            alerts.append(
                _alert(
                    "closed_before_created",
                    cb_rows,
                    ["closed_date"],
                    f"Found {len(cb_rows)} row(s) where closed_date is earlier than created_date.",
                )
            )

    # 9. ZIP inconsistent with borough (with Marble Hill & Rikers Island exceptions)
    if "borough" in cols and "incident_zip" in cols:
        zip_bad: list[Any] = []
        for idx, row in df[["borough", "incident_zip"]].iterrows():
            boro = "" if pd.isna(row["borough"]) else str(row["borough"]).strip().upper()
            z = "" if pd.isna(row["incident_zip"]) else str(row["incident_zip"]).strip()
            if boro in BOROUGH_ZIP_PREFIXES and re.match(r"^\d{5}", z):
                if (boro, z[:5]) not in BOROUGH_ZIP_EXCEPTIONS and z[:3] not in BOROUGH_ZIP_PREFIXES[boro]:
                    zip_bad.append(idx)
        if zip_bad:
            alerts.append(
                _alert(
                    "zip_borough_mismatch",
                    zip_bad,
                    ["incident_zip"],
                    f"Found {len(zip_bad)} row(s) where incident_zip does not match the stated borough.",
                )
            )

    # 10. Complaint type inconsistent with descriptor (static rule has no learned dictionary; checks cannot fit)
    # Intentionally returns no alert here unless descriptor is absent when required — reported honestly in evaluate.py.

    # 11. Status contradicting resolution text
    if "status" in cols and "resolution_description" in cols:
        st_bad: list[Any] = []
        for idx, row in df[["status", "resolution_description"]].iterrows():
            st = "" if pd.isna(row["status"]) else str(row["status"]).strip().upper()
            txt = "" if pd.isna(row["resolution_description"]) else str(row["resolution_description"]).strip()
            if not txt:
                continue
            if st in ("OPEN", "IN PROGRESS", "ASSIGNED", "PENDING") and CLOSED_TEXT_RE.search(txt):
                st_bad.append(idx)
            elif (
                st == "CLOSED"
                and OPEN_TEXT_RE.search(txt)
                and not CLOSED_TEXT_RE.search(txt)
                and not ORIGINAL_STILL_OPEN_RE.search(txt)
            ):
                st_bad.append(idx)
        if st_bad:
            alerts.append(
                _alert(
                    "status_resolution_contradiction",
                    st_bad,
                    ["resolution_description"],
                    f"Found {len(st_bad)} row(s) where resolution_description contradicts status.",
                )
            )

    # 12. Fake/personal PII in resolution_description (exclude phones/emails repeating >= 10 times in batch)
    if "resolution_description" in cols:
        phone_counts: Counter[str] = Counter()
        email_counts: Counter[str] = Counter()
        for val in df["resolution_description"].dropna().astype(str):
            for p in {_norm_phone(m) for m in PHONE_RE.findall(val)}:
                phone_counts[p] += 1
            for e in {_norm_email(m) for m in EMAIL_RE.findall(val)}:
                email_counts[e] += 1
        agency_phones = (
            set(dev_agency_phones)
            if dev_agency_phones is not None
            else {p for p, c in phone_counts.items() if c >= 10}
        )
        agency_emails = (
            set(dev_agency_emails)
            if dev_agency_emails is not None
            else {e for e, c in email_counts.items() if c >= 10}
        )

        pii_bad: list[Any] = []
        for idx, val in df["resolution_description"].items():
            if pd.isna(val):
                continue
            txt = str(val)
            has_email = any(_norm_email(e) not in agency_emails for e in EMAIL_RE.findall(txt))
            has_phone = any(_norm_phone(p) not in agency_phones for p in PHONE_RE.findall(txt))
            has_ssn = bool(SSN_RE.search(txt))
            if has_email or has_phone or has_ssn:
                pii_bad.append(idx)
        if pii_bad:
            alerts.append(
                _alert(
                    "fake_pii",
                    pii_bad,
                    ["resolution_description"],
                    f"Found {len(pii_bad)} row(s) containing non-agency phone, email, or SSN patterns in resolution_description.",
                )
            )

    return alerts

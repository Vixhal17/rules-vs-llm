from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from typing import Any

import pandas as pd

ISO_DT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")


def _alert(problem_type: str, flagged_rows: list[Any], flagged_columns: list[str], reason: str) -> dict[str, Any]:
    return {
        "problem_type": problem_type,
        "flagged_rows": flagged_rows,
        "flagged_columns": flagged_columns,
        "reason": reason,
    }


def fit(dev_batches: list[pd.DataFrame]) -> dict[str, Any]:
    """Learn simple statistical baselines from dev batches only."""
    all_df = pd.concat(dev_batches, ignore_index=True)
    expected_cols = list(dev_batches[0].columns)

    # Location bounds from dev (with tiny 0.01 deg buffer for normal city edges)
    lat = pd.to_numeric(all_df["latitude"], errors="coerce").dropna()
    lon = pd.to_numeric(all_df["longitude"], errors="coerce").dropna()
    lat_min, lat_max = float(lat.min()) - 0.01, float(lat.max()) + 0.01
    lon_min, lon_max = float(lon.min()) - 0.01, float(lon.max()) + 0.01

    # Valid (complaint_type, descriptor) pairs seen in dev
    valid_pairs: set[tuple[str, str]] = set()
    for _, row in all_df[["complaint_type", "descriptor"]].dropna().drop_duplicates().iterrows():
        ct = str(row["complaint_type"]).strip()
        ds = str(row["descriptor"]).strip()
        if ct and ds:
            valid_pairs.add((ct, ds))

    # Valid (borough, zip_prefix) pairs seen in dev
    valid_boro_zip: set[tuple[str, str]] = set()
    for _, row in all_df[["borough", "incident_zip"]].dropna().drop_duplicates().iterrows():
        b = str(row["borough"]).strip().upper()
        z = str(row["incident_zip"]).strip()
        if b and len(z) >= 3:
            valid_boro_zip.add((b, z[:3]))

    # Per-agency resolution_description null rate baseline (mean & std across dev batches)
    agency_rates: dict[str, list[float]] = defaultdict(list)
    for bdf in dev_batches:
        null_mask = bdf["resolution_description"].isna() | (bdf["resolution_description"].astype(str).str.strip() == "")
        for agency, grp in bdf.groupby("agency"):
            if len(grp) >= 10:
                agency_rates[str(agency)].append(float(null_mask.loc[grp.index].mean()))

    agency_null_stats: dict[str, tuple[float, float]] = {}
    for agency, rates in agency_rates.items():
        mean = sum(rates) / len(rates)
        var = sum((x - mean) ** 2 for x in rates) / len(rates)
        std = max(math.sqrt(var), 0.01)  # floor std at 1% to avoid zero-division sensitivity
        agency_null_stats[agency] = (mean, std)

    # Per-agency repeating contacts (phones & emails seen >= 10 rows in dev)
    phone_counts: Counter[str] = Counter()
    email_counts: Counter[str] = Counter()
    phone_re = re.compile(r"(?<!\d)(?:\+?1[-.\s]?)?(?:\(\d{3}\)|\d{3})[-.\s]\d{3}[-.\s]\d{4}(?!\d)")
    email_re = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
    for val in all_df["resolution_description"].dropna().astype(str):
        for p in {re.sub(r"\D", "", m)[-10:] for m in phone_re.findall(val)}:
            phone_counts[p] += 1
        for e in {m.strip().lower() for m in email_re.findall(val)}:
            email_counts[e] += 1
    agency_phones = {p for p, c in phone_counts.items() if c >= 10}
    agency_emails = {e for e, c in email_counts.items() if c >= 10}

    return {
        "expected_columns": expected_cols,
        "lat_range": (lat_min, lat_max),
        "lon_range": (lon_min, lon_max),
        "valid_type_descriptor_pairs": valid_pairs,
        "valid_borough_zip_prefixes": valid_boro_zip,
        "agency_null_stats": agency_null_stats,
        "agency_phones": agency_phones,
        "agency_emails": agency_emails,
    }


def detect(df: pd.DataFrame, model: dict[str, Any]) -> list[dict[str, Any]]:
    """Compare one batch against dev-learned statistics."""
    alerts: list[dict[str, Any]] = []
    cols = set(df.columns)

    # 1. Schema drift against dev column set
    expected = model["expected_columns"]
    missing = [c for c in expected if c not in cols]
    if missing:
        alerts.append(
            _alert(
                "renamed_or_dropped_column",
                [],
                missing,
                f"Batch is missing column(s) learned from dev batches: {', '.join(missing)}.",
            )
        )

    # 2. Numeric parse rate drop
    bad_num_rows: list[Any] = []
    bad_num_cols: list[str] = []
    for col in ("unique_key", "latitude", "longitude"):
        if col not in cols:
            continue
        non_null = df[col].notna() & (df[col].astype(str).str.strip() != "")
        parsed = pd.to_numeric(df.loc[non_null, col], errors="coerce")
        bad = list(parsed[parsed.isna()].index)
        if bad:
            bad_num_rows.extend(bad)
            bad_num_cols.append(col)
    if bad_num_rows:
        alerts.append(
            _alert(
                "numbers_as_strings",
                sorted(set(bad_num_rows)),
                bad_num_cols,
                f"Numeric parse rate dropped below 100% dev baseline in {', '.join(bad_num_cols)} ({len(set(bad_num_rows))} rows).",
            )
        )

    # 3. Date format share shift vs dev (100% ISO)
    if "created_date" in cols:
        non_null = df["created_date"].notna() & (df["created_date"].astype(str).str.strip() != "")
        vals = df.loc[non_null, "created_date"].astype(str).str.strip()
        non_iso = list(vals[~vals.str.match(ISO_DT_RE)].index)
        if non_iso:
            alerts.append(
                _alert(
                    "date_format_switch",
                    non_iso,
                    ["created_date"],
                    f"ISO timestamp share dropped below 100% dev baseline ({len(non_iso)} non-ISO rows).",
                )
            )

    # 4. Coordinates outside dev min-max range
    if "latitude" in cols and "longitude" in cols:
        lat_min, lat_max = model["lat_range"]
        lon_min, lon_max = model["lon_range"]
        lat = pd.to_numeric(df["latitude"], errors="coerce")
        lon = pd.to_numeric(df["longitude"], errors="coerce")
        oob = (
            (lat.notna() & ((lat < lat_min) | (lat > lat_max)))
            | (lon.notna() & ((lon < lon_min) | (lon > lon_max)))
        )
        oob_rows = list(df.index[oob])
        if oob_rows:
            alerts.append(
                _alert(
                    "lat_lon_swapped",
                    oob_rows,
                    ["latitude", "longitude"],
                    f"Found {len(oob_rows)} row(s) outside the dev coordinate range.",
                )
            )

    # 7. Per-agency null rate spike (> mean + 3*std and >= +0.015 absolute lift)
    if "agency" in cols and "resolution_description" in cols:
        null_mask = df["resolution_description"].isna() | (df["resolution_description"].astype(str).str.strip() == "")
        spike_rows: list[Any] = []
        spike_agencies: list[str] = []
        stats = model["agency_null_stats"]
        for agency, grp in df.groupby("agency"):
            a_str = str(agency)
            if len(grp) < 10 or a_str not in stats:
                continue
            mean, std = stats[a_str]
            n = len(grp)
            rate = float(null_mask.loc[grp.index].mean())
            # Use max of batch-to-batch std and binomial SE, require >= +0.012 lift
            se = math.sqrt(max(mean * (1.0 - mean), 0.001) / max(n, 1))
            thresh = mean + 2.5 * max(std, se)
            if rate > thresh and (rate - mean) >= 0.012:
                spike_rows.extend(list(grp.index[null_mask.loc[grp.index]]))
                spike_agencies.append(f"{a_str} ({rate:.1%} vs {mean:.1%})")
        if spike_rows:
            alerts.append(
                _alert(
                    "null_spike_one_agency",
                    spike_rows,
                    ["resolution_description"],
                    f"Agency null rate spiked above dev baseline: {', '.join(spike_agencies)}.",
                )
            )

    # 9. Unseen (borough, zip_prefix) pair vs dev
    if "borough" in cols and "incident_zip" in cols:
        valid_bz = model["valid_borough_zip_prefixes"]
        bad_bz: list[Any] = []
        for idx, row in df[["borough", "incident_zip"]].iterrows():
            b = "" if pd.isna(row["borough"]) else str(row["borough"]).strip().upper()
            z = "" if pd.isna(row["incident_zip"]) else str(row["incident_zip"]).strip()
            if b and len(z) >= 3 and re.match(r"^\d{5}", z):
                if (b, z[:3]) not in valid_bz:
                    bad_bz.append(idx)
        if bad_bz:
            alerts.append(
                _alert(
                    "zip_borough_mismatch",
                    bad_bz,
                    ["incident_zip"],
                    f"Found {len(bad_bz)} row(s) with borough/ZIP prefix pairs unseen in dev batches.",
                )
            )

    # 10. Unseen (complaint_type, descriptor) pair vs dev
    if "complaint_type" in cols and "descriptor" in cols:
        valid_pairs = model["valid_type_descriptor_pairs"]
        bad_pairs: list[Any] = []
        for idx, row in df[["complaint_type", "descriptor"]].iterrows():
            if pd.isna(row["complaint_type"]) or pd.isna(row["descriptor"]):
                continue
            ct = str(row["complaint_type"]).strip()
            ds = str(row["descriptor"]).strip()
            if ct and ds and (ct, ds) not in valid_pairs:
                bad_pairs.append(idx)
        if bad_pairs:
            alerts.append(
                _alert(
                    "type_descriptor_mismatch",
                    bad_pairs,
                    ["descriptor"],
                    f"Found {len(bad_pairs)} row(s) with complaint_type/descriptor pairs unseen in dev batches.",
                )
            )

    return alerts

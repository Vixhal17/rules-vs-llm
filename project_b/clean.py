from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from project_b.profile import (
    AGENCY_CONTACT_MIN_ROWS,
    BOROUGH_ZIP_EXCEPTIONS,
    BOROUGH_ZIP_PREFIXES,
    CLOSED_TEXT_RE,
    DATA_CSV,
    EMAIL_RE,
    NEAR_DUP_WINDOW_SECONDS,
    OPEN_TEXT_RE,
    ORIGINAL_STILL_OPEN_RE,
    PHONE_RE,
    PII_TEXT_FIELDS,
    SSN_RE,
    _norm_email,
    _norm_phone,
    find_near_duplicate_candidates,
    parse_dt,
)

DATA_DIR = Path(__file__).resolve().parent / "data"
DEV_DIR = DATA_DIR / "batches_dev"
TEST_DIR = DATA_DIR / "batches_test"
SUMMARY_JSON = DATA_DIR / "clean_summary.json"
BATCH_SIZE = 1000


def main() -> None:
    with DATA_CSV.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    # Identify repeating agency contacts to exclude from PII flagging
    phone_row_counts: Counter[str] = Counter()
    email_row_counts: Counter[str] = Counter()
    for r in rows:
        sp: set[str] = set()
        se: set[str] = set()
        for field in PII_TEXT_FIELDS:
            txt = r.get(field) or ""
            for m in PHONE_RE.findall(txt):
                sp.add(_norm_phone(m))
            for m in EMAIL_RE.findall(txt):
                se.add(_norm_email(m))
        for p in sp:
            phone_row_counts[p] += 1
        for e in se:
            email_row_counts[e] += 1
    agency_phones = {p for p, cnt in phone_row_counts.items() if cnt >= AGENCY_CONTACT_MIN_ROWS}
    agency_emails = {e for e, cnt in email_row_counts.items() if cnt >= AGENCY_CONTACT_MIN_ROWS}

    flagged_keys: set[str] = set()
    reasons: Counter[str] = Counter()
    near_buckets = defaultdict(list)

    for r in rows:
        uk = r.get("unique_key", "")
        cd = parse_dt((r.get("created_date") or "").strip())
        cld = parse_dt((r.get("closed_date") or "").strip())
        if cd and cld and cld < cd:
            flagged_keys.add(uk)
            reasons["closed_before_created"] += 1

        boro = (r.get("borough") or "").strip().upper()
        z = (r.get("incident_zip") or "").strip()
        if boro in BOROUGH_ZIP_PREFIXES and z and re.match(r"^\d{5}", z):
            if (boro, z[:5]) not in BOROUGH_ZIP_EXCEPTIONS and z[:3] not in BOROUGH_ZIP_PREFIXES[boro]:
                flagged_keys.add(uk)
                reasons["zip_borough_mismatch"] += 1

        status = (r.get("status") or "").strip().upper()
        res_text = (r.get("resolution_description") or "").strip()
        if res_text:
            if status in ("OPEN", "IN PROGRESS", "ASSIGNED", "PENDING") and CLOSED_TEXT_RE.search(res_text):
                flagged_keys.add(uk)
                reasons["status_contradiction"] += 1
            elif (
                status == "CLOSED"
                and OPEN_TEXT_RE.search(res_text)
                and not CLOSED_TEXT_RE.search(res_text)
                and not ORIGINAL_STILL_OPEN_RE.search(res_text)
            ):
                flagged_keys.add(uk)
                reasons["status_contradiction"] += 1

        has_pii = False
        for field in PII_TEXT_FIELDS:
            txt = r.get(field) or ""
            if not txt:
                continue
            if any(_norm_email(e) not in agency_emails for e in EMAIL_RE.findall(txt)):
                has_pii = True
            if SSN_RE.search(txt):
                has_pii = True
            if any(_norm_phone(p) not in agency_phones for p in PHONE_RE.findall(txt)):
                has_pii = True
        if has_pii:
            flagged_keys.add(uk)
            reasons["pii"] += 1

        addr_norm = re.sub(r"\s+", " ", (r.get("incident_address") or "").strip().upper())
        if addr_norm and z and cd:
            bkey = (
                (r.get("complaint_type") or "").strip().upper(),
                (r.get("descriptor") or "").strip().upper(),
                z,
                addr_norm,
            )
            near_buckets[bkey].append((cd, r))

    near_flagged, _ = find_near_duplicate_candidates(near_buckets, NEAR_DUP_WINDOW_SECONDS)
    for item in near_flagged:
        flagged_keys.add(item["unique_key"])
        reasons["near_duplicate_candidate"] += 1

    clean_rows = [r for r in rows if r.get("unique_key", "") not in flagged_keys]

    # Split into full batches of 1,000, first half dev, second half test
    num_batches = len(clean_rows) // BATCH_SIZE
    dev_batches = num_batches // 2
    test_batches = num_batches - dev_batches

    DEV_DIR.mkdir(parents=True, exist_ok=True)
    TEST_DIR.mkdir(parents=True, exist_ok=True)
    for old in list(DEV_DIR.glob("*.csv")) + list(TEST_DIR.glob("*.csv")):
        old.unlink()

    for i in range(num_batches):
        chunk = clean_rows[i * BATCH_SIZE : (i + 1) * BATCH_SIZE]
        target_dir = DEV_DIR if i < dev_batches else TEST_DIR
        b_idx = i if i < dev_batches else i - dev_batches
        out_path = target_dir / f"batch_{b_idx:02d}.csv"
        with out_path.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(chunk)

    summary = {
        "source_rows": len(rows),
        "removed_rows": len(flagged_keys),
        "removed_reason_hits": dict(reasons),
        "clean_rows": len(clean_rows),
        "batch_size": BATCH_SIZE,
        "total_full_batches": num_batches,
        "dev_batches": dev_batches,
        "test_batches": test_batches,
        "leftover_rows_dropped": len(clean_rows) - num_batches * BATCH_SIZE,
    }
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

from __future__ import annotations

import csv
import random
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

DATA_CSV = Path(__file__).resolve().parent / "data" / "nyc311_2023_sampled.csv"
RESULTS_DIR = Path(__file__).resolve().parent / "results"
OUTPUT_MD = RESULTS_DIR / "profile.md"
SAMPLES_MD = RESULTS_DIR / "review_samples.md"

SAMPLE_SEED = 42
SAMPLE_SIZE = 30
NEAR_DUP_WINDOW_SECONDS = 600  # 10 minutes
AGENCY_CONTACT_MIN_ROWS = 10  # phone/email appearing in >= 10 rows treated as agency/public contact
RARE_COMBO_MAX_COUNT = 5

BOROUGH_ZIP_PREFIXES = {
    "MANHATTAN": ("100", "101", "102"),
    "BRONX": ("104",),
    "STATEN ISLAND": ("103",),
    "BROOKLYN": ("112",),
    "QUEENS": ("110", "111", "113", "114", "116"),
}

# Known cross-borough ZIP exceptions
BOROUGH_ZIP_EXCEPTIONS = {
    ("MANHATTAN", "10463"),  # Marble Hill
    ("BRONX", "11370"),      # Rikers Island
}

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?<!\d)(?:\+?1[-.\s]?)?(?:\(\d{3}\)|\d{3})[-.\s]\d{3}[-.\s]\d{4}(?!\d)")
SSN_RE = re.compile(r"(?<!\d)\d{3}-\d{2}-\d{4}(?!\d)")

CLOSED_TEXT_RE = re.compile(
    r"\b(?:closed|resolved|completed|corrected|no violation|action was necessary|unable to locate|already addressed)\b",
    re.IGNORECASE,
)
OPEN_TEXT_RE = re.compile(
    r"\b(?:open|pending|under investigation|still reviewing|scheduled for inspection|assigned for)\b",
    re.IGNORECASE,
)
ORIGINAL_STILL_OPEN_RE = re.compile(
    r"\b(?:original|existing)\s+(?:complaint|request|service request)\s+(?:is\s+)?still\s+open\b",
    re.IGNORECASE,
)

PII_TEXT_FIELDS = ("resolution_description", "incident_address", "street_name", "descriptor")

# Baseline reviewed precisions recorded from manual review of baseline_review_samples.md
BASELINE_NOTES = {
    "pii": "0/30",
    "status": "0/30",
    "zip": "0/22",
}


def _norm_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", raw)
    return digits[-10:] if len(digits) >= 10 else digits


def _norm_email(raw: str) -> str:
    return raw.strip().lower()


def mask_pii(text: str) -> str:
    if not text:
        return ""
    out = EMAIL_RE.sub("[EMAIL]", text)
    out = SSN_RE.sub("[SSN]", out)
    out = PHONE_RE.sub("[PHONE]", out)
    return out.replace("\n", " ").strip()[:180]


def parse_dt(val: str) -> datetime | None:
    if not val:
        return None
    for fmt in ("%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(val, fmt)
        except ValueError:
            continue
    return None


def find_near_duplicate_candidates(
    near_buckets: dict[tuple[str, str, str, str], list[tuple[datetime, dict[str, str]]]],
    window_seconds: int = NEAR_DUP_WINDOW_SECONDS,
) -> tuple[list[dict[str, str]], int]:
    """Group records anchored to cluster[0][0] so every flagged candidate is <= window_seconds from the anchor."""
    flagged: list[dict[str, str]] = []
    groups = 0
    for bkey, items in near_buckets.items():
        if len(items) < 2:
            continue
        items.sort(key=lambda pair: pair[0])
        cluster: list[tuple[datetime, dict[str, str]]] = [items[0]]

        def _flush(cur: list[tuple[datetime, dict[str, str]]]) -> None:
            nonlocal groups
            if len(cur) < 2:
                return
            groups += 1
            anchor_dt, anchor_rec = cur[0]
            anchor_key = anchor_rec.get("unique_key", "")
            for c_dt, c_rec in cur[1:]:
                gap_s = int((c_dt - anchor_dt).total_seconds())
                flagged.append(
                    {
                        "unique_key": c_rec.get("unique_key", ""),
                        "rule": f"same_type_desc_zip_addr_within_{window_seconds}s (gap={gap_s}s from {anchor_key})",
                        "detail": f"type={bkey[0]}, desc={bkey[1]}, zip={bkey[2]}, addr={mask_pii(bkey[3])}",
                        "gap_seconds": str(gap_s),
                    }
                )

        for dt, rec in items[1:]:
            if (dt - cluster[0][0]).total_seconds() <= window_seconds:
                cluster.append((dt, rec))
            else:
                _flush(cluster)
                cluster = [(dt, rec)]
        _flush(cluster)

    return flagged, groups


def sample_rows(items: list[dict[str, str]], rng: random.Random, k: int = SAMPLE_SIZE) -> list[dict[str, str]]:
    if len(items) <= k:
        return list(items)
    return rng.sample(items, k)


def main() -> None:
    if not DATA_CSV.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_CSV}. Run project_b/download.py first.")

    with DATA_CSV.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    total = len(rows)
    rng = random.Random(SAMPLE_SEED)

    # First pass: count phone & email frequencies across rows to identify repeating agency contacts
    phone_row_counts: Counter[str] = Counter()
    email_row_counts: Counter[str] = Counter()
    for r in rows:
        seen_phones: set[str] = set()
        seen_emails: set[str] = set()
        for field in PII_TEXT_FIELDS:
            txt = r.get(field) or ""
            for m in PHONE_RE.findall(txt):
                seen_phones.add(_norm_phone(m))
            for m in EMAIL_RE.findall(txt):
                seen_emails.add(_norm_email(m))
        for p in seen_phones:
            phone_row_counts[p] += 1
        for e in seen_emails:
            email_row_counts[e] += 1
    agency_phones = {p for p, cnt in phone_row_counts.items() if cnt >= AGENCY_CONTACT_MIN_ROWS}
    agency_emails = {e for e, cnt in email_row_counts.items() if cnt >= AGENCY_CONTACT_MIN_ROWS}

    # First pass: count (complaint_type, descriptor) combinations
    combo_counts: Counter[tuple[str, str]] = Counter()
    for r in rows:
        ct = (r.get("complaint_type") or "").strip()
        desc = (r.get("descriptor") or "").strip()
        if ct and desc and desc.upper() not in ("N/A", "UNSPECIFIED"):
            combo_counts[(ct, desc)] += 1

    missing_counts: dict[str, int] = {col: 0 for col in fieldnames}
    missing_examples: dict[str, list[str]] = defaultdict(list)

    row_hashes: Counter[tuple[str, ...]] = Counter()
    exact_dup_examples: list[str] = []
    key_counts: Counter[str] = Counter()

    near_buckets: dict[tuple[str, str, str, str], list[tuple[datetime, dict[str, str]]]] = defaultdict(list)

    closed_before_count = 0
    closed_before_examples: list[str] = []

    zip_flagged: list[dict[str, str]] = []
    rare_combo_flagged: list[dict[str, str]] = []
    status_flagged: list[dict[str, str]] = []
    pii_flagged: list[dict[str, str]] = []

    pii_by_col_pattern: Counter[tuple[str, str]] = Counter()
    excluded_agency_phone_hits = 0
    excluded_agency_email_hits = 0

    for r in rows:
        uk = r.get("unique_key", "")
        for col in fieldnames:
            val = (r.get(col) or "").strip()
            if val == "" or val.upper() in ("N/A", "NULL", "NONE", "UNSPECIFIED"):
                missing_counts[col] += 1
                if len(missing_examples[col]) < 3:
                    missing_examples[col].append(f"unique_key={uk} ({col}={val!r})")

        row_tuple = tuple(r.get(c, "") for c in fieldnames)
        if row_hashes[row_tuple] >= 1 and len(exact_dup_examples) < 3:
            exact_dup_examples.append(
                f"unique_key={uk} type={r.get('complaint_type')} created={r.get('created_date')}"
            )
        row_hashes[row_tuple] += 1
        key_counts[uk] += 1

        cd = parse_dt((r.get("created_date") or "").strip())
        cld = parse_dt((r.get("closed_date") or "").strip())
        if cd and cld and cld < cd:
            closed_before_count += 1
            if len(closed_before_examples) < 3:
                closed_before_examples.append(
                    f"unique_key={uk} created={r.get('created_date')} closed={r.get('closed_date')}"
                )

        addr_norm = re.sub(r"\s+", " ", (r.get("incident_address") or "").strip().upper())
        z = (r.get("incident_zip") or "").strip()
        z5 = z[:5]
        if addr_norm and z and cd:
            bkey = (
                (r.get("complaint_type") or "").strip().upper(),
                (r.get("descriptor") or "").strip().upper(),
                z,
                addr_norm,
            )
            near_buckets[bkey].append((cd, r))

        boro = (r.get("borough") or "").strip().upper()
        if boro in BOROUGH_ZIP_PREFIXES and z and re.match(r"^\d{5}", z):
            if (boro, z5) not in BOROUGH_ZIP_EXCEPTIONS and z[:3] not in BOROUGH_ZIP_PREFIXES[boro]:
                zip_flagged.append(
                    {
                        "unique_key": uk,
                        "rule": f"zip_prefix_not_in_{boro} ({BOROUGH_ZIP_PREFIXES[boro]})",
                        "detail": f"borough={boro}, zip={z}, type={r.get('complaint_type')}, addr={mask_pii(r.get('incident_address', ''))}",
                    }
                )

        ct = (r.get("complaint_type") or "").strip()
        desc = (r.get("descriptor") or "").strip()
        if ct and desc and desc.upper() not in ("N/A", "UNSPECIFIED"):
            cnt = combo_counts[(ct, desc)]
            if cnt <= RARE_COMBO_MAX_COUNT:
                rare_combo_flagged.append(
                    {
                        "unique_key": uk,
                        "rule": f"rare_combo_count<={RARE_COMBO_MAX_COUNT} (seen {cnt}x)",
                        "detail": f"type={ct!r}, descriptor={desc!r}, agency={r.get('agency')}",
                    }
                )

        status = (r.get("status") or "").strip().upper()
        res_text = (r.get("resolution_description") or "").strip()
        if res_text:
            if status in ("OPEN", "IN PROGRESS", "ASSIGNED", "PENDING") and CLOSED_TEXT_RE.search(res_text):
                m = CLOSED_TEXT_RE.search(res_text)
                status_flagged.append(
                    {
                        "unique_key": uk,
                        "rule": f"status={r.get('status')} but resolution mentions '{m.group(0)}'",
                        "detail": mask_pii(res_text),
                    }
                )
            elif (
                status == "CLOSED"
                and OPEN_TEXT_RE.search(res_text)
                and not CLOSED_TEXT_RE.search(res_text)
                and not ORIGINAL_STILL_OPEN_RE.search(res_text)
            ):
                m = OPEN_TEXT_RE.search(res_text)
                status_flagged.append(
                    {
                        "unique_key": uk,
                        "rule": f"status=Closed but resolution mentions '{m.group(0)}' (no closed keyword)",
                        "detail": mask_pii(res_text),
                    }
                )

        row_pii_rules: list[str] = []
        row_snippet = ""
        for field in PII_TEXT_FIELDS:
            txt = r.get(field) or ""
            if not txt:
                continue
            raw_emails = EMAIL_RE.findall(txt)
            non_agency_emails = [e for e in raw_emails if _norm_email(e) not in agency_emails]
            excluded_agency_email_hits += len(raw_emails) - len(non_agency_emails)
            if non_agency_emails:
                pii_by_col_pattern[(field, "email")] += 1
                row_pii_rules.append(f"{field}:email")
                row_snippet = row_snippet or f"{field}: {mask_pii(txt)}"

            if SSN_RE.search(txt):
                pii_by_col_pattern[(field, "ssn")] += 1
                row_pii_rules.append(f"{field}:ssn")
                row_snippet = row_snippet or f"{field}: {mask_pii(txt)}"

            raw_phones = PHONE_RE.findall(txt)
            non_agency_phones = [p for p in raw_phones if _norm_phone(p) not in agency_phones]
            excluded_agency_phone_hits += len(raw_phones) - len(non_agency_phones)
            if non_agency_phones:
                pii_by_col_pattern[(field, "phone")] += 1
                row_pii_rules.append(f"{field}:phone")
                row_snippet = row_snippet or f"{field}: {mask_pii(txt)}"
        if row_pii_rules:
            pii_flagged.append(
                {
                    "unique_key": uk,
                    "rule": ", ".join(sorted(set(row_pii_rules))),
                    "detail": row_snippet,
                }
            )

    near_dup_flagged, near_dup_groups = find_near_duplicate_candidates(near_buckets, NEAR_DUP_WINDOW_SECONDS)
    max_gap = max((int(x["gap_seconds"]) for x in near_dup_flagged), default=0)

    exact_dup_extra = sum(cnt - 1 for cnt in row_hashes.values() if cnt > 1)
    dup_key_extra = sum(cnt - 1 for cnt in key_counts.values() if cnt > 1)
    monthly_counts = Counter((r.get("created_date") or "")[:7] for r in rows)

    lines: list[str] = [
        "# NYC 311 (2023) Data Quality Profile (Refined Rules)",
        "",
        f"- **Source file:** `{DATA_CSV.name}` (unmodified raw values)",
        f"- **Total rows:** `{total:,}`",
        f"- **Columns:** `{len(fieldnames)}`",
        f"- **Baseline reviewed precisions (saved in `baseline_profile.md`):** PII `{BASELINE_NOTES['pii']}`, status `{BASELINE_NOTES['status']}`, ZIP `{BASELINE_NOTES['zip']}`",
        f"- **Random review samples:** see `review_samples.md` (`seed={SAMPLE_SEED}`, up to `{SAMPLE_SIZE}` rows per category, PII masked)",
        "",
        "## Monthly Distribution",
        "",
        "| Month | Rows |",
        "| --- | ---: |",
    ]
    for m in sorted(monthly_counts):
        lines.append(f"| `{m}` | `{monthly_counts[m]:,}` |")

    lines.extend(["", "## 1. Missing / Placeholder Values (`\"\"`, `N/A`, `NULL`, `Unspecified`)", "", "| Column | Count | % |", "| --- | ---: | ---: |"])
    for col, cnt in sorted(missing_counts.items(), key=lambda kv: -kv[1]):
        pct = (cnt / total * 100) if total else 0.0
        lines.append(f"| `{col}` | `{cnt:,}` | `{pct:.2f}%` |")
    top_missing = [c for c, cnt in sorted(missing_counts.items(), key=lambda kv: -kv[1]) if cnt > 0][:3]
    lines.append("")
    lines.append("**Examples (top columns with missing values):**")
    for c in top_missing:
        for ex in missing_examples[c][:1]:
            lines.append(f"- {ex}")

    def add_section(title: str, count: int, examples: list[str], extra_note: str = "") -> None:
        lines.extend(["", f"## {title}", "", f"- **Count:** `{count:,}`"])
        if extra_note:
            lines.append(f"- {extra_note}")
        if examples:
            lines.append("- **Examples (up to 3):**")
            for ex in examples[:3]:
                lines.append(f"  - {ex}")
        else:
            lines.append("- **Examples:** None found.")

    add_section(
        "2. Exact Duplicates",
        exact_dup_extra,
        exact_dup_examples,
        extra_note=f"**Duplicate `unique_key` rows:** `{dup_key_extra:,}`",
    )
    add_section(
        "3. Near Duplicate Candidates (same type, descriptor, ZIP, normalized address, <= 600s from cluster anchor)",
        len(near_dup_flagged),
        [f"unique_key={x['unique_key']} | {x['rule']} | {x['detail']}" for x in near_dup_flagged[:3]],
        extra_note=f"**Groups:** `{near_dup_groups:,}` | **Max gap observed:** `{max_gap}s`",
    )
    add_section("4. Closed Before Created (`closed_date < created_date`)", closed_before_count, closed_before_examples)
    add_section(
        "5. ZIP Not Matching Borough (allowing Manhattan 10463 Marble Hill & Bronx 11370 Rikers Island)",
        len(zip_flagged),
        [f"unique_key={x['unique_key']} | {x['detail']}" for x in zip_flagged[:3]],
    )
    add_section(
        f"6. Rare Combinations (complaint_type / descriptor seen <= {RARE_COMBO_MAX_COUNT}x — not errors)",
        len(rare_combo_flagged),
        [f"unique_key={x['unique_key']} | {x['rule']} | {x['detail']}" for x in rare_combo_flagged[:3]],
    )
    add_section(
        "7. Status Contradicting Resolution Text (excluding 'original/existing complaint/request still open')",
        len(status_flagged),
        [f"unique_key={x['unique_key']} | {x['rule']} | {x['detail']}" for x in status_flagged[:3]],
    )

    lines.extend(
        [
            "",
            "## 8. Personal Data (PII) in Text Fields (phone/email/SSN only; agency contacts excluded)",
            "",
            f"- **Flagged rows:** `{len(pii_flagged):,}`",
            f"- **Excluded repeating agency phones:** `{len(agency_phones):,}` distinct (`>= {AGENCY_CONTACT_MIN_ROWS}` rows), `{excluded_agency_phone_hits:,}` hits ignored",
            f"- **Excluded repeating agency emails:** `{len(agency_emails):,}` distinct (`>= {AGENCY_CONTACT_MIN_ROWS}` rows), `{excluded_agency_email_hits:,}` hits ignored",
            "",
            "| Column | Pattern | Rows Matched |",
            "| --- | --- | ---: |",
        ]
    )
    for (col, pat), cnt in sorted(pii_by_col_pattern.items(), key=lambda kv: -kv[1]):
        lines.append(f"| `{col}` | `{pat}` | `{cnt:,}` |")
    lines.append("")
    if pii_flagged:
        lines.append("**Examples (up to 3):**")
        for x in pii_flagged[:3]:
            lines.append(f"- unique_key={x['unique_key']} | {x['rule']} | {x['detail']}")
    else:
        lines.append("**Examples:** None found.")

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

    s_lines: list[str] = [
        "# NYC 311 (2023) — Random Flagged Row Samples (Refined Rules)",
        "",
        f"- **Source file:** `{DATA_CSV.name}`",
        f"- **Random seed:** `{SAMPLE_SEED}`",
        f"- **Sample size:** up to `{SAMPLE_SIZE}` flagged rows per category (PII masked)",
        "",
    ]
    categories = [
        ("PII in Text Fields (phone/email/SSN; agency contacts excluded)", pii_flagged),
        ("Status Contradicting Resolution Text", status_flagged),
        ("Near Duplicate Candidates (<= 600s from cluster anchor)", near_dup_flagged),
        ("ZIP Not Matching Borough", zip_flagged),
        (f"Rare Combinations: complaint_type / descriptor (<= {RARE_COMBO_MAX_COUNT}x, not errors)", rare_combo_flagged),
    ]
    for title, flagged in categories:
        picked = sample_rows(flagged, rng, SAMPLE_SIZE)
        s_lines.extend(
            [
                f"## {title} (total flagged: `{len(flagged):,}`, shown: `{len(picked)}`)",
                "",
                "| # | `unique_key` | Rule | Detail (PII masked) |",
                "| ---: | --- | --- | --- |",
            ]
        )
        for idx, item in enumerate(picked, 1):
            rule = item["rule"].replace("|", "\\|")
            detail = item["detail"].replace("|", "\\|")
            s_lines.append(f"| {idx} | `{item['unique_key']}` | {rule} | {detail} |")
        s_lines.append("")

    SAMPLES_MD.write_text("\n".join(s_lines) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT_MD}")
    print(f"Wrote {SAMPLES_MD}")
    print(
        f"Counts: near_dup_candidates={len(near_dup_flagged)} ({near_dup_groups} groups, max_gap={max_gap}s), "
        f"closed_before={closed_before_count}, zip_mismatch={len(zip_flagged)}, "
        f"rare_combos={len(rare_combo_flagged)}, status_conflict={len(status_flagged)}, "
        f"pii_rows={len(pii_flagged)} (excl phones={len(agency_phones)}/{excluded_agency_phone_hits} hits, "
        f"excl emails={len(agency_emails)}/{excluded_agency_email_hits} hits)"
    )


if __name__ == "__main__":
    main()

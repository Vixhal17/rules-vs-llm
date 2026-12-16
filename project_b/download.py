from __future__ import annotations

import csv
import hashlib
import json
import time
from collections import Counter
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path

import requests

API_URL = "https://data.cityofnewyork.us/resource/erm2-nwe9.csv"
DATA_DIR = Path(__file__).resolve().parent / "data"
OUTPUT_CSV = DATA_DIR / "nyc311_2023_sampled.csv"
META_JSON = DATA_DIR / "nyc311_2023_sampled_metadata.json"

SELECT_COLS = [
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

BLOCKS_PER_MONTH = 20
BLOCK_SIZE = 208  # 12 * 20 * 208 = 49,920 rows


def _month_bounds(year: int, month: int) -> tuple[str, str]:
    start = f"{year}-{month:02d}-01T00:00:00.000"
    end = f"{year + 1}-01-01T00:00:00.000" if month == 12 else f"{year}-{month + 1:02d}-01T00:00:00.000"
    return start, end


def _get_with_retry(params: dict[str, str], retries: int = 4) -> str:
    backoff = 2.0
    for attempt in range(retries + 1):
        try:
            resp = requests.get(API_URL, params=params, timeout=120)
            if resp.status_code in (429, 500, 502, 503, 504):
                if attempt < retries:
                    time.sleep(backoff)
                    backoff *= 2
                    continue
            resp.raise_for_status()
            return resp.text
        except requests.RequestException:
            if attempt < retries:
                time.sleep(backoff)
                backoff *= 2
                continue
            raise
    raise RuntimeError("Request failed after retries")


def get_month_count(month: int) -> int:
    start, end = _month_bounds(2023, month)
    text = _get_with_retry(
        {
            "$select": "count(*) as cnt",
            "$where": f"created_date >= '{start}' AND created_date < '{end}'",
        }
    )
    rows = list(csv.reader(StringIO(text)))
    return int(rows[1][0])


def fetch_block(month: int, offset: int, limit: int) -> tuple[list[str], list[list[str]]]:
    start, end = _month_bounds(2023, month)
    text = _get_with_retry(
        {
            "$select": ",".join(SELECT_COLS),
            "$where": f"created_date >= '{start}' AND created_date < '{end}'",
            "$order": "created_date ASC, unique_key ASC",
            "$limit": str(limit),
            "$offset": str(offset),
        }
    )
    reader = csv.reader(StringIO(text))
    header = next(reader)
    return header, list(reader)


def _compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def report_coverage(csv_path: Path) -> None:
    days: set[str] = set()
    hours: Counter[str] = Counter()
    total = 0
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            total += 1
            cd = r.get("created_date") or ""
            if len(cd) >= 10:
                days.add(cd[:10])
            if len(cd) >= 13:
                hours[cd[11:13]] += 1

    print(f"\nTotal rows: {total:,}")
    print(f"Distinct days covered: {len(days)} / 365")
    print("Rows per hour of day:")
    for hr in range(24):
        key = f"{hr:02d}"
        print(f"  {key}:00  {hours[key]:,}")


def main() -> None:
    if OUTPUT_CSV.exists():
        print(f"File already exists, skipping download: {OUTPUT_CSV}")
        if META_JSON.exists():
            print(f"Metadata: {META_JSON.read_text(encoding='utf-8').strip()}")
        report_coverage(OUTPUT_CSV)
        return

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    header_written = False
    total_rows = 0
    month_stats: dict[str, dict[str, int]] = {}

    with OUTPUT_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        for month in range(1, 13):
            t0 = time.perf_counter()
            m_count = get_month_count(month)
            max_offset = max(0, m_count - BLOCK_SIZE)
            if BLOCKS_PER_MONTH == 1:
                offsets = [0]
            else:
                offsets = [round(i * max_offset / (BLOCKS_PER_MONTH - 1)) for i in range(BLOCKS_PER_MONTH)]

            m_rows = 0
            for off in offsets:
                header, rows = fetch_block(month, off, BLOCK_SIZE)
                if not header_written:
                    writer.writerow(header)
                    header_written = True
                writer.writerows(rows)
                m_rows += len(rows)

            total_rows += m_rows
            month_stats[f"2023-{month:02d}"] = {"source_count": m_count, "fetched": m_rows}
            elapsed = round(time.perf_counter() - t0, 2)
            print(f"2023-{month:02d}: source={m_count:,}, fetched={m_rows:,} ({BLOCKS_PER_MONTH} blocks x {BLOCK_SIZE}) in {elapsed}s")

    sha256 = _compute_sha256(OUTPUT_CSV)
    meta = {
        "file": OUTPUT_CSV.name,
        "download_date_utc": datetime.now(timezone.utc).isoformat(),
        "sha256": sha256,
        "total_rows": total_rows,
        "blocks_per_month": BLOCKS_PER_MONTH,
        "block_size": BLOCK_SIZE,
        "order": "created_date ASC, unique_key ASC",
        "months": month_stats,
    }
    META_JSON.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"\nSaved {total_rows:,} raw rows to {OUTPUT_CSV}")
    print(f"SHA-256: {sha256}")
    print(f"Metadata saved to {META_JSON}")
    report_coverage(OUTPUT_CSV)


if __name__ == "__main__":
    main()

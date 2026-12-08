#!/usr/bin/env python3
"""Generate synthetic retail-order CSVs for the Lab 5 medallion ingestion pipeline.

Stdlib only. Produces one CSV file per day under --out-dir:

    orders_YYYY-MM-DD.csv

Clean schema (column order matters for the drills):

    order_id, customer_id, order_ts, store_id, product_id,
    quantity, unit_price, amount, coupon_code, region

`order_ts` (ISO-8601) is the watermark column; file names carry the business
date so file-level incremental loads are possible too.

Drill support (see lab5-data/README.md):

    --dirty          inject ~4% bad rows: malformed order_ts, missing order_id,
                     negative quantity (quarantine / validation drills)
    --extra-column   append a mostly-empty `comments` column from this run on
                     (nullable-column / schema-evolution drill)
    --seed           deterministic output; same seed + same args = same bytes,
                     which simulates the *same file redelivered* (re-run into
                     the same landing path and diff the files)
"""

import argparse
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

REGIONS = ["NA", "EU", "APAC"]
COUPONS = ["SPRING10", "WELCOME5", "VIP20", ""]
COMMENTS = ["", "", "", "", "gift", "fragile"]
BAD_DATES = ["15/03/2024 14:22", "not-a-date", "2024-02-30T25:61:00", ""]

BASE_FIELDS = [
    "order_id",
    "customer_id",
    "order_ts",
    "store_id",
    "product_id",
    "quantity",
    "unit_price",
    "amount",
    "coupon_code",
    "region",
]


def build_row(
    rng: random.Random,
    day: datetime,
    seq: int,
    *,
    dirty: bool,
    extra_column: bool,
    force: str | None = None,
) -> dict:
    ts = day.replace(
        hour=rng.randint(0, 23), minute=rng.randint(0, 59), second=rng.randint(0, 59)
    )
    quantity = rng.randint(1, 5)
    unit_price = round(rng.uniform(5, 400), 2)
    row = {
        "order_id": f"ORD-{seq:07d}",
        "customer_id": f"CUST-{rng.randint(1, 2000):04d}",
        "order_ts": ts.strftime("%Y-%m-%dT%H:%M:%S"),
        "store_id": f"ST-{rng.randint(1, 12):02d}",
        "product_id": f"P-{rng.randint(1, 300):03d}",
        "quantity": quantity,
        "unit_price": f"{unit_price:.2f}",
        "amount": f"{quantity * unit_price:.2f}",
        "coupon_code": rng.choice(COUPONS),
        "region": rng.choice(REGIONS),
    }
    if extra_column:
        row["comments"] = rng.choice(COMMENTS)
    if force is None and dirty and rng.random() < 0.04:
        force = rng.choice(["bad_date", "missing_id", "negative_qty"])
    if force:
        if force == "bad_date":
            row["order_ts"] = rng.choice(BAD_DATES)
        elif force == "missing_id":
            row["order_id"] = ""
        else:
            # Internally consistent but violates the business rule
            # (quantity must be positive) -- fails Silver validation, not parsing.
            row["quantity"] = -rng.randint(1, 5)
            row["amount"] = f"{row['quantity'] * unit_price:.2f}"
    return row


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--out-dir", default="landing", help="output directory (default: landing)")
    ap.add_argument("--days", type=int, default=5)
    ap.add_argument("--rows-per-day", type=int, default=300)
    ap.add_argument("--start-date", default="2024-03-01")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--dirty", action="store_true", help="inject malformed/invalid rows")
    ap.add_argument("--extra-column", action="store_true", help="add nullable `comments` column")
    args = ap.parse_args()

    rng = random.Random(args.seed)
    start = datetime.strptime(args.start_date, "%Y-%m-%d")
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    fieldnames = BASE_FIELDS + (["comments"] if args.extra_column else [])
    # In --dirty mode, guarantee at least one row of each bad kind per file so
    # every quarantine/validation drill has a deterministic test case.
    forced: dict[int, str] = {}
    if args.dirty:
        kinds = ["bad_date", "missing_id", "negative_qty"]
        for kind, idx in zip(kinds, rng.sample(range(args.rows_per_day), 3)):
            forced[idx] = kind
    seq = 0  # global counter so order_id stays unique across days
    total = 0
    for i in range(args.days):
        day = start + timedelta(days=i)
        path = out / f"orders_{day:%Y-%m-%d}.csv"
        with path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n")
            writer.writeheader()
            for j in range(args.rows_per_day):
                seq += 1
                writer.writerow(
                    build_row(
                        rng,
                        day,
                        seq,
                        dirty=args.dirty,
                        extra_column=args.extra_column,
                        force=forced.get(j),
                    )
                )
                total += 1
        print(f"wrote {path} ({args.rows_per_day} rows)")
    print(f"total rows: {total}")


if __name__ == "__main__":
    main()

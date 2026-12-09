"""Build an aggregate-only SQLite warehouse from the digital exercise CSV."""
import argparse
import csv
import json
import os
import sqlite3
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

SIGNALS = [f"dig_{i}" for i in range(1, 12)]
KEYS = ["period", "month"]
SCHEMA = Path(__file__).with_name("schema.sql")


def summarize(source, chunksize=100_000):
    """Keep only additive statistics, including each signal's own denominator."""
    totals = None
    rows_seen = 0
    with pd.read_csv(source, usecols=KEYS + SIGNALS, chunksize=chunksize,
                     dtype={"period": "string"}, keep_default_na=True) as reader:
        for chunk in reader:
            if chunk.empty:
                continue
            month = pd.to_numeric(chunk["month"], errors="coerce")
            valid_month = month.between(1, 12) & month.eq(month.round())
            valid_period = chunk["period"].str.fullmatch(r"period_[1-9][0-9]*", na=False)
            if not valid_month.all() or not valid_period.all():
                raise ValueError("Unexpected period or month. Verify the source and mapping.")
            chunk["month"] = month.astype(int)
            values = chunk[SIGNALS].apply(pd.to_numeric, errors="coerce")
            finite = values.where(np.isfinite(values))
            rejected = chunk[SIGNALS].notna() & finite.isna()
            by = [chunk[k] for k in KEYS]
            aggregates = pd.concat({
                "sum": finite.groupby(by).sum(),
                "observed": finite.groupby(by).count(),
                "invalid": rejected.groupby(by).sum(),
            }, axis=1)
            aggregates[("rows", "")] = chunk.groupby(KEYS).size()
            totals = aggregates if totals is None else totals.add(aggregates, fill_value=0)
            rows_seen += len(chunk)
    if totals is None:
        raise ValueError("The source contains no observations.")
    return totals.sort_index(), rows_seen


def load(destination, totals, rows_seen):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=destination.parent, suffix=".sqlite", delete=False) as tmp:
        stage = Path(tmp.name)
    try:
        db = sqlite3.connect(stage)
        try:
            db.executescript(SCHEMA.read_text(encoding="utf-8"))
            db.executemany("INSERT INTO dim_month VALUES (?)", [(m,) for m in range(1, 13)])
            db.executemany("INSERT INTO dim_signal VALUES (?, ?)",
                           [(s, i) for i, s in enumerate(SIGNALS, 1)])
            db.executemany("INSERT INTO dim_period VALUES (?, ?)",
                           [(p, int(p.split("_")[1])) for p in totals.index.get_level_values(0).unique()])
            for (period, month), row in totals.iterrows():
                db.execute("INSERT INTO fact_group VALUES (?, ?, ?)", (period, month, int(row[("rows", "")])))
                db.executemany("INSERT INTO fact_signal VALUES (?, ?, ?, ?, ?, ?)", [
                    (period, month, sig, int(row[("observed", sig)]),
                     float(row[("sum", sig)]), int(row[("invalid", sig)]))
                    for sig in SIGNALS
                ])
            if db.execute("SELECT SUM(records) FROM fact_group").fetchone()[0] != rows_seen:
                raise ValueError("Record reconciliation failed.")
            if db.execute("SELECT count(*) FROM v_profile WHERE observed+invalid > records").fetchone()[0]:
                raise ValueError("Invalid observation counts.")
            if db.execute("PRAGMA foreign_key_check").fetchall():
                raise ValueError("Foreign key violation.")
            db.commit()
        finally:
            db.close()
        os.replace(stage, destination)
    finally:
        stage.unlink(missing_ok=True)


def export(database, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(database)
    try:
        for name, query in {
            "group_counts": "SELECT period,month,records FROM fact_group ORDER BY period,month",
            "signal_profile": "SELECT * FROM v_profile ORDER BY period,month,signal",
            "monthly_profile": "SELECT * FROM v_monthly ORDER BY month,signal"
        }.items():
            cursor = db.execute(query)
            with (folder / f"{name}.csv").open("w", newline="", encoding="utf-8") as out:
                writer = csv.writer(out)
                writer.writerow(column[0] for column in cursor.description)
                writer.writerows(cursor)
        audit = {
            "source_rows": db.execute("SELECT SUM(records) FROM fact_group").fetchone()[0],
            "groups": db.execute("SELECT COUNT(*) FROM fact_group").fetchone()[0],
            "signals": len(SIGNALS),
            "invalid_cells": db.execute("SELECT SUM(invalid) FROM fact_signal").fetchone()[0],
            "missing_cells": db.execute("SELECT SUM(records-observed-invalid) FROM v_profile").fetchone()[0],
            "signal_facts": db.execute("SELECT COUNT(*) FROM fact_signal").fetchone()[0],
            "sqlite_check": db.execute("PRAGMA integrity_check").fetchone()[0],
        }
        (folder / "audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
        return audit
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--database", type=Path, default=Path("results/activity.sqlite"))
    parser.add_argument("--out", type=Path, default=Path("results"))
    parser.add_argument("--chunksize", type=int, default=100_000)
    args = parser.parse_args()
    if args.chunksize < 1:
        parser.error("--chunksize must be positive.")
    load(args.database, *summarize(args.source, args.chunksize))
    print(json.dumps(export(args.database, args.out), indent=2))

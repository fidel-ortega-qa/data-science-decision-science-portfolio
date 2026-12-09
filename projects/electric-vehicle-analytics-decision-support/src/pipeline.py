"""Build aggregate Washington EV registration and data-coverage reports."""
import argparse
import hashlib
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TYPE_MAP = {"Battery Electric Vehicle (BEV)": "BEV",
            "Plug-in Hybrid Electric Vehicle (PHEV)": "PHEV"}
REQUIRED = {"State", "County", "DOL Vehicle ID", "Electric Vehicle Type", "Electric Range", "Model Year"}


def prepare(raw):
    missing = REQUIRED.difference(raw.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    identifiers = raw["DOL Vehicle ID"].astype("string").str.strip()
    if identifiers.isna().any() or identifiers.eq("").any() or identifiers.duplicated().any():
        raise ValueError("Missing or duplicated DOL Vehicle ID; reconcile input before counting")
    if raw["State"].isna().any():
        raise ValueError("Unknown state; audit geographic scope before counting")
    selected = raw.loc[raw.State.str.strip().str.upper().eq("WA")].copy()
    if selected.empty:
        raise ValueError("Input contains no WA registrations")
    selected["type"] = selected["Electric Vehicle Type"].map(TYPE_MAP)
    if selected.type.isna().any():
        raise ValueError("Unrecognized vehicle type; update mapping after review")
    selected["county"] = selected.County.astype("string").str.strip().replace("", pd.NA).fillna("Sin condado")
    ranges = pd.to_numeric(selected["Electric Range"], errors="raise")
    if ranges.lt(0).any():
        raise ValueError("Unexpected negative range")
    selected["range_miles"] = ranges.where(ranges.gt(0))
    years = pd.to_numeric(selected["Model Year"], errors="raise")
    if years.isna().any() or (years.mod(1) != 0).any():
        raise ValueError("Expected integer model year")
    selected["model_year"] = years.astype(int)
    optional_msrp = None
    if "Base MSRP" in selected:
        optional_msrp = int(pd.to_numeric(selected["Base MSRP"], errors="raise").gt(0).sum())
    stats = {"all_registrations": len(raw), "in_washington": len(selected), "other_states": len(raw)-len(selected),
             "range_zero": int(ranges.eq(0).sum()), "range_null": int(ranges.isna().sum()),
             "known_range": int(ranges.gt(0).sum()), "positive_msrp": optional_msrp,
             "unknown_county": int(selected.county.eq("Sin condado").sum())}
    return selected[["county", "type", "model_year", "range_miles"]], stats


def summarize(data, groups):
    summary = data.groupby(groups, observed=True, sort=True).agg(
        registrations=("type", "size"), known_range=("range_miles", "count"),
        median_known_miles=("range_miles", "median")
    ).reset_index()
    summary["range_coverage"] = summary.known_range / summary.registrations
    return summary


def build(source, output):
    # Never read VIN, precise location, plate or census tract. ID is used only to validate uniqueness.
    raw = pd.read_csv(source, usecols=lambda c: c in REQUIRED | {"Base MSRP"}, dtype="string")
    data, stats = prepare(raw)
    with source.open("rb") as stream:
        stats["source_sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
    output.mkdir(parents=True, exist_ok=True)
    reports = {"by_county_type": ["county", "type"], "by_model_year_type": ["model_year", "type"],
               "by_type": ["type"]}
    for name, keys in reports.items():
        summary = summarize(data, keys)
        summary.to_csv(output / (name + ".csv"), index=False)
    county = summarize(data, ["county", "type"])
    if county.registrations.sum() != len(data):
        raise RuntimeError("County totals do not reconcile")
    (output / "quality.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    payload = county[["county", "type", "registrations", "known_range"]].to_json(orient="records", force_ascii=False)
    template = (ROOT / "src" / "dashboard.html").read_text(encoding="utf-8")
    (output / "dashboard.html").write_text(template.replace("__COUNTIES__", payload.replace("<", "\\u003c")), encoding="utf-8")
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "reports")
    args = parser.parse_args()
    print(json.dumps(build(args.csv, args.output), ensure_ascii=True))

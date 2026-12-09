"""Validate a de-identified test inventory and calculate coverage with an explicit denominator."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path

STATUS = {"APROBADA": "pass", "APROBADO": "pass", "FALLIDA": "fail", "FALLIDO": "fail",
          "BLOQUEADA": "blocked", "BLOQUEADO": "blocked", "": "unrecorded"}
SUITES = {"urban_lunch_mobile": "1", "grocers_first_name": "1",
          "routes_address_design": "0", "registration_design": "0"}
FIELDS = ["suite", "case_id", "source_row", "tracks_status", "raw_status"]


def summarize(rows):
    cases, lines, counts = set(), set(), {}
    for row in rows:
        suite = row["suite"]
        if suite not in SUITES or SUITES[suite] != row["tracks_status"]:
            raise ValueError(f"Unknown suite or inconsistent status policy: {suite}")
        case, line = int(row["case_id"]), int(row["source_row"])
        if min(case, line) <= 0 or (suite, case) in cases or (suite, line) in lines:
            raise ValueError(f"Invalid or duplicate key: {suite}/{case}/{line}")
        cases.add((suite, case))
        lines.add((suite, line))
        raw = row["raw_status"].strip().upper()
        if raw not in STATUS or (SUITES[suite] == "0" and raw):
            raise ValueError(f"Unexpected status: {suite}/{case}")
        state = STATUS[raw] if SUITES[suite] == "1" else "design_only"
        counts.setdefault(suite, Counter())[state] += 1
    if set(counts) != set(SUITES):
        raise ValueError("Incomplete source coverage.")
    result = {}
    for suite, counter in sorted(counts.items()):
        total = sum(counter.values())
        tracked = total - counter["design_only"]
        recorded = tracked - counter["unrecorded"]
        result[suite] = {"cases": total, "tracked": tracked, "recorded": recorded,
                         "missing": counter["unrecorded"], "pass": counter["pass"],
                         "fail": counter["fail"], "blocked": counter["blocked"],
                         "design_only": counter["design_only"],
                         "recorded_share": round(recorded / tracked, 4) if tracked else None}
    return result


def analyze(path):
    with path.open(encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != FIELDS:
            raise ValueError("Unexpected CSV schema.")
        return summarize(reader)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = json.dumps(analyze(args.source), ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report, end="")

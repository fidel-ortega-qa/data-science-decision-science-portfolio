"""Stream a local US Accidents CSV into state/month/severity aggregates."""
import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

STATES = set("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC".split())
MONTH = re.compile(r"^(\d{4}-(?:0[1-9]|1[0-2]))-\d{2}(?: |T)")
IDENTIFIER = re.compile(r"A-([1-9]\d{0,7})$")


def aggregate(source, destination):
    counts = Counter()
    audit = Counter(input_rows=0, kept=0, invalid=0, duplicate_id=0)
    seen = bytearray()
    # One bit per bounded numeric ID. A-1 and A-001 are deliberately distinct
    # formats; the documented input uses the unpadded form.
    with Path(source).open(encoding="utf-8-sig", newline="") as rows:
        reader = csv.reader(rows)
        header = next(reader)
        positions = [header.index(name) for name in ("ID", "Start_Time", "State", "Severity")]
        for row in reader:
            audit["input_rows"] += 1
            if len(row) != len(header):
                audit["invalid"] += 1
                continue
            identifier, stamp, state, severity = (row[i] for i in positions)
            match_id = IDENTIFIER.fullmatch(identifier)
            month = MONTH.match(stamp)
            if not (match_id and month and state in STATES and severity in ("1", "2", "3", "4")):
                audit["invalid"] += 1
                continue
            index, bit = divmod(int(match_id.group(1)), 8)
            if index >= len(seen):
                seen.extend(bytes(index + 1 - len(seen)))
            mask = 1 << bit
            if seen[index] & mask:
                audit["duplicate_id"] += 1
                continue
            seen[index] |= mask
            counts[(state, month[1], severity)] += 1
            audit["kept"] += 1
    if not counts:
        raise ValueError("No valid observations")
    assert sum(counts.values()) == audit["kept"]
    assert audit["input_rows"] == audit["kept"] + audit["invalid"] + audit["duplicate_id"]
    out = Path(destination)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "state_month_severity.csv").open("w", encoding="utf8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["state", "month", "severity", "reports"])
        w.writerows([*key, n] for key, n in sorted(counts.items()))
    (out / "audit.json").write_text(json.dumps(dict(audit), indent=2) + "\n", encoding="utf8")
    return audit


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--destination", type=Path, default=Path("data"))
    args = parser.parse_args()
    print(dict(aggregate(args.source, args.destination)))

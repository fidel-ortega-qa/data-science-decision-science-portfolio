"""Extract de-identified keys and recorded outcomes from the four reviewed workbooks."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
import openpyxl

# Fingerprints identify the exact reviewed edition, including locale-dependent filenames.
SOURCES = {
    "b33eb399a3456d34a529ab6a66e807106c182230c63ddffe95a54cef26d33cb6": ("urban_lunch_mobile", 2),
    "b45f6ca3c23e5eec70f524d8a207c965757e6111522a749c9eb893f42f7090dd": ("grocers_first_name", 3),
    "3f4c8dae848bffdfe3b158da096f2e671023733a77a7cceb48e911d191429c49": ("routes_address_design", None),
    "a8f92ee88439c27bad191b6b8078c67f5d4045b9da5620a1cc18b50b43e0765e": ("registration_design", None),
}


def extract(source, destination):
    rows = {}
    for path in source.glob("*.xlsx"):
        if path.stat().st_size > 100_000:
            continue
        fingerprint = sha256(path.read_bytes()).hexdigest()
        if fingerprint not in SOURCES or fingerprint in rows:
            continue
        suite, status_column = SOURCES[fingerprint]
        workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
        records = []
        try:
            for line, row in enumerate(workbook.worksheets[0].values, 1):
                if not row or not isinstance(row[0], (int, float)) or int(row[0]) != row[0]:
                    continue
                raw = "" if status_column is None else (row[status_column] or "")
                records.append((suite, int(row[0]), line, int(status_column is not None), raw))
        finally:
            workbook.close()
        rows[fingerprint] = records
    if set(rows) != set(SOURCES):
        raise ValueError("The four reviewed source editions are required.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["suite", "case_id", "source_row", "tracks_status", "raw_status"])
        for key in SOURCES:
            writer.writerows(rows[key])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    extract(args.source, args.destination)

"""Check structured candidate claims and render only values supported by QA records."""
import argparse
import json
from pathlib import Path

LABELS = {
    "urban_lunch_mobile": "Urban.Lunch móvil", "grocers_first_name": "Urban Grocers, firstName",
    "registration_design": "Diseño de registro", "routes_address_design": "Urban Routes, dirección",
}
METRICS = {"cases": "casos numerados", "tracked": "casos con campo de estado",
           "recorded": "estados documentados", "missing": "estados sin documentar",
           "pass": "aprobaciones documentadas", "design_only": "casos de diseño",
           "fail": "fallos documentados", "blocked": "bloqueos documentados"}
SCOPE = "historical_workbook"


def evaluate(candidate, facts):
    if not isinstance(candidate, dict) or set(candidate) != {"claims"} or not isinstance(candidate["claims"], list):
        return ["estructura del documento"], []
    if not candidate["claims"]:
        return ["sin afirmaciones"], []
    errors, approved, seen = [], [], set()
    for position, claim in enumerate(candidate["claims"], 1):
        reason = None
        if not isinstance(claim, dict) or set(claim) != {"suite", "metric", "value", "scope"}:
            errors.append(f"{position}: estructura de afirmación")
            continue
        suite, metric, value = claim["suite"], claim["metric"], claim["value"]
        if not isinstance(suite, str) or not isinstance(metric, str) or suite not in facts or suite not in LABELS or metric not in METRICS:
            reason = "fuente o métrica desconocida"
        elif claim["scope"] != SCOPE:
            reason = "alcance sin respaldo"
        elif (suite, metric) in seen:
            reason = "afirmación duplicada"
        elif metric not in {"cases", "design_only"} and facts[suite]["tracked"] == 0:
            reason = "la fuente solo registra diseño"
        elif type(value) is not int or value != facts[suite][metric]:
            reason = "valor sin respaldo"
        else:
            seen.add((suite, metric))
            approved.append(f"{LABELS[suite]} registró {value} {METRICS[metric]}.")
        if reason:
            errors.append(f"{position}: {reason}")
    return errors, [] if errors else approved


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("facts")
    parser.add_argument("candidate")
    args = parser.parse_args()
    errors, rendered = evaluate(read(args.candidate), read(args.facts))
    if errors:
        print("\n".join(errors))
        raise SystemExit(1)
    print("Según los libros históricos revisados:")
    print("\n".join(rendered))

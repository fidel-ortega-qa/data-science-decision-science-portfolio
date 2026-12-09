"""Score labeled, hand-authored examples; sample size is intentionally explicit."""
import json
from pathlib import Path
from verify import evaluate, read

HERE = Path(__file__).resolve().parent


def main():
    facts = read(HERE / "data/facts.json")
    cases = read(HERE / "data/benchmark.json")
    matrix = {key: 0 for key in ["true_accept", "true_reject", "false_accept", "false_reject"]}
    details = []
    for case in cases:
        errors, _ = evaluate(case["candidate"], facts)
        accept = not errors
        expected = case["accept"]
        key = ("true" if accept == expected else "false") + ("_accept" if accept else "_reject")
        matrix[key] += 1
        details.append({"id": case["id"], "expected_accept": expected, "accepted": accept, "reasons": errors})
    print(json.dumps({"count": len(cases), "matrix": matrix, "cases": details}, ensure_ascii=True, indent=2))
    return matrix["false_accept"] + matrix["false_reject"]


if __name__ == "__main__":
    raise SystemExit(bool(main()))

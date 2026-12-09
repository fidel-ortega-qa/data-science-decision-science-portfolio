"""Validate and compare catalogue prices with family-held-out predictions."""
import argparse
import hashlib
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import TransformedTargetRegressor
from sklearn.dummy import DummyRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import LeaveOneGroupOut, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
FEATURES = ["seats", "displacement", "length", "width", "height", "wheelbase"]
FAMILIES = {
    "Vios GR-S": "Vios", "Hilux GR-S": "Hilux", "Hilux Fleet": "Hilux",
    "Fortuner GR-S": "Fortuner", "Land Cruiser Prado": "Land Cruiser",
    "Corolla Altis": "Corolla", "Corolla Cross": "Corolla", "GR Yaris": "Yaris",
    "GL Grandia": "Hiace", "GL Grandia Tourer": "Hiace",
    "Commuter Deluxe": "Hiace", "Super Grandia": "Hiace",
}


def number(series):
    """Parse whole numeric fields; specifications such as ranges stay missing."""
    clean = series.astype("string").str.strip().str.replace(",", "", regex=False)
    return pd.to_numeric(clean.where(clean.str.fullmatch(r"\d+(?:\.\d+)?")), errors="coerce").astype(float)


def clean_catalogue(raw):
    required = {"model", "price", "dimensions", "wheelbase", "seats", "engine_displacement"}
    missing = required.difference(raw.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    records = pd.DataFrame()
    records["model"] = raw["model"].astype("string").str.strip()
    if records.model.isna().any() or records.model.eq("").any() or records.model.duplicated().any():
        raise ValueError("Expected unique, non-empty catalogue labels")
    records["family"] = records.model.replace(FAMILIES)
    records["price"] = number(raw.price)
    if records.price.isna().any() or records.price.le(0).any():
        raise ValueError("Price must be a positive number in source units")
    records["seats"] = number(raw.seats)
    records["wheelbase"] = number(raw.wheelbase)
    records["displacement"] = number(raw.engine_displacement)
    lengths = raw.dimensions.astype("string").str.extract(
        r"^\s*([\d,.]+)\s*[x×]\s*([\d,.]+)\s*[x×]\s*([\d,.]+)\s*$", flags=re.I
    )
    for i, column in enumerate(["length", "width", "height"]):
        records[column] = number(lengths[i])
    records[FEATURES] = records[FEATURES].where(records[FEATURES] > 0)
    return records


def evaluate(records):
    if records.family.nunique() < 3:
        raise ValueError("Need at least three independent model families")
    # Fixed candidate. All feature imputation and scaling happen inside training folds.
    ridge = make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True),
                          StandardScaler(), Ridge(alpha=5))
    models = {
        "median_baseline": DummyRegressor(strategy="median"),
        "ridge_log": TransformedTargetRegressor(regressor=ridge, func=np.log, inverse_func=np.exp),
    }
    metrics = []
    predictions = records[["model", "family", "price"]].copy()
    for name, estimator in models.items():
        x = np.zeros((len(records), 1)) if name == "median_baseline" else records[FEATURES]
        values = cross_val_predict(estimator, x, records.price, groups=records.family, cv=LeaveOneGroupOut())
        predictions[name] = values
        metrics.append({"model": name, "mae": mean_absolute_error(records.price, values),
                        "rmse": root_mean_squared_error(records.price, values), "r2": r2_score(records.price, values)})
    return predictions, pd.DataFrame(metrics)


def build(source, output):
    raw = pd.read_csv(source, dtype="string")
    records = clean_catalogue(raw)
    predictions, scores = evaluate(records)
    output.mkdir(parents=True, exist_ok=True)
    records.to_csv(output / "catalogue.csv", index=False)
    predictions.to_csv(output / "held_out_predictions.csv", index=False)
    scores.to_csv(output / "model_metrics.csv", index=False)
    summary = {"source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(), "rows": len(records),
               "families": int(records.family.nunique()), "min": int(records.price.min()),
               "median": float(records.price.median()), "max": int(records.price.max()),
               "missing_predictors": {key: int(v) for key, v in records[FEATURES].isna().sum().items()}}
    (output / "quality.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    template = (ROOT / "src" / "dashboard.html").read_text(encoding="utf-8")
    payload = records[["model", "price", "seats"]].sort_values("price").to_json(orient="records", force_ascii=False)
    (output / "dashboard.html").write_text(template.replace("__CATALOGUE__", payload.replace("<", "\\u003c")), encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "reports")
    args = parser.parse_args()
    print(json.dumps(build(args.csv, args.output), ensure_ascii=True))

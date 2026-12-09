"""Out-of-time validation on the six available anonymised attrition reason codes."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, recall_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SIGNALS = [f"dig_{i}" for i in range(1, 12)]
CODES = list(range(6))
TRAIN = {f"period_{i}" for i in range(1, 6)}
HOLDOUT = "period_6"


def align(digital, universe):
    labels = pd.read_csv(universe, usecols=["ID", "period", "attrition"])
    if (labels["ID"].isna().any() or labels["ID"].duplicated().any()
            or not set(labels["attrition"].unique()).issubset(CODES)
            or set(labels["period"].unique()) != TRAIN | {HOLDOUT}):
        raise ValueError("Unexpected keys, outcome codes or label periods.")
    eligible = TRAIN | {HOLDOUT}
    segments = []
    with pd.read_csv(digital, chunksize=100_000, usecols=["ID", "period", "month", *SIGNALS]) as chunks:
        for part in chunks:
            block = part.loc[(part.month == 11) & part.period.isin(eligible),
                             ["ID", "period", *SIGNALS]]
            if not block.empty:
                segments.append(block)
    if not segments:
        raise ValueError("No month 11 digital history in labelled periods.")
    observed = pd.concat(segments, ignore_index=True)
    joined = labels.merge(observed, on=["ID", "period"], how="left", validate="one_to_one", indicator=True)
    joined["source_record"] = joined.pop("_merge").eq("both").astype(int)
    return joined.drop(columns="ID")


def evaluate(joined):
    train = joined.period.isin(TRAIN)
    features = [*SIGNALS, "source_record"]
    x_train = joined.loc[train, features].replace([np.inf, -np.inf], np.nan)
    x_test = joined.loc[~train, features].replace([np.inf, -np.inf], np.nan)
    y_train, y_test = joined.loc[train, "attrition"], joined.loc[~train, "attrition"]
    candidates = {
        "majority": DummyClassifier(strategy="most_frequent"),
        "balanced_logistic": make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                LogisticRegression(max_iter=500, class_weight="balanced", random_state=7))
    }
    result = {"input_month": 11, "input_relative_to_extraction": "t-1",
              "train_periods": sorted(TRAIN), "validation_period": HOLDOUT,
              "training_rows": int(train.sum()), "validation_rows": int((~train).sum()),
              "train_digital_coverage": float(joined.loc[train, "source_record"].mean()),
              "validation_digital_coverage": float(joined.loc[~train, "source_record"].mean()), "models": {}}
    for name, model in candidates.items():
        model.fit(x_train, y_train)
        pred = model.predict(x_test)
        result["models"][name] = {
            "accuracy": float(accuracy_score(y_test, pred)),
            "macro_f1": float(f1_score(y_test, pred, labels=CODES, average="macro", zero_division=0)),
            "recall_by_code": recall_score(y_test, pred, labels=CODES, average=None, zero_division=0).tolist(),
            "confusion_matrix_actual_by_predicted": confusion_matrix(y_test, pred, labels=CODES).tolist()
        }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("digital", type=Path)
    parser.add_argument("universe_train", type=Path)
    parser.add_argument("--output", type=Path, default=Path("attrition_validation.json"))
    args = parser.parse_args()
    result = evaluate(align(args.digital, args.universe_train))
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: {"macro_f1":v["macro_f1"], "accuracy":v["accuracy"]} for k,v in result["models"].items()}))

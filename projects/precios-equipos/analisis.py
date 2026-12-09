"""Back-test price estimation on product families held out in their entirety."""
import argparse, json
from pathlib import Path
import pandas as pd
import numpy as np
from sklearn.compose import ColumnTransformer,TransformedTargetRegressor
from sklearn.dummy import DummyRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error,root_mean_squared_error,r2_score
from sklearn.model_selection import LeaveOneGroupOut,cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder,StandardScaler

def run(path):
    df=pd.read_csv(path).drop_duplicates()
    df.columns=df.columns.str.strip().str.lower()
    num=["ram(gb)","storage(gb)","processor speed(ghz)","weight","display size(inch)"]
    cat=["brand","touch","color"]
    X=df[num+cat].copy()
    X[num]=X[num].apply(pd.to_numeric,errors="coerce")
    y=pd.to_numeric(df["price(rs)"],errors="raise")
    groups=df["item id"]
    if y.isna().any() or groups.isna().any() or groups.nunique()<2: raise ValueError("Target or group unavailable")
    prep=ColumnTransformer([("numeric",make_pipeline(SimpleImputer(strategy="median"),StandardScaler()),num),
                            ("category",make_pipeline(SimpleImputer(strategy="most_frequent"),OneHotEncoder(handle_unknown="ignore")),cat)])
    candidates={"median":DummyRegressor(strategy="median"),"ridge":make_pipeline(prep,Ridge(alpha=4))}
    results={}
    for label,model in candidates.items():
        predicted=cross_val_predict(model,X,y,groups=groups,cv=LeaveOneGroupOut())
        results[label]={"mae":round(mean_absolute_error(y,predicted),2),"rmse":round(root_mean_squared_error(y,predicted),2),"r2":round(r2_score(y,predicted),3)}
    return {"rows":len(df),"held_out_groups":int(groups.nunique()),"metrics":results,"missing_numeric":X[num].isna().sum().to_dict()}
if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("csv",type=Path);ap.add_argument("--output",type=Path,default=Path(__file__).parent/"results.json");a=ap.parse_args()
    a.output.write_text(json.dumps(run(a.csv),indent=2),encoding="utf-8")

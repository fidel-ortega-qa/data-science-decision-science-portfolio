"""Describe the association between games played and career indicators in the local file."""
from pathlib import Path
import argparse,json
import pandas as pd
def run(path):
    df=pd.read_csv(path,usecols=["G","AST","PTS","TRB"])
    data=df.apply(pd.to_numeric,errors="coerce")
    out={}
    for key in ["AST","PTS","TRB"]:
        valid=data[["G",key]].dropna()
        out[key]={"pairs":len(valid),"pearson_g":round(float(valid["G"].corr(valid[key])),4),"median":float(valid[key].median())}
    return {"rows":len(data),"indicators":out,"missing":data.isna().sum().to_dict()}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("csv",type=Path);p.add_argument("--output",type=Path,default=Path(__file__).parent/"results.json");a=p.parse_args()
    a.output.write_text(json.dumps(run(a.csv),indent=2),encoding="utf-8")

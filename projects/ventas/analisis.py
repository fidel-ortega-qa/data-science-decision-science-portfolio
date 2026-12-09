"""Aggregate historical practice sales without exposing invoice numbers."""
import argparse,csv,json
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path

def run(path):
    months=defaultdict(list); invoices=set()
    with path.open(encoding="utf-8-sig",newline="") as f:
        for row in csv.DictReader(f):
            identifier=row["numero_facrura"].strip()
            if not identifier or identifier in invoices: raise ValueError("Missing or duplicated invoice")
            invoices.add(identifier)
            date=datetime.strptime(row["fecha_compra"],"%d-%m-%Y")
            months[date.strftime("%Y-%m")].append(Decimal(row["monto_total"]))
    return [{"month":m,"invoices":len(v),"total":str(sum(v)),"average":str(round(sum(v)/len(v),2))} for m,v in sorted(months.items())]
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("csv",type=Path);p.add_argument("--output",type=Path,default=Path(__file__).parent/"results.json");a=p.parse_args()
    a.output.write_text(json.dumps(run(a.csv),indent=2),encoding="utf-8")

"""Audit a bill of quantities and export shares and scenarios without client identifiers."""
from argparse import ArgumentParser
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import json
from openpyxl import load_workbook

def estimate(items, discount):
    costs = [Decimal(str(q)) * Decimal(str(rate)) for q, rate in items]
    if not costs or any(v < 0 for v in costs) or sum(costs) <= 0:
        raise ValueError("A positive budget with nonnegative line items is required.")
    if not Decimal(0) <= discount <= Decimal(1):
        raise ValueError("Discount must be in [0,1].")
    base = sum(costs)
    discounted = sum(q * (Decimal(1)-discount) for q in costs)
    share = max(costs) / base
    return {"line_items":len(costs),"largest_share_pct":round(float(100*share),2),
            "baseline_index":100.0,"uniform_discount_index":round(float(100*discounted/base),2),
            "largest_line_plus_10pct_index":round(float(100*(1+share*Decimal(".10"))),2)}

def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("xlsx",type=Path)
    parser.add_argument("--output",type=Path,default=Path(__file__).parent/"results.json")
    args=parser.parse_args()
    wb=load_workbook(args.xlsx,read_only=True,data_only=False)
    try:
        rows=iter(wb["Presupuesto"].values)
        header=list(next(rows))
        qi,pi=header.index("CANTIDAD"),header.index("P.U. ORIGINAL")
        items=[(r[qi],r[pi]) for r in rows if r[0] is not None and isinstance(r[qi],(float,int)) and isinstance(r[pi],(float,int))]
    finally: wb.close()
    result=estimate(items,Decimal(".10"))
    args.output.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(result)
if __name__=="__main__": main()

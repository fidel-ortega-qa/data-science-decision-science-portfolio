"""Validate correlations between BI artifacts without invoking a desktop engine."""
import csv
import io
import json
import math
import re
import sqlite3
import zipfile
from contextlib import closing
from xml.etree import ElementTree as ET

from build_reports import CASE, LABELS, PBI, RESULTS, SIGNALS, TAB

def check():
    with closing(sqlite3.connect(RESULTS / "activity.sqlite")) as db:
        means={(m,s):v for m,s,v in db.execute("SELECT month,signal,mean_value FROM v_monthly")}
        expected={(int(p.split("_")[1]),m):n for p,m,n in db.execute("SELECT period,month,records FROM fact_group")}
    with zipfile.ZipFile(TAB / "Actividad-digital.twbx") as package:
        assert package.testzip() is None
        tree=ET.fromstring(package.read("Actividad-digital.twb"))
        connection=tree.find(".//connection")
        path=connection.get("directory")+"/"+connection.get("filename")
        rows=list(csv.DictReader(io.StringIO(package.read(path).decode("utf-8"))))
        assert len(rows)==12
        for row in rows:
            for sig in SIGNALS:
                assert math.isclose(float(row[sig]),means[int(row["month"]),sig])
        sheets={x.get("name") for x in tree.findall(".//worksheet")}
        zones={x.get("name") for x in tree.findall(".//dashboard//zone") if x.get("name")}
        assert zones==sheets=={LABELS[x] for x in SIGNALS}
    doc=json.loads((PBI/"Actividad.pbip").read_text(encoding="utf-8"))
    report=PBI/doc["artifacts"][0]["report"]["path"]
    definition=json.loads((report/"definition.pbir").read_text(encoding="utf-8"))
    semantic=report/definition["datasetReference"]["byPath"]["path"]
    table=json.loads((semantic/"model.bim").read_text(encoding="utf-8"))["model"]["tables"][0]
    cols={x["name"] for x in table["columns"]}
    measures={x["name"] for x in table["measures"]}
    assert table["measures"][0]["expression"]=="SUM('Actividad'[Registros])"
    m="\n".join(table["partitions"][0]["source"]["expression"])
    imported={(int(p),int(m)):int(n) for p,m,n in re.findall(r"\{(\d+), (\d+), (\d+)\}",m)}
    assert expected==imported
    visuals=list(report.rglob("visual.json"))
    assert len(visuals)==2
    for v in visuals:
        j=json.loads(v.read_text(encoding="utf-8"))["visual"]["query"]["queryState"]
        for role,typ,available in [("Category","Column",cols),("Y","Measure",measures)]:
            item=j[role]["projections"][0]["field"][typ]
            assert item["Property"] in available
            assert item["Expression"]["SourceRef"]["Entity"]==table["name"]
    for f in report.rglob("*.json"):
        json.loads(f.read_text(encoding="utf-8"))
    html=(CASE/"Actividad-digital.html").read_text(encoding="utf-8")
    series=json.loads(re.search(r"const data=(.*?), names=",html).group(1))
    assert set(series)==set(LABELS)
    for sig, vals in series.items():
        assert len(vals)==12
        for i,v in enumerate(vals,1):
            assert math.isclose(v,means[i,sig],abs_tol=.0000051)
    print("OK: Tableau ZIP/XML, sheet references and 36 means; Power BI model, pages, 2 visual references and 108 rows; HTML 132 values.")


if __name__=="__main__":
    check()

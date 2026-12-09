"""Build portable BI products using aggregate results only (Python standard library)."""
import csv
import json
import sqlite3
import zipfile
from contextlib import closing
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, ElementTree

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "warehouse"
TAB = ROOT / "tableau"
PBI = ROOT / "power-bi"
CASE = ROOT / "html"
LABELS = {
    "dig_1": "Duración mediana de sesión", "dig_2": "Acciones por sesión",
    "dig_3": "Secciones distintas por sesión", "dig_4": "Intervalo máximo entre visitas",
    "dig_5": "Intervalo promedio entre visitas", "dig_6": "Antigüedad en plataforma",
    "dig_7": "Visitas a cuentas", "dig_8": "Inicios de sesión",
    "dig_9": "Visitas a posición global", "dig_10": "Visitas a tarjetas", "dig_11": "Visitas"
}
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/"
SIGNALS = ("dig_2", "dig_8", "dig_10")


def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def schema(family, version="1.0.0"):
    return {"$schema": SCHEMA + family + "/" + version + "/schema.json"}


def tableau(monthly):
    TAB.mkdir(parents=True, exist_ok=True)
    data = TAB / "Data"
    data.mkdir(exist_ok=True)
    csv_file = data / "senales.csv"
    with csv_file.open("w", encoding="utf-8", newline="") as stream:
        w = csv.writer(stream)
        w.writerow(["month", *SIGNALS])
        values = {(row["month"], row["signal"]):row["mean_value"] for row in monthly}
        for month in range(1, 13):
            w.writerow([month, *[values[month, sig] for sig in SIGNALS]])
    node = SubElement
    wb = Element("workbook", {"original-version":"10.5", "source-platform":"win", "version":"10.5",
                              "xmlns:user":"http://www.tableausoftware.com/xml/user"})
    ds = node(node(wb,"datasources"), "datasource", {"caption":"Señales digitales", "inline":"true",
                                                     "name":"digital", "version":"10.5"})
    con = node(ds, "connection", {"class":"textscan", "directory":"Data", "filename":"senales.csv",
                                   "password":"", "server":"", "separator":",", "header":"yes"})
    node(con, "relation", {"name":"senales","table":"[senales#csv]","type":"table"})
    fields = {"month":{"caption":"Mes relativo","datatype":"integer","role":"dimension","type":"ordinal"}}
    for sig in SIGNALS:
        fields[sig] = {"caption":LABELS[sig],"datatype":"real","role":"measure","type":"quantitative"}
    for field, attrs in fields.items():
        node(ds,"column", {"name":f"[{field}]", **attrs})
    sheets = node(wb, "worksheets")
    for sig in SIGNALS:
        sheet = node(sheets, "worksheet", {"name":LABELS[sig]})
        node(sheet, "title").append(Element("formatted-text"))
        table = node(sheet,"table")
        view = node(table,"view")
        node(node(view,"datasources"),"datasource",{"caption":"Señales digitales","name":"digital"})
        dep = node(view,"datasource-dependencies", {"datasource":"digital"})
        for field in ("month",sig):
            node(dep,"column", {"name":f"[{field}]",**fields[field]})
        for field,deriv,suffix,kind,tag in [("month","None","ok","ordinal","none"),(sig,"Avg","qk","quantitative","avg")]:
            node(dep,"column-instance",{"column":f"[{field}]","derivation":deriv,
                    "name":f"[{tag}:{field}:{suffix}]","pivot":"key","type":kind})
        node(view,"aggregation", {"value":"true"})
        pane = node(node(table,"panes"),"pane",{"selection-relaxation-option":"selection-relaxation-allow"})
        node(pane,"mark",{"class":"Line"})
        node(table,"rows").text = f"[digital].[avg:{sig}:qk]"
        node(table,"cols").text = "[digital].[none:month:ok]"
    dash = node(node(wb,"dashboards"),"dashboard", {"name":"Actividad digital"})
    node(dash,"size", {"sizing-mode":"fixed","maxheight":"720","maxwidth":"1000","minheight":"720","minwidth":"1000"})
    zones = node(dash,"zones")
    outer = node(zones,"zone",{"h":"100000","id":"1","type-v2":"layout-basic","w":"100000","x":"0","y":"0"})
    for i,sig in enumerate(SIGNALS):
        node(outer,"zone",{"h":"32000","id":str(i+2),"name":LABELS[sig],"w":"96000","x":"2000","y":str(i*33000+500)})
    twb = TAB / "Actividad-digital.twb"
    ElementTree(wb).write(twb, encoding="utf-8", xml_declaration=True)
    with zipfile.ZipFile(TAB / "Actividad-digital.twbx","w",zipfile.ZIP_DEFLATED) as pack:
        pack.write(twb, twb.name)
        pack.write(csv_file,"Data/senales.csv")


def power_bi(groups):
    report = PBI / "Actividad.Report"
    sem = PBI / "Actividad.SemanticModel"
    dump(PBI / "Actividad.pbip", {**schema("pbip/pbipProperties"), "version":"1.0",
                                   "artifacts":[{"report":{"path":"Actividad.Report"}}],
                                   "settings":{"enableAutoRecovery":True}})
    dump(report / "definition.pbir", {**schema("report/definitionProperties","2.0.0"),
        "version":"4.0","datasetReference":{"byPath":{"path":"../Actividad.SemanticModel"}}})
    dump(sem / "definition.pbism", {"version":"1.0","settings":{}})
    folder = report / "definition"
    dump(folder / "version.json",{**schema("report/definition/versionMetadata"),"version":"2.0.0"})
    dump(folder / "report.json",{**schema("report/definition/report","2.0.0"),"themeCollection":{}})
    page_id = "a1b2c3d4e5f607182930"
    page = folder / "pages" / page_id
    dump(folder / "pages/pages.json",{**schema("report/definition/pagesMetadata"),
                                       "pageOrder":[page_id],"activePageName":page_id})
    dump(page / "page.json",{**schema("report/definition/page","1.0.0"),"name":page_id,
            "displayName":"Volumen de registros","displayOption":"FitToPage","width":1280,"height":720})
    table_name = "Actividad"
    def field(name, kind):
        return {"field":{kind:{"Expression":{"SourceRef":{"Entity":table_name}},"Property":name}},
                "queryRef":f"{table_name}.{name}","nativeQueryRef":name}
    for sequence, (name, category, y_pos) in enumerate([
            ("b1b2c3d4e5f607182931", "Periodo", 18), ("c1b2c3d4e5f607182932", "Mes relativo", 360)
            ],1):
        states = {"Category":{"projections":[field(category, "Column")]},
                  "Y":{"projections":[field("Total registros", "Measure")]}}
        dump(page / "visuals" / name / "visual.json", {**schema("report/definition/visualContainer","2.1.0"),
             "name": name,"position":{"x":24,"y":y_pos,"z":sequence*1000,"height":325,"width":1230,"tabOrder":sequence},
             "visual":{"visualType":"clusteredColumnChart","query":{"queryState":states}}})
    lines = ["let", '    Rows = #table({"Periodo", "Mes relativo", "Registros"}, {']
    parts = ["        {%d, %d, %d}" % (int(p.split("_")[1]),m,n) for p,m,n in groups]
    lines += [",\n".join(parts), "    }),", '    Typed = Table.TransformColumnTypes(Rows, {{"Periodo", Int64.Type},{"Mes relativo", Int64.Type},{"Registros", Int64.Type}})',"in","    Typed"]
    cols = [{"name":n,"dataType":"int64","sourceColumn":n,"summarizeBy":"none" if n!="Registros" else "sum"}
            for n in ["Periodo","Mes relativo","Registros"]]
    dump(sem / "model.bim",{"name":"Actividad","compatibilityLevel":1567,"model":{"culture":"es-MX",
        "defaultPowerBIDataSourceVersion":"powerBI_V3","tables":[{"name":table_name,"columns":cols,
        "partitions":[{"name":table_name,"mode":"import","source":{"type":"m","expression":lines}}],
        "measures":[{"name":"Total registros","expression":"SUM('Actividad'[Registros])","formatString":"#,0"}]}]}})


def html_dashboard(monthly):
    template = Path(__file__).with_name("dashboard.template.html").read_text(encoding="utf-8")
    payload = {sig:[round(r["mean_value"],5) for r in monthly if r["signal"]==sig] for sig in LABELS}
    content = template.replace("{{DATA}}",json.dumps(payload)).replace("{{LABELS}}",json.dumps(LABELS,ensure_ascii=False))
    (CASE/"Actividad-digital.html").write_text(content,encoding="utf-8")


if __name__=="__main__":
    with closing(sqlite3.connect(RESULTS/"activity.sqlite")) as db:
        db.row_factory = sqlite3.Row
        monthly = db.execute("SELECT * FROM v_monthly ORDER BY month,signal").fetchall()
        groups = db.execute("SELECT period,month,records FROM fact_group ORDER BY period,month").fetchall()
    tableau(monthly)
    power_bi(groups)
    html_dashboard(monthly)

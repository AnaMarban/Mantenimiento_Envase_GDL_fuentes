"""Agrega al catálogo de equipos de la página los datos de SAP que vienen en la exportación original
(Worksheet in Basis): Centro de coste, Centro planif., Ce. emplazamiento y Nº identif. técnica.
Uso:  python herramientas/sap/datos_sap.py <exportación de SAP .xlsx>
El número de equipo, el campo clasificador, la denominación y la ubicación técnica que ya tiene la página no se tocan."""
import json, sys
from pathlib import Path
import openpyxl

R = Path(__file__).resolve().parents[2]
SEED = R / "programas/programa/datos/seed.json"
CAMPOS = ["Centro coste", "Centro planif.", "Ce.emplazam.", "NºIdentif.técn."]

ws = openpyxl.load_workbook(sys.argv[1], read_only=True, data_only=True).active
filas = list(ws.iter_rows(values_only=True))
enc = [str(h or "").strip() for h in filas[0]]
ix = {c: enc.index(c) for c in CAMPOS + ["Equipo"]}
X = {str(r[ix["Equipo"]]).strip(): r for r in filas[1:] if r[ix["Equipo"]]}

seed = json.loads(SEED.read_text(encoding="utf-8"))
sin = []
for c in seed["cat"]:
    r = X.get(c[0])
    del c[7:]
    if r is None:
        sin.append(c[0]); c.extend([""] * 4); continue
    c.extend(str(r[ix[k]] or "").strip() for k in CAMPOS)
SEED.write_text(json.dumps(seed, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(f"{len(seed['cat']) - len(sin)} equipos con datos de SAP" + (f"; sin coincidencia: {', '.join(sin)}" if sin else ""))

"""Genera evidencias/index.html: visor local de las corridas de pruebas (pytest, Newman y Locust).

Uso:  python generar_visor.py        (desde evidencias/; luego abrir index.html con doble clic)
Solo lee los archivos originales y arma tablas y enlaces; no modifica ni copia ningún reporte.
"""

import csv
import html
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
TIPOS = {"corridas": "pytest (unitarias, integración, funcionales)", "postman": "Newman (Postman)", "carga": "Locust (carga y concurrencia)"}
EXT = {".html": "HTML", ".log": "log", ".xml": "XML", ".json": "JSON", ".csv": "CSV", ".txt": "txt", ".md": "md"}


def tabla(csv_path: Path) -> str:
    texto = csv_path.read_text(encoding="utf-8-sig")
    delim = ";" if texto.splitlines()[0].count(";") > texto.splitlines()[0].count(",") else ","
    filas = list(csv.reader(texto.splitlines(), delimiter=delim))
    if not filas:
        return ""
    cab = "".join(f"<th>{html.escape(c)}</th>" for c in filas[0])
    cuerpo = ""
    for f in filas[1:]:
        malo = any(c.strip() not in ("0", "0.0", "0.00", "") and h.strip().lower() in ("fallidas", "errores", "failures", "fallas") for h, c in zip(filas[0], f))
        cuerpo += f"<tr class='{'mal' if malo else ''}'>" + "".join(f"<td>{html.escape(c)}</td>" for c in f) + "</tr>"
    return f"<table><tr>{cab}</tr>{cuerpo}</table>"


def enlaces(sesion: Path) -> str:
    out = ""
    carpetas = sorted({p.parent for p in sesion.rglob("*") if p.is_file() and p.suffix in EXT} | {sesion}, key=str)
    for c in carpetas:
        archivos = sorted(p for p in c.iterdir() if p.is_file() and p.suffix in EXT)
        if c != sesion and (c / "htmlcov" / "index.html").exists():
            archivos.append(c / "htmlcov" / "index.html")
        if not archivos:
            continue
        rel = c.relative_to(sesion)
        chips = "".join(
            f"<a href='{p.relative_to(RAIZ).as_posix()}'>{html.escape(p.relative_to(c).as_posix())}</a>" for p in archivos
        )
        out += f"<div class='run'><b>{html.escape(str(rel) if str(rel) != '.' else '(general)')}</b><div class='chips'>{chips}</div></div>"
    return out


def main() -> None:
    cuerpo = ""
    for carpeta, titulo in TIPOS.items():
        base = RAIZ / carpeta
        if not base.is_dir():
            cuerpo += f"<h2>{titulo}</h2><p class='vacio'>Sin corridas todavía.</p>"
            continue
        cuerpo += f"<h2>{titulo}</h2>"
        for sesion in sorted((d for d in base.iterdir() if d.is_dir()), reverse=True):
            resumen = sesion / "resumen.csv"
            cuerpo += f"<details open><summary>{html.escape(sesion.name)}</summary>"
            cuerpo += tabla(resumen) if resumen.exists() else "<p class='vacio'>Sin resumen.csv (corrida en curso o incompleta).</p>"
            cuerpo += enlaces(sesion) + "</details>"
    pagina = f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Evidencias de pruebas - MetriK</title>
<style>
body{{font:15px system-ui,sans-serif;margin:2rem auto;max-width:1100px;padding:0 1rem;color:#222}}
h1{{margin-bottom:.2rem}} h2{{margin-top:2rem;border-bottom:2px solid #ddd;padding-bottom:.2rem}}
details{{margin:1rem 0;padding:.6rem 1rem;border:1px solid #ddd;border-radius:8px}} summary{{cursor:pointer;font-weight:600}}
table{{border-collapse:collapse;margin:.8rem 0;width:100%}} th,td{{border:1px solid #ddd;padding:.3rem .6rem;text-align:right}}
th{{background:#f4f4f4}} td:first-child,th:first-child{{text-align:left}} tr.mal td{{background:#fde8e8}}
.run{{margin:.5rem 0}} .chips a{{display:inline-block;margin:.15rem .3rem .15rem 0;padding:.1rem .5rem;background:#eef3ff;border-radius:10px;text-decoration:none;color:#1a4fb4;font-size:13px}}
.vacio{{color:#888}}
</style></head><body><h1>Evidencias de pruebas</h1>
<p class="vacio">Los reportes son los originales de cada herramienta; las filas en rojo tienen fallas o errores.</p>{cuerpo}</body></html>"""
    (RAIZ / "index.html").write_text(pagina, encoding="utf-8")
    print("Visor generado:", RAIZ / "index.html")


main()

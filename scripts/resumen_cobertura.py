"""Resume un coverage.xml (pytest-cov con --cov-branch) por módulo: cobertura de línea y de rama.

Uso:  python scripts/resumen_cobertura.py <carpeta con coverage.xml> [--titulo "texto"]
Escribe <carpeta>/resumen.md con la tabla de todos los módulos, el foco en los módulos críticos
(geometría, suavizado, GPS, escala y DXF) y las líneas/ramas sin cubrir de esos módulos.
Solo lee el XML original: no ejecuta pruebas ni modifica nada más.
"""

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

CRITICOS = {
    "Geometría": ["services/geometry.py"],
    "Suavizado (RDP, ortogonalización, cierre)": ["services/smoothing.py"],
    "GPS": ["services/gps.py", "services/gps_core.py", "services/gps_precision.py", "services/gps_reference.py"],
    "Escala": ["services/scale.py"],
    "DXF": ["services/dxf_export.py", "services/dxf_import.py", "services/raw_trace.py"],
}


def _pct(rate: str | None) -> str:
    return f"{float(rate) * 100:.1f} %" if rate is not None else "—"


def leer(xml_path: Path) -> dict[str, dict]:
    root = ET.parse(xml_path).getroot()
    modulos: dict[str, dict] = {}
    for cls in root.iter("class"):
        nombre = cls.get("filename", "").replace("\\", "/")
        lineas = cls.findall("./lines/line")
        sin_linea = [int(ln.get("number")) for ln in lineas if ln.get("hits") == "0"]
        ramas_faltan = []
        ramas_total = ramas_cubiertas = 0
        for ln in lineas:
            if ln.get("branch") == "true":
                cubiertas, total = (int(x) for x in ln.get("condition-coverage").split("(")[1].rstrip(")").split("/"))
                ramas_total += total
                ramas_cubiertas += cubiertas
                if cubiertas < total:
                    ramas_faltan.append((int(ln.get("number")), ln.get("missing-branches") or "", f"{cubiertas}/{total}"))
        modulos[nombre] = {
            "lineas": len(lineas),
            "lineas_ok": len(lineas) - len(sin_linea),
            "ramas": ramas_total,
            "ramas_ok": ramas_cubiertas,
            "linea_rate": cls.get("line-rate"),
            "rama_rate": (ramas_cubiertas / ramas_total) if ramas_total else None,
            "sin_linea": sorted(sin_linea),
            "ramas_faltan": sorted(ramas_faltan),
        }
    return modulos


def _fila(nombre: str, m: dict) -> str:
    rama = f"{m['rama_rate'] * 100:.1f} %" if m["rama_rate"] is not None else "—"
    return f"| `{nombre}` | {m['lineas_ok']}/{m['lineas']} | {_pct(m['linea_rate'])} | {m['ramas_ok']}/{m['ramas']} | {rama} |"


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    carpeta = Path(args[0])
    titulo = args[args.index("--titulo") + 1] if "--titulo" in args else "Cobertura de caja blanca"
    mods = leer(carpeta / "coverage.xml")
    raiz = ET.parse(carpeta / "coverage.xml").getroot()

    out = [f"# {titulo}", ""]
    out.append(
        f"Total del paquete `app/`: línea **{_pct(raiz.get('line-rate'))}**, rama **{_pct(raiz.get('branch-rate'))}** "
        f"(`{raiz.get('lines-covered')}/{raiz.get('lines-valid')}` líneas, `{raiz.get('branches-covered')}/{raiz.get('branches-valid')}` ramas). "
        "`app/main.py` está excluido en `pyproject.toml`."
    )
    out += ["", "## Módulos críticos", "", "| Módulo | Líneas cubiertas | Línea | Ramas cubiertas | Rama |", "|---|---|---|---|---|"]
    for grupo, archivos in CRITICOS.items():
        out.append(f"| **{grupo}** | | | | |")
        for a in archivos:
            if a in mods:
                out.append(_fila(a, mods[a]))
    out += ["", "## Sin cubrir en los módulos críticos", ""]
    hay = False
    for grupo, archivos in CRITICOS.items():
        for a in archivos:
            m = mods.get(a)
            if not m or (not m["sin_linea"] and not m["ramas_faltan"]):
                continue
            hay = True
            out.append(f"- `{a}`")
            if m["sin_linea"]:
                out.append(f"  - líneas: {', '.join(map(str, m['sin_linea']))}")
            for n, falta, cubiertas in m["ramas_faltan"]:
                out.append(f"  - rama en línea {n}: {cubiertas} cubiertas" + (f" (falta ir a {falta})" if falta else ""))
    if not hay:
        out.append("Todas las líneas y ramas de los módulos críticos están cubiertas.")
    out += ["", "## Todos los módulos", "", "| Módulo | Líneas cubiertas | Línea | Ramas cubiertas | Rama |", "|---|---|---|---|---|"]
    out += [_fila(n, m) for n, m in sorted(mods.items()) if m["lineas"]]
    (carpeta / "resumen.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"Escrito {carpeta / 'resumen.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

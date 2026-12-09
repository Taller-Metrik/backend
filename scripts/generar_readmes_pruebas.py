"""Genera las secciones automáticas del README.md de cada tipo de prueba y copia sus resultados.

Cada tipo de prueba tiene su carpeta con README.md (Escenario, Datos técnicos, Código de prueba, Salidas),
el código de prueba y resultados/ con los reportes ORIGINALES de las corridas. Las secciones marcadas con
<!-- AUTO-GENERATED:… --> se escriben desde el código y desde resultados/; el resto del README (el escenario)
se escribe a mano y este script no lo toca.

Uso (desde backend/, solo biblioteca estándar):
    # 1) copiar los reportes de una corrida (scripts/correr_pruebas.sh, correr_postman.sh o correr_carga.sh)
    python scripts/generar_readmes_pruebas.py --copiar unitarias=../evidencias/corridas/<carpeta>
    # 2) volver a generar las secciones automáticas de todos los README
    python scripts/generar_readmes_pruebas.py

Tipos: unitarias, integracion, funcionales (pytest), postman (Postman/Newman) y carga (Locust).
"""

import argparse
import json
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]

TIPOS = {
    "unitarias": {
        "carpeta": "tests/unit",
        "clase": "pytest",
        "base": "SQLite en memoria (sin servidor)",
        "comando": "scripts/correr_pruebas.sh -n 3 -g unitarias -d sqlite",
    },
    "integracion": {
        "carpeta": "tests/integration",
        "clase": "pytest",
        "base": "PostgreSQL 16 desechable en Docker",
        "comando": "scripts/correr_pruebas.sh -n 3 -g integracion -d postgres",
    },
    "funcionales": {
        "carpeta": "tests/functional",
        "clase": "pytest",
        "base": "PostgreSQL 16 desechable en Docker",
        "comando": "scripts/correr_pruebas.sh -n 3 -g funcionales -d postgres",
    },
    "postman": {
        "carpeta": "pruebas/postman",
        "clase": "postman",
        "base": "API (imagen del Dockerfile) + PostgreSQL 16, docker-compose.pruebas.yml",
        "comando": "scripts/correr_postman.sh -n 5",
    },
    "carga": {
        "carpeta": "pruebas/locust",
        "clase": "locust",
        "base": "API (imagen del Dockerfile) + PostgreSQL 16, docker-compose.pruebas.yml",
        "comando": "scripts/correr_carga.sh",
    },
}

# Archivos que se copian de cada corrida (los JSON de Newman, el historial de Locust y htmlcov/ pesan
# decenas de MB y repiten lo que ya está en estos archivos).
COPIAR = {
    "pytest": {
        "raiz": ["resumen.md", "resumen.csv", "entorno.txt"],
        "run": ["junit.xml", "pytest.log", "entorno.txt"],
        "run1": ["coverage.xml"],
    },
    "postman": {
        "raiz": ["resumen.md", "resumen.csv"],
        "run": [
            "junit-integracion-e2e.xml",
            "junit-caja-negra.xml",
            "integracion-e2e.log",
            "caja-negra.log",
            "entorno.txt",
        ],
        "run1": ["integracion-e2e.html", "caja-negra.html"],
    },
    "locust": {
        "raiz": ["resumen.md", "resumen.csv"],
        "run": [
            "locust_stats.csv",
            "locust_failures.csv",
            "locust_exceptions.csv",
            "recursos.csv",
            "entorno.txt",
            "locust.log",
        ],
        "run1": ["reporte.html"],
    },
}


# ------------------------------------------------------------------------------------------ copia


def copiar(tipo: str, origen: Path) -> None:
    cfg = TIPOS[tipo]
    reglas = COPIAR[cfg["clase"]]
    destino = BACKEND / cfg["carpeta"] / "resultados"
    if destino.exists():
        shutil.rmtree(destino)
    destino.mkdir(parents=True)
    for nombre in reglas["raiz"]:
        if (origen / nombre).exists():
            shutil.copy2(origen / nombre, destino / nombre)
    if (origen / "capturas").is_dir():
        shutil.copytree(origen / "capturas", destino / "capturas")
    for run in sorted(origen.rglob("run-*")):
        if not run.is_dir() or "interrumpida" in run.name:
            continue
        rel = run.relative_to(origen)
        (destino / rel).mkdir(parents=True, exist_ok=True)
        nombres = reglas["run"] + (reglas["run1"] if run.name == "run-1" else [])
        for nombre in nombres:
            if (run / nombre).exists():
                shutil.copy2(run / nombre, destino / rel / nombre)
    (destino / "origen.txt").write_text(
        f"Copiado por scripts/generar_readmes_pruebas.py desde la corrida: {origen.name}\n", encoding="utf-8"
    )
    print(f"{tipo}: resultados copiados de {origen.name}")


# ------------------------------------------------------------------------------------------ lectura


def leer(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace") if p and p.exists() else ""


def entorno(resultados: Path) -> dict:
    """Versiones y fecha desde el entorno.txt de la corrida (o de su primera corrida)."""
    run1 = next(iter(sorted(resultados.rglob("run-1/entorno.txt"))), None)
    txt = leer(resultados / "entorno.txt") + "\n" + leer(run1)
    d = {}
    for clave, patron in {
        "python": r"Python (\d[\d.]+)",
        "pytest": r"pytest==([\d.]+)",
        "pytest-cov": r"pytest-cov==([\d.]+)",
        "fastapi": r"fastapi==([\d.]+)",
        "sqlalchemy": r"SQLAlchemy==([\d.]+)",
        "node": r"node: (v[\d.]+)",
        "newman": r"newman: ([\d.]+)",
        "docker": r"docker: Docker version ([\d.]+)",
        "fecha": r"(?:inicio|fecha): (\d{4}-\d\d-\d\d)",
        "commit": r"commit: ([0-9a-f]{7,40})",
    }.items():
        m = re.search(patron, txt, re.IGNORECASE)
        if m:
            d[clave] = m.group(1)
    origen = leer(resultados / "origen.txt")
    m = re.search(r"_([0-9a-f]{7})(?:_|\s|$)", origen)
    if m and "commit" not in d:
        d["commit"] = m.group(1)
    if "fecha" not in d:
        m = re.search(r"corrida: (\d{4})-?(\d\d)-?(\d\d)", origen)
        if m:
            d["fecha"] = "-".join(m.groups())
    d["corridas"] = len([r for r in resultados.rglob("run-*") if r.is_dir()])
    return d


def tabla(filas: list[list[str]]) -> str:
    cab, *resto = filas
    lineas = ["| " + " | ".join(cab) + " |", "| " + " | ".join("---" for _ in cab) + " |"]
    lineas += ["| " + " | ".join(str(c) for c in f) + " |" for f in resto]
    return "\n".join(lineas)


# ------------------------------------------------------------------------------------------ secciones


def seccion_datos(tipo: str, res: Path) -> str:
    cfg, e = TIPOS[tipo], entorno(res)
    filas = [["Dato", "Valor"]]
    if cfg["clase"] == "pytest":
        filas += [
            [
                "Herramienta",
                f"pytest {e.get('pytest', '?')} · pytest-asyncio · pytest-cov {e.get('pytest-cov', '?')}",
            ],
            [
                "Lenguaje y entorno",
                f"Python {e.get('python', '?')} en Docker (python:3.12-slim, igual que el CI)",
            ],
            ["Sistema probado", f"FastAPI {e.get('fastapi', '?')} · SQLAlchemy {e.get('sqlalchemy', '?')}"],
        ]
    elif cfg["clase"] == "postman":
        filas += [
            ["Herramienta", f"Postman (colección v2.1) ejecutada con Newman {e.get('newman', '?')}"],
            ["Entorno", f"Node {e.get('node', '?')} · Docker {e.get('docker', '?')}"],
        ]
    else:
        sh = leer(BACKEND / "scripts/correr_carga.sh")
        img = re.search(r"LOCUST_IMG=(\S+)", sh)
        dur = re.search(r"DURACION=(\S+)", sh)
        usu = re.search(r'USUARIOS="([^"]+)"', sh)
        rep = re.search(r"^N=(\d+)", sh, re.MULTILINE)
        filas += [
            ["Herramienta", f"Locust (imagen oficial `{img.group(1) if img else '?'}`)"],
            ["Usuarios simultáneos", usu.group(1).replace(" ", ", ") if usu else "?"],
            ["Duración y repeticiones", f"{dur.group(1) if dur else '?'} por corrida · {rep.group(1) if rep else '?'} corridas por nivel"],
        ]  # fmt: skip
    filas += [
        ["Base de datos / servidor", cfg["base"]],
        ["Commit probado", f"`{e.get('commit', '?')[:7]}`"],
        ["Fecha de la corrida", e.get("fecha", "?")],
        ["Corridas guardadas", str(e["corridas"])],
        ["Comando (desde backend/, con Docker abierto)", f"`{cfg['comando']}`"],
    ]
    return tabla(filas)


def seccion_codigo(tipo: str, res: Path) -> str:
    cfg = TIPOS[tipo]
    carpeta = BACKEND / cfg["carpeta"]
    if cfg["clase"] == "pytest":
        cuenta = Counter()
        junit = next(iter(sorted(res.rglob("run-1/junit.xml"))), None)
        if junit:
            for tc in ET.parse(junit).getroot().iter("testcase"):
                cuenta[tc.get("classname", "").split(".")[-1]] += 1
        filas = [["Archivo", "Pruebas", "Qué cubre (docstring del módulo)"]]
        for f in sorted(carpeta.glob("test_*.py")):
            doc = re.match(r'\s*"""(.+?)(?:\n|""")', leer(f), re.DOTALL)
            resumen = doc.group(1).strip().replace("|", "\\|") if doc else ""
            filas.append([f"[`{f.name}`]({f.name})", str(cuenta.get(f.stem, "—")), resumen])
        filas.append(["**Total**", f"**{sum(cuenta.values())}**", ""])
        return tabla(filas)
    if cfg["clase"] == "postman":
        col = json.loads(leer(carpeta / "MetriK.postman_collection.json"))
        filas = [["Carpeta de la colección", "Consultas", "Casos"]]
        for f in col["item"]:
            ids = [m.group(1) for m in (re.match(r"(P[ICE]-\d\d)", i["name"]) for i in f["item"]) if m]
            filas.append(
                [f["name"], str(len(f["item"])), f"{ids[0]} a {ids[-1]}" if ids else "datos de la prueba"]
            )
        filas.append(["**Total**", f"**{sum(len(f['item']) for f in col['item'])}**", ""])
        return (
            tabla(filas)
            + "\n\nCódigo: [`generar_coleccion.py`](generar_coleccion.py) (fuente de verdad) genera "
            + "[`MetriK.postman_collection.json`](MetriK.postman_collection.json) y "
            + "[`local.postman_environment.json`](local.postman_environment.json); "
            + "[`package.json`](package.json) fija las versiones de Newman."
        )
    src = leer(carpeta / "locustfile.py")
    tareas = re.findall(r"@task\((\d+)\)\s+def (\w+)\(self\)", src)
    total = sum(int(p) for p, _ in tareas)
    filas = [["Tarea del usuario virtual «Topografo»", "Peso", "Proporción"]]
    for peso, nombre in tareas:
        filas.append([f"`{nombre}`", peso, f"{int(peso) / total * 100:.0f} %"])
    espera = re.search(r"wait_time = between\((\d+), (\d+)\)", src)
    extra = (
        f"\n\nEntre una tarea y otra cada usuario espera de {espera.group(1)} a {espera.group(2)} s."
        if espera
        else ""
    )
    return tabla(filas) + extra + "\n\nCódigo: [`locustfile.py`](locustfile.py)."


def seccion_salidas(tipo: str, res: Path) -> str:
    resumen = leer(res / "resumen.md")
    if not resumen:
        return "_Sin resultados todavía: correr el comando de «Datos técnicos» y luego este script._"
    cuerpo = re.sub(r"^# .*\n", "", resumen).strip()
    cuerpo = re.sub(r"^## ", "#### ", cuerpo, flags=re.MULTILINE)
    archivos = sorted(p.relative_to(res).as_posix() for p in res.rglob("*") if p.is_file())
    sueltos = [a for a in archivos if "/" not in a]
    carpetas = sorted({a.split("/")[0] for a in archivos if "/" in a})
    return (
        cuerpo
        + "\n\nReportes originales en [`resultados/`](resultados): "
        + ", ".join(f"[`{a}`](resultados/{a})" for a in sueltos)
        + (" y " + ", ".join(f"[`{c}/`](resultados/{c})" for c in carpetas) if carpetas else "")
        + "."
    )


def reemplazar(texto: str, nombre: str, contenido: str) -> str:
    patron = re.compile(
        rf"(<!-- AUTO-GENERATED:{nombre} -->\n).*?(<!-- /AUTO-GENERATED:{nombre} -->)", re.DOTALL
    )
    if not patron.search(texto):
        sys.exit(f"Falta el marcador AUTO-GENERATED:{nombre}")
    return patron.sub(lambda m: m.group(1) + contenido + "\n" + m.group(2), texto)


def generar(tipo: str) -> None:
    carpeta = BACKEND / TIPOS[tipo]["carpeta"]
    readme = carpeta / "README.md"
    res = carpeta / "resultados"
    texto = leer(readme)
    for nombre, f in (("datos", seccion_datos), ("codigo", seccion_codigo), ("salidas", seccion_salidas)):
        texto = reemplazar(texto, nombre, f(tipo, res))
    readme.write_text(texto, encoding="utf-8", newline="\n")
    print(f"{tipo}: {readme.relative_to(BACKEND).as_posix()} actualizado")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--copiar", nargs="*", default=[], metavar="TIPO=CARPETA")
    args = ap.parse_args()
    for par in args.copiar:
        tipo, _, ruta = par.partition("=")
        if tipo not in TIPOS or not Path(ruta).is_dir():
            sys.exit(f"--copiar {par}: tipo desconocido o carpeta inexistente")
        copiar(tipo, Path(ruta).resolve())
    for tipo in TIPOS:
        generar(tipo)


if __name__ == "__main__":
    main()

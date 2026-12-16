"""Genera docs/CAJA_NEGRA.md desde la colección Postman y los JSON originales de Newman (caja-negra.json).

Uso (desde backend/):
    python scripts/generar_caja_negra.py evidencias/postman/<fecha>_<commit>

Cada caso PC-xx sale de `pruebas/postman/MetriK.postman_collection.json` (carpeta «02 Caja negra») y su
«resultado obtenido» de `run-N/caja-negra.json` de cada corrida. No ejecuta nada ni inventa resultados.
"""

import json
import re
import sys
from collections import OrderedDict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
COLECCION = RAIZ / "pruebas" / "postman" / "MetriK.postman_collection.json"

GRUPOS = [
    ("/auth/", "Autenticación (RF-16)"),
    ("/projects", "Proyectos"),
    ("/geometry/", "Geometría y escala (RF-06, RF-07, RF-10)"),
    ("/gps/", "GPS (RF-08, RF-09)"),
    ("/surveys/", "Recorridos, acabados, cerco y validación"),
]


def compactar(raw: str) -> str:
    if not raw:
        return "—"
    try:
        txt = json.dumps(json.loads(raw.replace("{{$guid}}", "GUID")), ensure_ascii=False, separators=(",", ":"))
    except ValueError:
        txt = raw
    return re.sub(r'(.)\1{9,}', lambda m: f"{m.group(1)}×{len(m.group(0))}", txt)[:150]


def metodo(nombre: str) -> str:
    n = nombre.lower()
    if any(t in n for t in ("límite", "mínimo", "máximo")):
        return "Valores límite"
    return "Partición de equivalencia"


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    carpeta = (RAIZ / sys.argv[1]) if not Path(sys.argv[1]).is_absolute() else Path(sys.argv[1])
    corridas = sorted(carpeta.glob("run-*/caja-negra.json"))
    if not corridas:
        sys.exit(f"No hay run-*/caja-negra.json en {carpeta}")
    col = json.loads(COLECCION.read_text(encoding="utf-8"))
    casos = [i for f in col["item"] if "negra" in f["name"].lower() for i in f["item"]]

    obtenido: dict[str, list[tuple[int | None, bool]]] = {}
    for fichero in corridas:
        run = json.loads(fichero.read_text(encoding="utf-8"))["run"]
        for ex in run["executions"]:
            nombre = ex["item"]["name"]
            if nombre.startswith("PC-"):
                obtenido.setdefault(nombre, []).append(
                    (ex["response"]["code"], all(a.get("error") is None for a in ex["assertions"]))
                )

    entorno = (corridas[0].parent / "entorno.txt").read_text(encoding="utf-8").splitlines()
    datos = dict(l.split(": ", 1) for l in entorno if ": " in l)

    filas: "OrderedDict[str, list[str]]" = OrderedDict((g, []) for _, g in GRUPOS)
    total_ok = 0
    for c in casos:
        r = c["request"]
        url = r["url"]["raw"] if isinstance(r["url"], dict) else r["url"]
        ruta = url.replace("{{base_url}}", "")
        cid, resto = c["name"].split(" ", 1)
        esperado = re.search(r"→ (\d{3})$", resto)
        esperado = esperado.group(1) if esperado else "—"
        res = obtenido.get(c["name"], [])
        codigos = sorted({str(code) for code, _ in res})
        ok = len(res) == len(corridas) and all(o for _, o in res) and codigos == [esperado]
        total_ok += ok
        cuerpo = compactar((r.get("body") or {}).get("raw", ""))
        grupo = next((g for p, g in GRUPOS if p in ruta), GRUPOS[-1][1])
        titulo = resto.rsplit(" → ", 1)[0]
        filas[grupo].append(
            f"| {cid} | {titulo} | `{r['method']} {ruta}` · `{cuerpo}` | {metodo(c['name'])} | HTTP {esperado} | "
            f"HTTP {'/'.join(codigos) or '—'} en {sum(o for _, o in res)}/{len(corridas)} corridas |"
        )

    out = [
        "# Pruebas de caja negra de la API",
        "",
        f"{len(casos)} casos (PC-01 a PC-{len(casos):02d}) de la carpeta «02 Caja negra» de la colección "
        "[`pruebas/postman/MetriK.postman_collection.json`](../pruebas/postman/README.md). Cada caso prueba el "
        "comportamiento externo de un endpoint **solo con entradas y salidas** (cuerpo enviado y código HTTP recibido), "
        "sin usar la implementación. Los métodos son partición de equivalencia (clases válidas e inválidas) y análisis de "
        "valores límite. Este documento lo genera [`scripts/generar_caja_negra.py`](../scripts/generar_caja_negra.py) desde "
        "la colección y los JSON originales de Newman: nada se copió a mano.",
        "",
        "**Entorno común**",
        "",
        "| Elemento | Valor |",
        "|---|---|",
        f"| Servidor | {datos.get('servidor', 'docker-compose.pruebas.yml')} (nunca producción) |",
        f"| Herramienta | Newman {datos.get('newman', '')} (Node {datos.get('node', '')}) |",
        f"| Commit | `{datos.get('commit', '')[:7]}` |",
        f"| Fecha | {datos.get('fecha', '')} |",
        f"| Corridas | {len(corridas)} (base de datos nueva en cada una) |",
        f"| Reproducir | `scripts/correr_postman.sh` (requiere Docker y Node) |",
        f"| Logs y reportes | [`{carpeta.relative_to(RAIZ).as_posix()}`](../{carpeta.relative_to(RAIZ).as_posix()}/) (`run-N/caja-negra.json`, `.html`, `.log`, `junit-caja-negra.xml`) |",
        "",
        f"**Resultado:** {total_ok} de {len(casos)} casos devolvieron el código esperado en las {len(corridas)} corridas.",
        "",
    ]
    for g, lista in filas.items():
        if not lista:
            continue
        out += [f"## {g}", "", "| ID | Caso | Entrada | Método | Esperado | Resultado obtenido |", "|---|---|---|---|---|---|", *lista, ""]
    (RAIZ / "docs" / "CAJA_NEGRA.md").write_text("\n".join(out), encoding="utf-8")
    print(f"docs/CAJA_NEGRA.md: {total_ok}/{len(casos)} casos correctos en {len(corridas)} corridas")
    return 0 if total_ok == len(casos) else 1


if __name__ == "__main__":
    sys.exit(main())

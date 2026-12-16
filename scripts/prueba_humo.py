"""Prueba de humo de producción: consulta /health y /api/v1/ml/info y registra código HTTP, tiempo y fecha.

Solo hace GET (no escribe nada en el servidor) y solo usa la biblioteca estándar.

Uso (desde backend/):
    python scripts/prueba_humo.py                       # URL de producción por defecto, 3 rondas
    python scripts/prueba_humo.py --url http://localhost:8080 --rondas 5
    python scripts/prueba_humo.py --salida evidencias/humo/<fecha>_<commit>   # además guarda humo.log y humo.json

La PRIMERA petición de la ejecución se marca aparte: Cloud Run escala a 0 instancias y esa petición puede
pagar el arranque en frío. Se anota como «posible arranque en frío» si tarda más de 2 s y al menos el
triple que la mediana de las demás. Código de salida: 0 si todas respondieron 200; 1 si alguna falló.
"""

import argparse
import json
import platform
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

URL_PRODUCCION = "https://metrik-api-6loikcfm6a-uk.a.run.app"
RUTAS = ("/health", "/api/v1/ml/info")
UMBRAL_FRIO_S = 2.0
FACTOR_FRIO = 3.0


def pedir(url: str, timeout: float) -> dict:
    inicio = time.perf_counter()
    ahora = datetime.now().astimezone().isoformat(timespec="seconds")
    codigo, cuerpo, error = None, "", None
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "prueba-humo/1.0", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 (URL fija http/https)
            codigo, cuerpo = r.status, r.read(2000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        codigo, error = e.code, str(e)
    except Exception as e:  # red caída, DNS, timeout
        error = f"{type(e).__name__}: {e}"
    return {
        "fecha": ahora, "url": url, "codigo": codigo, "tiempo_s": round(time.perf_counter() - inicio, 3),
        "cuerpo": cuerpo[:200], "error": error,
    }


def commit_corto() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return "desconocido"


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # la consola de Windows usa cp1252
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", default=URL_PRODUCCION)
    ap.add_argument("--rondas", type=int, default=3, help="veces que se consulta cada ruta (3)")
    ap.add_argument("--timeout", type=float, default=60.0)
    ap.add_argument("--salida", help="carpeta donde guardar humo.log y humo.json")
    a = ap.parse_args()

    base = a.url.rstrip("/")
    lineas = [
        f"prueba de humo · {datetime.now().astimezone().isoformat(timespec='seconds')}",
        f"commit del repo: {commit_corto()} · python {platform.python_version()} · {platform.platform()}",
        f"servidor: {base} · rondas: {a.rondas} · timeout: {a.timeout:g} s",
        "",
    ]
    resultados = []
    for ronda in range(1, a.rondas + 1):
        for ruta in RUTAS:
            r = pedir(base + ruta, a.timeout)
            r.update(ronda=ronda, ruta=ruta, primera=not resultados)
            resultados.append(r)
            lineas.append(
                f"{r['fecha']}  ronda {ronda}  GET {ruta:<16} → HTTP {r['codigo']}  {r['tiempo_s']:.3f} s"
                + (f"  ERROR {r['error']}" if r["error"] else "")
                + ("  [primera petición]" if r["primera"] else "")
            )

    resto = [r["tiempo_s"] for r in resultados[1:]]
    primera = resultados[0]["tiempo_s"]
    frio = bool(resto) and primera > UMBRAL_FRIO_S and primera >= FACTOR_FRIO * statistics.median(resto)
    lineas.append("")
    if frio:
        lineas.append(
            f"Nota: la primera petición tardó {primera:.3f} s frente a una mediana de {statistics.median(resto):.3f} s "
            "en las demás: posible arranque en frío de Cloud Run (instancia levantada desde 0)."
        )
    else:
        lineas.append(
            f"Nota: la primera petición tardó {primera:.3f} s"
            + (f" (mediana del resto {statistics.median(resto):.3f} s)" if resto else "")
            + ": no se observó arranque en frío con el criterio (> 2 s y ≥ 3× la mediana)."
        )
    fallas = [r for r in resultados if r["codigo"] != 200]
    tiempos = [r["tiempo_s"] for r in resultados]
    lineas.append(
        f"Resultado: {len(resultados) - len(fallas)}/{len(resultados)} respuestas HTTP 200 · "
        f"tiempo mín/mediana/máx: {min(tiempos):.3f}/{statistics.median(tiempos):.3f}/{max(tiempos):.3f} s · "
        + ("OK" if not fallas else "FALLÓ")
    )
    texto = "\n".join(lineas)
    print(texto)

    if a.salida:
        carpeta = Path(a.salida)
        carpeta.mkdir(parents=True, exist_ok=True)
        (carpeta / "humo.log").write_text(texto + "\n", encoding="utf-8")
        (carpeta / "humo.json").write_text(
            json.dumps({"servidor": base, "posible_arranque_en_frio": frio, "peticiones": resultados}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.exit(main())

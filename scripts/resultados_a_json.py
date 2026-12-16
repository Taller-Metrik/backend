"""Convierte los reportes originales (JUnit XML de pytest/Newman y CSV de Locust) a JSON de resultados ejecutados.

Uso:  python scripts/resultados_a_json.py <carpeta_de_evidencias>

No vuelve a ejecutar nada ni toca los originales: junto a cada `junit.xml` escribe `resultados.json` (una entrada por
prueba: nombre, clase, resultado, tiempo y mensaje de la falla) y junto a cada `locust_stats.csv` escribe
`resultados_locust.json` (una entrada por endpoint, más la fila Aggregated).
"""

import csv
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def junit_a_json(xml_path: Path) -> dict:
    casos = []
    for caso in ET.parse(xml_path).getroot().iter("testcase"):
        hijo = next((c for c in caso if c.tag in ("failure", "error", "skipped")), None)
        casos.append(
            {
                "clase": caso.get("classname"),
                "prueba": caso.get("name"),
                "resultado": {"failure": "fallida", "error": "error", "skipped": "omitida"}.get(hijo.tag if hijo is not None else "", "aprobada"),
                "tiempo_s": float(caso.get("time") or 0),
                "mensaje": (hijo.get("message") or hijo.text or "").strip()[:2000] if hijo is not None else None,
            }
        )
    resumen = {r: sum(c["resultado"] == r for c in casos) for r in ("aprobada", "fallida", "error", "omitida")}
    return {"fuente": xml_path.name, "total": len(casos), **resumen, "pruebas": casos}


def locust_a_json(csv_path: Path) -> dict:
    with csv_path.open(encoding="utf-8", newline="") as f:
        return {"fuente": csv_path.name, "filas": list(csv.DictReader(f))}


def main(raiz: Path) -> None:
    n = 0
    for xml in sorted(raiz.rglob("junit*.xml")):
        destino = xml.with_name("resultados.json" if xml.name == "junit.xml" else f"resultados-{xml.stem.removeprefix('junit-')}.json")
        destino.write_text(json.dumps(junit_a_json(xml), ensure_ascii=False, indent=2), encoding="utf-8")
        n += 1
    for c in sorted(raiz.rglob("locust_stats.csv")):
        c.with_name("resultados_locust.json").write_text(json.dumps(locust_a_json(c), ensure_ascii=False, indent=2), encoding="utf-8")
        n += 1
    print(f"{n} archivos JSON escritos en {raiz}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))

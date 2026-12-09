"""Prueba funcional: del DXF «comparar» y la planilla de wincha a las tablas de error (OE3)."""

import csv
import json
import math
import random

import pytest

from app.services.dxf_export import DxfMetadata, build_dxf
from scripts.validacion_experimental import run
from tests.helpers import RECTANGULO_5x4

META = DxfMetadata(title="Caso", project="Validación", author="Grupo", scale_denominator=50)


def _estrella() -> list[tuple[float, float]]:
    return [
        (
            (3.0 if k % 2 == 0 else 1.2) * math.cos(math.pi / 2 + k * math.pi / 5),
            (3.0 if k % 2 == 0 else 1.2) * math.sin(math.pi / 2 + k * math.pi / 5),
        )
        for k in range(10)
    ]


def _ruido(poly, sigma, seed):
    rng = random.Random(seed)
    return [(x + rng.gauss(0, sigma), y + rng.gauss(0, sigma)) for x, y in poly]


def _crudo(poly, seed):
    """Trazo denso con ruido de ~3 cm por los lados del polígono."""
    rng = random.Random(seed)
    pts = []
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % len(poly)]
        for k in range(20):
            t = k / 20
            pts.append((x1 + (x2 - x1) * t + rng.gauss(0, 0.03), y1 + (y2 - y1) * t + rng.gauss(0, 0.03)))
    return pts


def _caso(carpeta, nombre, tipo, forma, poly, cad=False):
    carpeta.mkdir(parents=True)
    etiquetas = [chr(65 + i) for i in range(len(poly))]
    corridas = []
    for k in range(3):
        archivo = f"corrida{k + 1}.dxf"
        (carpeta / archivo).write_text(
            build_dxf(_ruido(poly, 0.02, 10 + k), META, raw_trace=_crudo(poly, 20 + k)), encoding="utf-8"
        )
        corridas.append(archivo)
    n = len(poly)
    pares = [(i, (i + 1) % n) for i in range(n)] + [(0, j) for j in range(2, n - 1)]
    with (carpeta / "wincha.csv").open("w", encoding="utf-8", newline="") as f:
        f.write("desde;hasta;lectura_1;lectura_2;lectura_3\n")
        for i, j in pares:
            d = math.dist(poly[i], poly[j])
            lecturas = ";".join(f"{d + e:.3f}".replace(".", ",") for e in (-0.002, 0.0, 0.002))
            f.write(f"{etiquetas[i]};{etiquetas[j]};{lecturas}\n")
    caso = {"nombre": nombre, "tipo": tipo, "forma": forma, "esquinas": etiquetas, "corridas": corridas}
    if cad:
        caso["cad"] = {"corrida1.dxf": {"suavizado": {"area_m2": 20.0, "perimetro_m": 18.0}}}
    (carpeta / "caso.json").write_text(json.dumps(caso, ensure_ascii=False), encoding="utf-8")


@pytest.mark.evidencia(
    id="BF-10",
    nombre="Validación experimental: app sin suavizar vs suavizada vs wincha",
    requisito="OE3 (RF-06, RF-12)",
    objetivo="Verificar que el script lee los casos (DXF «comparar» de cada corrida + planilla de wincha) y "
    "genera las tablas de error de área, perímetro y por esquina, iguales en cada ejecución.",
    precondiciones="Carpeta de casos con caso.json, wincha.csv (formato Excel en español) y 3 DXF por caso",
    entrada="Rectángulo 5×4 m (interior) y estrella de 5 puntas (exterior), 3 corridas cada uno, semilla fija",
    esperado="6 corridas, 42 filas de esquinas, resumen con IC 95 %, control CAD, y archivos idénticos al repetir",
)
def test_validacion_experimental(tmp_path, evidencia):
    casos = tmp_path / "casos"
    _caso(casos / "C01_sala", "Sala", "interior", "rectángulo", RECTANGULO_5x4, cad=True)
    _caso(casos / "C02_estrella", "Estrella", "exterior", "estrella", _estrella())

    run(casos, tmp_path / "r1", seed=7)
    run(casos, tmp_path / "r2", seed=7)

    corridas = list(csv.DictReader((tmp_path / "r1" / "corridas.csv").open(encoding="utf-8")))
    esquinas = list(csv.DictReader((tmp_path / "r1" / "esquinas.csv").open(encoding="utf-8")))
    resumen_md = (tmp_path / "r1" / "resumen.md").read_text(encoding="utf-8")
    iguales = all(
        (tmp_path / "r1" / f).read_bytes() == (tmp_path / "r2" / f).read_bytes()
        for f in ("corridas.csv", "esquinas.csv", "resumen.csv", "resumen.md")
    )
    sala = corridas[0]
    evidencia["obtenido"] = (
        f"corridas={len(corridas)}, esquinas={len(esquinas)}, repetible={iguales}, "
        f"sala R1: E área crudo={sala['crudo_vs_wincha_area_pct']} %, "
        f"suavizado={sala['suavizado_vs_wincha_area_pct']} %, control CAD área={sala['cad_suavizado_dif_area_m2']} m²"
    )
    assert len(corridas) == 6
    assert len(esquinas) == 3 * 4 + 3 * 10
    assert iguales
    assert abs(float(sala["suavizado_vs_wincha_area_pct"])) < 3
    assert sala["cad_suavizado_dif_area_m2"] != ""
    assert "IC 95 %" in resumen_md and "Suavizado vs wincha" in resumen_md
    assert (tmp_path / "r1" / "entorno.txt").exists()

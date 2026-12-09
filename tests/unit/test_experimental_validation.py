"""Pruebas unitarias de la validación experimental (OE3): app sin suavizar vs suavizada vs wincha."""

import math
import random

import pytest

from app.services.dxf_export import DxfMetadata, build_dxf
from app.services.experimental_validation import (
    TapeReading,
    align_rigid,
    bootstrap_mean_ci,
    evaluate_run,
    read_comparison_dxf,
    summarize,
    tape_coordinates,
)
from app.services.geometry import area, perimeter
from tests.helpers import AMBIENTE_L, RECTANGULO_5x4

META = DxfMetadata(title="Caso", project="Validación", author="Grupo", scale_denominator=50)


def estrella(r_ext: float = 3.0, r_int: float = 1.2, puntas: int = 5) -> list[tuple[float, float]]:
    """Estrella cóncava de 2·puntas vértices, centrada en el origen."""
    pts = []
    for k in range(2 * puntas):
        r = r_ext if k % 2 == 0 else r_int
        a = math.pi / 2 + k * math.pi / puntas
        pts.append((r * math.cos(a), r * math.sin(a)))
    return pts


def wincha_exacta(poly, etiquetas, diagonales, ruido=0.0, seed=1) -> list[TapeReading]:
    """Lecturas de wincha simuladas: los lados y las diagonales pedidas, 3 lecturas cada una."""
    rng = random.Random(seed)
    n = len(poly)
    pares = [(i, (i + 1) % n) for i in range(n)] + list(diagonales)
    lecturas = []
    for i, j in pares:
        d = math.dist(poly[i], poly[j])
        lecturas.append(
            TapeReading(etiquetas[i], etiquetas[j], tuple(d + rng.gauss(0, ruido) for _ in range(3)))
        )
    return lecturas


def abanico(n: int) -> list[tuple[int, int]]:
    """Diagonales desde la primera esquina: las n − 3 que triangulan el polígono."""
    return [(0, k) for k in range(2, n - 1)]


def girar(poly, grados, dx=0.0, dy=0.0):
    a = math.radians(grados)
    return [(x * math.cos(a) - y * math.sin(a) + dx, x * math.sin(a) + y * math.cos(a) + dy) for x, y in poly]


@pytest.mark.evidencia(
    id="BU-125",
    nombre="Esquinas reales a partir de la wincha (ajuste por mínimos cuadrados)",
    requisito="OE3",
    objetivo="Verificar que con los lados y n − 3 diagonales medidos con wincha se reconstruyen las esquinas reales.",
    entrada="Ambiente en L (6 esquinas) y estrella de 5 puntas (10 esquinas), distancias exactas en abanico",
    esperado="Área y perímetro reconstruidos iguales a los reales (< 1 mm²) y residuo ≈ 0",
)
def test_esquinas_desde_wincha(evidencia):
    resultados = {}
    for nombre, poly in (("L", AMBIENTE_L), ("estrella", estrella())):
        etiquetas = [chr(65 + i) for i in range(len(poly))]
        ajuste = tape_coordinates(
            etiquetas, wincha_exacta(poly, etiquetas, abanico(len(poly))), initial=girar(poly, 17)
        )
        resultados[nombre] = (round(area(ajuste.corners), 6), round(ajuste.rms_residual_m, 9))
        assert area(ajuste.corners) == pytest.approx(area(poly), abs=1e-6)
        assert perimeter(ajuste.corners) == pytest.approx(perimeter(poly), abs=1e-6)
        assert ajuste.rms_residual_m < 1e-6
    evidencia["obtenido"] = f"(área, residuo RMS) = {resultados}"


@pytest.mark.evidencia(
    id="BU-126",
    nombre="Faltan diagonales de wincha",
    requisito="OE3",
    objetivo="Verificar que se avisa cuando con las medidas no se pueden ubicar las esquinas.",
    entrada="Rectángulo con sus 4 lados y sin diagonal",
    esperado="ValueError que pide al menos n − 3 diagonales",
)
def test_faltan_diagonales(evidencia):
    etiquetas = ["A", "B", "C", "D"]
    with pytest.raises(ValueError, match="diagonal") as exc:
        tape_coordinates(etiquetas, wincha_exacta(RECTANGULO_5x4, etiquetas, []), initial=RECTANGULO_5x4)
    evidencia["obtenido"] = str(exc.value)


@pytest.mark.evidencia(
    id="BU-127",
    nombre="Alineación rígida con esquinas en otro orden",
    requisito="OE3",
    objetivo="Verificar que el plano de la app se alinea con la wincha aunque esté girado, trasladado, empiece "
    "en otra esquina o se haya recorrido al revés.",
    entrada="Ambiente en L girado 33° y trasladado, empezando en la 3.ª esquina y en sentido contrario",
    esperado="Error de cada esquina < 1 mm y correspondencia correcta",
)
def test_alineacion_rigida(evidencia):
    app = girar(AMBIENTE_L, 33, 12.0, -4.0)
    app = list(reversed(app[2:] + app[:2]))
    al = align_rigid(app, AMBIENTE_L)
    evidencia["obtenido"] = (
        f"errores por esquina={[round(e, 6) for e in al.corner_errors_m]}, orden={al.order}"
    )
    assert max(al.corner_errors_m) < 1e-3
    assert sorted(al.order) == list(range(len(AMBIENTE_L)))


@pytest.mark.evidencia(
    id="BU-128",
    nombre="Errores de una corrida: crudo, suavizado y wincha",
    requisito="OE3",
    objetivo="Verificar el cálculo de los errores de área, perímetro y de cada esquina de una corrida leída de su DXF "
    "comparativo, contra la wincha.",
    entrada="Rectángulo 5×4 m: suavizado con la esquina C corrida 10 cm; crudo = rectángulo inflado 5 cm; wincha exacta",
    esperado="Error de la esquina C ≈ 0,10 m (las demás menores); errores de área y perímetro con el signo esperado",
)
def test_evaluar_corrida(evidencia):
    suavizado = [(0, 0), (5, 0), (5.1, 4), (0, 4)]
    crudo = [(-0.05, -0.05), (5.05, -0.05), (5.05, 4.05), (-0.05, 4.05)]
    dxf = build_dxf(suavizado, META, raw_trace=crudo).encode()
    etiquetas = ["A", "B", "C", "D"]
    corrida = evaluate_run(
        "R1", read_comparison_dxf(dxf), etiquetas, wincha_exacta(RECTANGULO_5x4, etiquetas, [(0, 2), (1, 3)])
    )
    evidencia["obtenido"] = (
        f"área wincha={corrida.tape.area_m2:.3f}, crudo={corrida.raw.area_m2:.3f}, suav={corrida.smoothed.area_m2:.3f}; "
        f"esquinas suav={[round(e, 3) for e in corrida.smoothed_corner_errors_m]}"
    )
    assert corrida.tape.area_m2 == pytest.approx(20.0, abs=1e-6)
    assert corrida.raw.area_m2 == pytest.approx(5.1 * 4.1)
    assert corrida.smoothed_vs_tape.area_pct > 0  # el suavizado quedó más grande que la realidad
    assert corrida.raw_vs_tape.perimeter_m == pytest.approx(0.4, abs=1e-9)
    peor = max(range(4), key=lambda i: corrida.smoothed_corner_errors_m[i])
    assert peor == 2 and corrida.smoothed_corner_errors_m[2] == pytest.approx(0.1, abs=0.04)
    # El crudo pasa a ~5 cm de cada esquina real (la alineación del suavizado lo corre unos milímetros)
    assert len(corrida.raw_corner_errors_m) == 4
    assert all(0.0 < e < 0.1 for e in corrida.raw_corner_errors_m)


@pytest.mark.evidencia(
    id="BU-129",
    nombre="Intervalo de confianza por bootstrap reproducible",
    requisito="OE3, RNF determinismo",
    objetivo="Verificar que el IC95 % de la media por bootstrap da siempre lo mismo con la misma semilla y contiene la media.",
    entrada="Errores [1,2 · 0,8 · 1,5 · 2,1 · 0,9 · 1,1] %, 10 000 remuestreos, semilla 20261208",
    esperado="Dos corridas idénticas; límite inferior ≤ media ≤ límite superior",
)
def test_bootstrap_reproducible(evidencia):
    datos = [1.2, 0.8, 1.5, 2.1, 0.9, 1.1]
    a = bootstrap_mean_ci(datos, seed=20261208)
    b = bootstrap_mean_ci(datos, seed=20261208)
    media = sum(datos) / len(datos)
    evidencia["obtenido"] = f"IC95={a}, repetido={b}, media={media:.4f}"
    assert a == b
    assert a[0] <= media <= a[1]


@pytest.mark.evidencia(
    id="BU-130",
    nombre="Resumen de errores de varias corridas",
    requisito="OE3",
    objetivo="Verificar las métricas del resumen: n, media, desviación, MAE, RMSE y máximo absoluto.",
    entrada="Errores [-1, 1, 2, -2] %",
    esperado="n=4, media 0, MAE 1,5, RMSE √2,5, máximo 2",
)
def test_resumen(evidencia):
    r = summarize([-1.0, 1.0, 2.0, -2.0], seed=1)
    evidencia["obtenido"] = str(r)
    assert r.n == 4
    assert r.mean == pytest.approx(0.0)
    assert r.mae == pytest.approx(1.5)
    assert r.rmse == pytest.approx(math.sqrt(2.5))
    assert r.max_abs == pytest.approx(2.0)


@pytest.mark.evidencia(
    id="BU-131",
    nombre="Estrella: la wincha no se «dobla» al elegir la esquina de partida",
    requisito="OE3",
    objetivo="Verificar que en un polígono cóncavo (estrella) el ajuste de la wincha parte de la correspondencia "
    "correcta entre las esquinas de la app y las letras, y no de una forma doblada que también cumple las distancias.",
    entrada="Estrella de 5 puntas recorrida desde la 4.ª esquina y al revés; wincha exacta con diagonales en abanico",
    esperado="Área de la wincha igual a la real (< 1 mm²) y error de cada esquina del suavizado < 1 mm",
)
def test_estrella_sin_doblez(evidencia):
    real = estrella()
    etiquetas = [chr(65 + i) for i in range(len(real))]
    app = girar(real, 40, 3.0, 2.0)
    app = list(reversed(app[3:] + app[:3]))
    dxf = build_dxf(app, META, raw_trace=app).encode()
    corrida = evaluate_run(
        "R1", read_comparison_dxf(dxf), etiquetas, wincha_exacta(real, etiquetas, abanico(len(real)))
    )
    evidencia["obtenido"] = (
        f"área wincha={corrida.tape.area_m2:.4f} (real {area(real):.4f}), "
        f"peor esquina={max(corrida.smoothed_corner_errors_m):.6f} m, avisos={corrida.warnings}"
    )
    assert corrida.tape.area_m2 == pytest.approx(area(real), abs=1e-6)
    assert max(corrida.smoothed_corner_errors_m) < 1e-3
    assert corrida.warnings == []

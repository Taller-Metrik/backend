"""Pruebas unitarias del trazo crudo (antes del suavizado) y su exportación DXF.

El docente pide comparar la medición de la app ANTES del suavizado con la wincha y con el
plano suavizado: si se exporta solo el plano suavizado, compararlo con la app da 0 de error.
"""

import io

import ezdxf
import pytest

from app.services.dxf_export import DxfMetadata, build_dxf
from app.services.raw_trace import raw_trace, trace_metrics
from tests.helpers import (
    AMBIENTE_L,
    ORIGEN_TRUJILLO,
    RECTANGULO_5x4,
    TERRENO_100x60,
    simulate_gps_walk,
    simulate_walk,
)

META = DxfMetadata(title="Aula 201", project="Pabellón A", author="Ana", scale_denominator=50)


def _leer(texto: str):
    return ezdxf.read(io.StringIO(texto))


@pytest.mark.evidencia(
    id="BU-119",
    nombre="Área y perímetro del trazo crudo",
    requisito="RF-06, OE3",
    objetivo="Verificar que el trazo sin suavizar se mide como polígono cerrado (fórmula del área de Gauss y suma de tramos).",
    entrada="Ambiente en L exacto (24 m², 22 m) con y sin el punto de cierre repetido",
    esperado="Área 24 m² y perímetro 22 m en ambos casos",
)
def test_metricas_del_trazo(evidencia):
    abierto = trace_metrics(AMBIENTE_L)
    cerrado = trace_metrics([*AMBIENTE_L, AMBIENTE_L[0]])
    evidencia["obtenido"] = f"abierto={abierto}, cerrado={cerrado}"
    assert abierto == pytest.approx((24.0, 22.0))
    assert cerrado == pytest.approx((24.0, 22.0))


@pytest.mark.evidencia(
    id="BU-120",
    nombre="Trazo crudo de un recorrido interior",
    requisito="RF-04, OE3",
    objetivo="Verificar que el trazo crudo interior es lo que entró al suavizado: las esquinas marcadas si las hay, si no el recorrido del odómetro.",
    entrada="Recorrido simulado del rectángulo 5×4 m con ruido; y el mismo con esquinas marcadas",
    esperado="Sin esquinas: los puntos del odómetro (sin el cierre repetido); con esquinas: las esquinas",
)
def test_trazo_crudo_interior(evidencia):
    puntos = simulate_walk(RECTANGULO_5x4)
    solo_trazo = raw_trace("interior", raw_points=puntos)
    con_esquinas = raw_trace("interior", raw_points=puntos, corners=[list(p) for p in AMBIENTE_L])
    evidencia["obtenido"] = f"puntos={len(solo_trazo)} de {len(puntos)}, esquinas={len(con_esquinas)}"
    assert solo_trazo == [tuple(p) for p in puntos[:-1]]
    assert con_esquinas == [tuple(map(float, p)) for p in AMBIENTE_L]


@pytest.mark.evidencia(
    id="BU-121",
    nombre="Trazo crudo de un recorrido exterior en el marco del plano",
    requisito="RF-08, OE3",
    objetivo="Verificar que todas las lecturas GPS (sin filtrar) se proyectan con el mismo origen que el plano suavizado.",
    entrada="Recorrido GPS sin ruido del terreno 100×60 m, origen en Trujillo",
    esperado="Cada lectura cae sobre el borde del terreno (error < 1 cm)",
)
def test_trazo_crudo_exterior(evidencia):
    lecturas = simulate_gps_walk(TERRENO_100x60, noise_m=0.0)
    trazo = raw_trace("exterior", gps_points=lecturas, origin=ORIGEN_TRUJILLO)

    def al_borde(p):
        x, y = p
        return min(abs(x), abs(x - 100), abs(y), abs(y - 60))

    peor = max(al_borde(p) for p in trazo)
    evidencia["obtenido"] = f"lecturas={len(trazo)}, mayor distancia al borde={peor:.4f} m"
    assert len(trazo) == len(lecturas)
    assert peor < 0.01


@pytest.mark.evidencia(
    id="BU-122",
    nombre="Trazo crudo con menos de 3 puntos",
    requisito="RF-04",
    objetivo="Verificar que no se exporta un trazo crudo que no forma un polígono.",
    entrada="Recorrido interior de 2 puntos; plano importado sin esquinas",
    esperado="ValueError con mensaje en español",
)
def test_trazo_crudo_insuficiente(evidencia):
    with pytest.raises(ValueError, match="al menos 3") as exc:
        raw_trace("interior", raw_points=[[0, 0], [1, 0]])
    with pytest.raises(ValueError):
        raw_trace("imported", corners=None)
    evidencia["obtenido"] = str(exc.value)


@pytest.mark.evidencia(
    id="BU-123",
    nombre="DXF comparativo: plano suavizado y trazo crudo en capas separadas",
    requisito="RF-12, OE3",
    objetivo="Verificar que el DXF para comparar en AutoCAD/LibreCAD trae ambos dibujos y el área y perímetro de cada uno.",
    entrada="Rectángulo 5×4 m suavizado y su recorrido crudo simulado",
    esperado="MUROS con 4 vértices y cotas; CRUDO con el trazo; textos 'Crudo' y 'Diferencia'",
)
def test_dxf_comparativo(evidencia):
    crudo = raw_trace("interior", raw_points=simulate_walk(RECTANGULO_5x4, rotation_deg=0))
    msp = _leer(build_dxf(RECTANGULO_5x4, META, raw_trace=crudo)).modelspace()
    muros = msp.query('LWPOLYLINE[layer=="MUROS"]')
    trazo = msp.query('LWPOLYLINE[layer=="CRUDO"]')
    textos = [t.dxf.text for t in msp.query('TEXT[layer=="TEXTO"]')]
    evidencia["obtenido"] = f"muros={len(muros[0])} vértices, crudo={len(trazo[0])} puntos, textos={textos}"
    assert len(muros) == 1 and len(muros[0]) == 4
    assert len(trazo) == 1 and trazo[0].closed and len(trazo[0]) == len(crudo)
    assert len(msp.query("DIMENSION")) == 4
    assert any(t.startswith("Crudo: Area") for t in textos)
    assert any(t.startswith("Diferencia") for t in textos)


@pytest.mark.evidencia(
    id="BU-124",
    nombre="DXF solo del trazo crudo",
    requisito="RF-12, OE3",
    objetivo="Verificar el DXF del trazo sin suavizar: sin el plano suavizado ni sus cotas, para medirlo aparte en CAD.",
    entrada="Recorrido crudo simulado del rectángulo 5×4 m, only_raw=True",
    esperado="Sin MUROS ni DIMENSION; CRUDO cerrado con área y perímetro del trazo en el texto",
)
def test_dxf_solo_crudo(evidencia):
    crudo = raw_trace("interior", raw_points=simulate_walk(RECTANGULO_5x4, rotation_deg=0))
    area, perimetro = trace_metrics(crudo)
    msp = _leer(build_dxf(RECTANGULO_5x4, META, raw_trace=crudo, only_raw=True)).modelspace()
    textos = [t.dxf.text for t in msp.query('TEXT[layer=="TEXTO"]')]
    muros = msp.query('LWPOLYLINE[layer=="MUROS"]')
    evidencia["obtenido"] = f"muros={len(muros)}, textos={textos}"
    assert len(muros) == 0
    assert len(msp.query("DIMENSION")) == 0
    assert len(msp.query('LWPOLYLINE[layer=="CRUDO"]')) == 1
    assert f"Crudo: Area: {area:.2f} m2" in textos
    assert f"Crudo: Perimetro: {perimetro:.2f} m" in textos

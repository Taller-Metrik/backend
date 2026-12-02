"""Pruebas unitarias de la importación de planos DXF de LibreCAD/AutoCAD (RF-11, observación del profesor).

El plano importado debe tener las medidas oficiales del CAD (en metros) y quedar anclado a su punto de partida:
el primer vértice del contorno pasa a ser el origen (0, 0), igual que H1 en el recorrido caminado.
"""

import io

import ezdxf
import pytest

from app.services.dxf_export import DxfMetadata, build_dxf
from app.services.dxf_import import DxfImportError, parse_dxf
from tests.helpers import AMBIENTE_L, RECTANGULO_5x4


def _dxf(build, insunits: int | None = 6) -> bytes:
    doc = ezdxf.new("R2010")
    if insunits is not None:
        doc.header["$INSUNITS"] = insunits
    build(doc.modelspace())
    buf = io.StringIO()
    doc.write(buf)
    return buf.getvalue().encode("utf-8")


@pytest.mark.evidencia(
    id="BU-112",
    nombre="Importar DXF: contorno en metros anclado al punto de partida",
    requisito="RF-11",
    objetivo="Verificar que el plano de LibreCAD se importa con sus medidas reales y su primer vértice en el origen.",
    entrada="LWPOLYLINE cerrada 5×4 m que empieza en (100, 200), $INSUNITS=6",
    esperado="Vértices (0,0) (5,0) (5,4) (0,4), área 20 m², perímetro 18 m, origen (100, 200)",
)
def test_importa_polilinea_anclada(evidencia):
    data = _dxf(lambda msp: msp.add_lwpolyline([(100 + x, 200 + y) for x, y in RECTANGULO_5x4], close=True))
    plano = parse_dxf(data)
    evidencia["obtenido"] = f"vértices={plano.vertices}, área={plano.area_m2}, origen={plano.origin}"
    assert [c for v in plano.vertices for c in v] == pytest.approx([0, 0, 5, 0, 5, 4, 0, 4])
    assert plano.area_m2 == pytest.approx(20.0)
    assert plano.perimeter_m == pytest.approx(18.0)
    assert plano.origin == pytest.approx((100.0, 200.0))
    assert plano.units == "m"
    assert plano.units_assumed is False


@pytest.mark.evidencia(
    id="BU-113",
    nombre="Importar DXF: convierte milímetros y centímetros a metros",
    requisito="RF-11",
    objetivo="Verificar que se respetan las unidades del dibujo ($INSUNITS) de LibreCAD (por defecto mm).",
    entrada="Rectángulo 5000×4000 mm ($INSUNITS=4) y 500×400 cm ($INSUNITS=5)",
    esperado="Área 20 m² en ambos casos",
)
def test_convierte_unidades(evidencia):
    mm = parse_dxf(_dxf(lambda msp: msp.add_lwpolyline([(x * 1000, y * 1000) for x, y in RECTANGULO_5x4], close=True), 4))
    cm = parse_dxf(_dxf(lambda msp: msp.add_lwpolyline([(x * 100, y * 100) for x, y in RECTANGULO_5x4], close=True), 5))
    evidencia["obtenido"] = f"mm: {mm.area_m2} m² ({mm.units}); cm: {cm.area_m2} m² ({cm.units})"
    assert mm.area_m2 == pytest.approx(20.0)
    assert cm.area_m2 == pytest.approx(20.0)
    assert (mm.units, cm.units) == ("mm", "cm")


@pytest.mark.evidencia(
    id="BU-114",
    nombre="Importar DXF: sin unidades se asume metros y se avisa",
    requisito="RF-11",
    objetivo="Verificar que un dibujo sin unidades no falla, pero queda marcado para que el usuario lo confirme.",
    entrada="Rectángulo 5×4 sin $INSUNITS (0)",
    esperado="Área 20 m², units_assumed = True; con unidad forzada 'cm' el área es 0,002 m²",
)
def test_sin_unidades(evidencia):
    data = _dxf(lambda msp: msp.add_lwpolyline(RECTANGULO_5x4, close=True), 0)
    plano = parse_dxf(data)
    forzado = parse_dxf(data, units="cm")
    evidencia["obtenido"] = f"asumido={plano.units_assumed}, área={plano.area_m2}; forzado cm: {forzado.area_m2}"
    assert plano.units_assumed is True
    assert plano.area_m2 == pytest.approx(20.0)
    assert forzado.area_m2 == pytest.approx(0.002)
    assert forzado.units_assumed is False


@pytest.mark.evidencia(
    id="BU-115",
    nombre="Importar DXF: contorno dibujado con líneas sueltas",
    requisito="RF-11",
    objetivo="Verificar que se arma el contorno cuando en LibreCAD se dibujó muro por muro con LINE, en cualquier orden.",
    entrada="6 LINE del ambiente en L, desordenadas y una invertida",
    esperado="Área 24 m², 6 vértices, empieza en el extremo inicial de la primera línea dibujada",
)
def test_contorno_con_lineas(evidencia):
    def build(msp):
        lados = list(zip(AMBIENTE_L, AMBIENTE_L[1:] + AMBIENTE_L[:1]))
        msp.add_line(*lados[0])
        msp.add_line(*lados[3])
        msp.add_line(lados[1][1], lados[1][0])  # invertida
        for a, b in (lados[5], lados[2], lados[4]):
            msp.add_line(a, b)

    plano = parse_dxf(_dxf(build))
    evidencia["obtenido"] = f"área={plano.area_m2}, vértices={len(plano.vertices)}, inicio={plano.origin}"
    assert plano.area_m2 == pytest.approx(24.0)
    assert len(plano.vertices) == 6
    assert plano.origin == pytest.approx((0.0, 0.0))
    assert plano.vertices[1] == pytest.approx((6.0, 0.0))


@pytest.mark.evidencia(
    id="BU-116",
    nombre="Importar DXF: elige el contorno más grande y lee el DXF que exporta MetriK",
    requisito="RF-11, RF-12",
    objetivo="Verificar que se ignoran muebles, cotas y textos y que el DXF exportado por la app se puede reimportar.",
    entrada="DXF exportado por MetriK del ambiente en L (con cotas y rótulo) + un mueble 1×1 m",
    esperado="Área 24 m², capa MUROS",
)
def test_contorno_mayor_y_reimportar(evidencia):
    texto = build_dxf(AMBIENTE_L, DxfMetadata(title="Aula", project="P", author="A", scale_denominator=50))
    doc = ezdxf.read(io.StringIO(texto))
    doc.modelspace().add_lwpolyline([(1, 1), (2, 1), (2, 2), (1, 2)], close=True)
    buf = io.StringIO()
    doc.write(buf)
    plano = parse_dxf(buf.getvalue().encode())
    evidencia["obtenido"] = f"área={plano.area_m2}, capa={plano.layer}"
    assert plano.area_m2 == pytest.approx(24.0)
    assert plano.layer == "MUROS"


@pytest.mark.evidencia(
    id="BU-118",
    nombre="Importar DXF: ignora el marco del plano y permite elegir la capa",
    requisito="RF-11",
    objetivo="Verificar que el marco o cajetín de LibreCAD (más grande que el ambiente) no se toma como contorno.",
    entrada="Marco 30×20 m en capa 'Marco', ambiente 5×4 m en capa '0' y terreno 12×10 en capa 'Vecino'",
    esperado="Sin capa: el de mayor área fuera del marco (120 m², 'Vecino'); con capa '0': 20 m²",
)
def test_ignora_marco_y_elige_capa(evidencia):
    def build(msp):
        msp.add_lwpolyline([(-5, -5), (25, -5), (25, 15), (-5, 15)], close=True, dxfattribs={"layer": "Marco"})
        msp.add_lwpolyline(RECTANGULO_5x4, close=True, dxfattribs={"layer": "0"})
        msp.add_lwpolyline([(8, 0), (20, 0), (20, 10), (8, 10)], close=True, dxfattribs={"layer": "Vecino"})

    data = _dxf(build)
    auto = parse_dxf(data)
    capa = parse_dxf(data, layer="0")
    evidencia["obtenido"] = f"auto: {auto.area_m2} m² ({auto.layer}); capa 0: {capa.area_m2} m²"
    assert (auto.area_m2, auto.layer) == (pytest.approx(120.0), "Vecino")
    assert capa.area_m2 == pytest.approx(20.0)
    with pytest.raises(DxfImportError, match="capa"):
        parse_dxf(data, layer="NoExiste")


@pytest.mark.evidencia(
    id="BU-117",
    nombre="Importar DXF: archivo sin contorno cerrado o que no es DXF",
    requisito="EX-05",
    objetivo="Verificar que se explica el problema en vez de fallar.",
    entrada="DXF con dos líneas sueltas; bytes que no son DXF",
    esperado="DxfImportError con mensaje",
)
def test_errores(evidencia):
    abierto = _dxf(lambda msp: (msp.add_line((0, 0), (5, 0)), msp.add_line((5, 0), (5, 4))))
    with pytest.raises(DxfImportError, match="contorno cerrado"):
        parse_dxf(abierto)
    with pytest.raises(DxfImportError):
        parse_dxf(b"esto no es un dxf")
    evidencia["obtenido"] = "DxfImportError en ambos casos"

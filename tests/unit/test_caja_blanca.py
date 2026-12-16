"""Pruebas unitarias de caja blanca: ramas que `pytest --cov-branch` mostró sin cubrir en los módulos críticos.

Cada prueba (BB-xx) apunta a una rama concreta (`archivo:línea`) de geometría, suavizado, GPS, escala o DXF.
Son deterministas: sin azar, sin reloj y sin base de datos.
"""

import io
import math

import ezdxf
import pytest

from app.services.dxf_export import DxfMetadata, build_dxf
from app.services.dxf_import import MAX_BYTES, DxfImportError, parse_dxf
from app.services.geometry import GeometryError, analyze
from app.services.gps import error_metrics, kalman_smooth
from app.services.gps_core import GpsReading, to_enu
from app.services.gps_precision import _duration_s, fix_vertex, stop_and_go_vertices, track_residual_sigma
from app.services.gps_reference import evaluate
from app.services.scale import STANDARD_SCALES, meters_per_pixel, pixels_to_meters, suggest_scale
from app.services.smoothing import dominant_orientation, moving_average, rdp, smooth_track
from tests.helpers import RECTANGULO_5x4

META = DxfMetadata(title="Aula 201", project="Pabellón A", author="Ana", scale_denominator=50)


def _evidencia(id_, nombre, rama, objetivo, entrada, esperado):
    return pytest.mark.evidencia(
        id=id_, nombre=nombre, requisito=f"Rama {rama}", objetivo=objetivo, entrada=entrada, esperado=esperado
    )


# ----------------------------------------------------------------------------- escala (scale.py)


@_evidencia(
    "BB-01", "Escala sugerida cuando el plano no cabe en ninguna escala estándar", "scale.py:36",
    "Cubrir el retorno de respaldo de suggest_scale.", "Terreno de 5000 × 5000 m", "La escala más pequeña de la lista",
)
def test_escala_sugerida_de_respaldo(evidencia):
    r = suggest_scale(5000, 5000)
    evidencia["obtenido"] = f"1:{r}"
    assert r == STANDARD_SCALES[-1]


@_evidencia(
    "BB-02", "Calibración con distancia real no positiva", "scale.py:42",
    "La distancia real debe ser > 0.", "p1=(0,0), p2=(10,0), distancia real 0 y -3", "GeometryError",
)
def test_calibracion_distancia_no_positiva():
    for real in (0, -3):
        with pytest.raises(GeometryError, match="mayor que cero"):
            meters_per_pixel((0, 0), (10, 0), real)


@_evidencia(
    "BB-03", "Calibración con puntos coincidentes", "scale.py:45",
    "Dos puntos iguales no definen una distancia en píxeles.", "p1 = p2 = (5, 5), 2 m", "GeometryError",
)
def test_calibracion_puntos_coincidentes():
    with pytest.raises(GeometryError, match="no pueden coincidir"):
        meters_per_pixel((5, 5), (5, 5), 2.0)


@_evidencia(
    "BB-04", "Píxeles a metros invierte el eje Y", "scale.py:50",
    "El eje Y de la imagen apunta hacia abajo.", "(10, 20) y (0, 4) px a 0,5 m/px", "(5, -10) y (0, -2)",
)
def test_pixeles_a_metros_invierte_y(evidencia):
    r = pixels_to_meters([(10, 20), (0, 4)], 0.5)
    evidencia["obtenido"] = str(r)
    assert r == [(5.0, -10.0), (0.0, -2.0)]


# ----------------------------------------------------------------------------- suavizado (smoothing.py)


@_evidencia(
    "BB-05", "RDP con menos de 3 puntos", "smoothing.py:36",
    "Con 0, 1 o 2 puntos no hay nada que simplificar.", "[], [(0,0)], [(0,0),(1,1)]", "Devuelve una copia igual",
)
def test_rdp_menos_de_tres_puntos():
    for pts in ([], [(0.0, 0.0)], [(0.0, 0.0), (1.0, 1.0)]):
        out = rdp(pts, 0.1)
        assert out == pts
        assert out is not pts


@_evidencia(
    "BB-06", "Orientación dominante sin lados o con lados que se anulan", "smoothing.py:63",
    "Si la suma ponderada de 4θ es nula, la orientación es 0.", "[] y dos lados a 0° y 45° de igual longitud", "0.0",
)
def test_orientacion_dominante_degenerada():
    assert dominant_orientation([]) == 0.0
    assert dominant_orientation([(1.0, 0.0), (math.cos(math.pi / 4), math.sin(math.pi / 4))]) == 0.0


@_evidencia(
    "BB-07", "Media móvil con ventana 1 o trazo corto", "smoothing.py:75",
    "No se filtra si la ventana es ≤ 1 o el trazo no es más largo que la ventana.", "Ventana 1 y ventana 5 con 3 puntos",
    "Los puntos quedan igual",
)
def test_media_movil_sin_efecto():
    pts = [(0.0, 0.0), (1.0, 0.5), (2.0, 0.0)]
    assert moving_average(pts, 1) == pts
    assert moving_average(pts, 5) == pts


@_evidencia(
    "BB-08", "Recorrido con menos de 3 puntos distintos", "smoothing.py:233",
    "Los puntos repetidos no cuentan como puntos distintos.", "[(0,0), (0,0), (1,0)]", "GeometryError",
)
def test_suavizado_pocos_puntos_distintos():
    with pytest.raises(GeometryError, match="al menos 3 puntos distintos"):
        smooth_track([(0.0, 0.0), (0.0, 0.0), (1.0, 0.0)])


@_evidencia(
    "BB-09", "Puntos consecutivos repetidos no cambian el resultado", "smoothing.py:230",
    "Cada esquina marcada dos veces (el usuario se queda quieto) da el mismo plano.",
    "Rectángulo 5×4 con cada esquina duplicada", "Área 20 m²",
)
def test_suavizado_ignora_puntos_repetidos(evidencia):
    corners = [p for p in RECTANGULO_5x4 for _ in range(2)]
    r = smooth_track(corners)
    a = analyze(r.vertices).area_m2
    evidencia["obtenido"] = f"área={a:.4f}"
    assert a == pytest.approx(20.0, rel=1e-3)


@_evidencia(
    "BB-10", "Recorrido demasiado corto tras descartar lados menores a min_edge", "smoothing.py:251",
    "Si los lados quedan < 3 tras el filtro, el polígono no se forma.", "Esquinas separadas 1 cm con min_edge_m = 0,05",
    "GeometryError",
)
def test_suavizado_lados_demasiado_cortos():
    with pytest.raises(GeometryError):
        smooth_track([(0.0, 0.0), (0.01, 0.0), (0.01, 0.01), (0.0, 0.01)], corners=[(0.0, 0.0), (0.01, 0.0), (0.01, 0.01), (0.0, 0.01)])


# ----------------------------------------------------------------------------- GPS (gps_core, gps, gps_precision, gps_reference)


@_evidencia(
    "BB-11", "Proyección ENU de una lista vacía", "gps_core.py:36",
    "Sin lecturas no hay puntos.", "[]", "[]",
)
def test_enu_lista_vacia():
    assert to_enu([]) == []


@_evidencia(
    "BB-12", "Kalman con menos de 2 puntos", "gps.py:86",
    "Con 1 punto el filtro devuelve el mismo punto.", "[(3, 4)]", "[(3, 4)]",
)
def test_kalman_un_punto():
    assert kalman_smooth([(3.0, 4.0)], [0.0], [5.0]) == [(3.0, 4.0)]


@_evidencia(
    "BB-13", "Margen de error con menos de 2 lecturas", "gps.py:172",
    "Se necesitan al menos 2 lecturas para estimar el error.", "1 lectura", "GeometryError",
)
def test_margen_error_una_lectura():
    with pytest.raises(GeometryError, match="al menos 2 lecturas"):
        error_metrics([GpsReading(lat=-8.1, lon=-79.0)])


@_evidencia(
    "BB-14", "Fijar una esquina sin lecturas", "gps_precision.py:84",
    "Una esquina sin lecturas no se puede fijar.", "points=[]", "GeometryError",
)
def test_fijar_esquina_sin_lecturas():
    with pytest.raises(GeometryError, match="No hay lecturas"):
        fix_vertex([], [], 10.0)


@_evidencia(
    "BB-15", "Esquina con pocas lecturas conserva todas aunque se alejen", "gps_precision.py:90",
    "Si el filtro de atípicos dejaría < 3 lecturas, se usan todas.", "2 lecturas separadas 4 m",
    "used=2, rejected=0, punto en el medio",
)
def test_fijar_esquina_pocas_lecturas(evidencia):
    fix = fix_vertex([(0.0, 0.0), (4.0, 0.0)], [1.0, 1.0], 10.0)
    evidencia["obtenido"] = f"used={fix.used}, rejected={fix.rejected}, punto={fix.point}"
    assert (fix.used, fix.rejected) == (2, 0)
    assert fix.point == pytest.approx((2.0, 0.0))


@_evidencia(
    "BB-16", "Duración de una visita con y sin marcas de tiempo", "gps_precision.py:130-133",
    "Con marcas: máx − mín + 1 s. Sin ellas: 1 lectura por segundo.", "5 lecturas con t=10..14 y 5 sin t",
    "5,0 s en ambos casos; con t=10 y t=40: 31,0 s",
)
def test_duracion_de_visita():
    sin_t = [GpsReading(lat=0, lon=0) for _ in range(5)]
    con_t = [GpsReading(lat=0, lon=0, timestamp_s=10 + i) for i in range(5)]
    espaciadas = [GpsReading(lat=0, lon=0, timestamp_s=t) for t in (10.0, 40.0)]
    assert _duration_s(sin_t) == 5.0
    assert _duration_s(con_t) == 5.0
    assert _duration_s(espaciadas) == 31.0


@_evidencia(
    "BB-22", "Stop-and-go con menos de 3 esquinas distintas", "gps_precision.py:165",
    "Con 2 esquinas fijadas no hay polígono (EX-05).", "Lecturas quietas sobre las esquinas 0 y 1 solamente", "GeometryError",
)
def test_stop_and_go_pocas_esquinas():
    lecturas = [GpsReading(lat=-8.0, lon=-79.0, timestamp_s=float(i), vertex_id=0) for i in range(5)]
    lecturas += [GpsReading(lat=-8.0, lon=-78.9999, timestamp_s=float(10 + i), vertex_id=1) for i in range(5)]
    with pytest.raises(GeometryError, match="Solo 2 esquinas"):
        stop_and_go_vertices(lecturas, (-8.0, -79.0))


@_evidencia(
    "BB-23", "σ residual sin lecturas lejos de los vértices", "gps_precision.py:214",
    "Si todas las lecturas están cerca de un vértice no hay residuos: se usa la σ mínima.",
    "Trazo = los propios vértices, radio de exclusión 1 m", "MIN_SIGMA_M (0,3 m)",
)
def test_sigma_residual_sin_residuos():
    cuadro = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]
    assert track_residual_sigma(cuadro, cuadro, 1.0) == pytest.approx(0.3)


_REF = [{"lat": -8.0, "lon": -79.0}, {"lat": -8.0, "lon": -78.9999}, {"lat": -7.9999, "lon": -78.9999}]
_MEDIDO = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]
_PUNTOS = [{"lat": -8.0, "lon": -79.0, "accuracy_m": 5.0, "timestamp_s": 0.0}]


def _evaluar(**kw):
    base = dict(
        reference_type="catastro", measured_vertices=_MEDIDO, gps_points=_PUNTOS, transport="walk",
        real_area_m2=100.0, real_perimeter_m=40.0, reference_vertices=None,
    )
    return evaluate(**{**base, **kw})


@_evidencia(
    "BB-17", "Validación por referencia: tipo inválido, referencia corta o sin lecturas válidas", "gps_reference.py:54,59,64",
    "Cubrir las tres validaciones de entrada.", "tipo 'xyz'; 2 esquinas de referencia; lecturas con accuracy 500 m",
    "GeometryError en cada caso",
)
def test_referencia_validaciones():
    with pytest.raises(GeometryError, match="Tipo de referencia"):
        _evaluar(reference_type="xyz")
    with pytest.raises(GeometryError, match="al menos 3 esquinas"):
        _evaluar(reference_vertices=_REF[:2])
    malas = [{"lat": -8.0, "lon": -79.0, "accuracy_m": 500.0, "timestamp_s": 0.0}]
    with pytest.raises(GeometryError, match="lecturas GPS válidas"):
        _evaluar(reference_vertices=_REF, gps_points=malas)


@_evidencia(
    "BB-18", "Validación por referencia con esquinas oficiales", "gps_reference.py:65-69",
    "Con vértices de referencia se calcula el error por esquina y se usan sus medidas si faltan las reales.",
    "Referencia de 3 esquinas, sin área ni perímetro reales", "Un error por esquina de referencia y área real > 0",
)
def test_referencia_con_vertices(evidencia):
    r = _evaluar(reference_vertices=_REF, real_area_m2=None, real_perimeter_m=None)
    evidencia["obtenido"] = f"real_area={r.real_area_m2}"
    assert r.real_area_m2 and r.real_area_m2 > 0


# ----------------------------------------------------------------------------- DXF (dxf_export, dxf_import)


@_evidencia(
    "BB-19", "Exportar solo el trazo crudo sin trazo crudo", "dxf_export.py:60",
    "only_raw exige raw_trace.", "build_dxf(rect, META, only_raw=True)", "ValueError",
)
def test_dxf_only_raw_sin_trazo():
    with pytest.raises(ValueError, match="only_raw requiere raw_trace"):
        build_dxf(RECTANGULO_5x4, META, only_raw=True)


@_evidencia(
    "BB-20", "Importar DXF demasiado grande o con unidad desconocida", "dxf_import.py:65,67",
    "Rechazar archivos > 10 MB y unidades que no existen.", "10 MB + 1 byte; units='parsec'", "DxfImportError",
)
def test_dxf_import_entradas_invalidas():
    with pytest.raises(DxfImportError, match="10 MB"):
        parse_dxf(b"0" * (MAX_BYTES + 1))
    with pytest.raises(DxfImportError, match="Unidad desconocida"):
        parse_dxf(b"", units="parsec")


def _dxf(build) -> bytes:
    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 6
    build(doc.modelspace())
    buf = io.StringIO()
    doc.write(buf)
    return buf.getvalue().encode("utf-8")


@_evidencia(
    "BB-21", "Importar contornos POLYLINE 2D, polilíneas cerradas por coincidencia y descartar POLYLINE 3D",
    "dxf_import.py:131-138",
    "Cubrir POLYLINE 2D cerrada, LWPOLYLINE abierta con último = primero y POLYLINE 3D (se ignora).",
    "Tres DXF: POLYLINE 2D 5×4 cerrada; LWPOLYLINE abierta de 5 puntos que vuelve al inicio; solo una POLYLINE 3D",
    "Área 20 m² en los dos primeros; error 'no se encontró contorno' en el tercero",
)
def test_dxf_import_tipos_de_polilinea(evidencia):
    p2d = parse_dxf(_dxf(lambda m: m.add_polyline2d(RECTANGULO_5x4, close=True)))
    abierta = parse_dxf(_dxf(lambda m: m.add_lwpolyline([*RECTANGULO_5x4, RECTANGULO_5x4[0]], close=False)))
    evidencia["obtenido"] = f"áreas={p2d.area_m2}, {abierta.area_m2}"
    assert p2d.area_m2 == pytest.approx(20.0)
    assert abierta.area_m2 == pytest.approx(20.0)
    with pytest.raises(DxfImportError):
        parse_dxf(_dxf(lambda m: m.add_polyline3d([(x, y, 0) for x, y in RECTANGULO_5x4], close=True)))

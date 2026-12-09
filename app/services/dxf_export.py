"""Exportación del plano a DXF (estándar abierto CAD). Ver docs/03-algoritmos.md, sección 7.

- Coordenadas en metros reales ($INSUNITS = 6); la escala se aplica al imprimir y se
  usa para dimensionar textos, flechas y el rótulo como se verían en el papel.
- Capas: MUROS, COTAS, TEXTO, ROTULO y, si se pide, CRUDO (trazo sin suavizar, para la validación OE3).
"""

import io
from dataclasses import dataclass
from datetime import date

import ezdxf
from ezdxf import bbox
from ezdxf.enums import TextEntityAlignment

from app.services.geometry import Point, analyze
from app.services.raw_trace import trace_metrics
from app.services.scale import validate_scale

LAYERS = {
    "MUROS": {"color": 7, "lineweight": 50},
    "COTAS": {"color": 1, "lineweight": 18},
    "TEXTO": {"color": 3, "lineweight": 18},
    "ROTULO": {"color": 5, "lineweight": 25},
    "CRUDO": {"color": 6, "lineweight": 13},  # magenta fino: se distingue de MUROS al superponerlos
}
TEXT_HEIGHT_MM = 2.5  # altura de texto en el papel
TITLE_TEXT_HEIGHT_MM = 4.0
DIM_OFFSET_MM = 8.0  # separación de la cota respecto al muro, en el papel


@dataclass(frozen=True)
class DxfMetadata:
    title: str
    project: str
    author: str
    scale_denominator: int
    survey_date: date | None = None


def _paper(mm: float, denominator: int) -> float:
    """Milímetros en el papel → metros en el modelo."""
    return mm * denominator / 1000.0


def build_dxf(
    vertices: list[Point],
    meta: DxfMetadata,
    *,
    raw_trace: list[Point] | None = None,
    only_raw: bool = False,
) -> str:
    """Genera el DXF del plano y lo devuelve como texto.

    - `raw_trace`: trazo sin suavizar (ver `app.services.raw_trace`); se dibuja en la capa CRUDO con su
      área, su perímetro y la diferencia respecto al plano suavizado.
    - `only_raw`: dibuja solo el trazo crudo (sin MUROS ni cotas), para medirlo aparte en CAD.
    """
    if only_raw and raw_trace is None:
        raise ValueError("only_raw requiere raw_trace")
    denominator = validate_scale(meta.scale_denominator)
    analysis = analyze(vertices)
    poly = analysis.vertices
    ccw = analysis.orientation == "antihorario"

    doc = ezdxf.new("R2010", setup=True)
    doc.header["$INSUNITS"] = 6  # metros
    doc.header["$MEASUREMENT"] = 1  # métrico
    doc.header["$LUNITS"] = 2  # decimal
    for name, attrs in LAYERS.items():
        doc.layers.add(name, color=attrs["color"], lineweight=attrs["lineweight"])

    text_h = _paper(TEXT_HEIGHT_MM, denominator)
    dimstyle = doc.dimstyles.new("METRIK")
    dimstyle.dxf.dimtxt = text_h
    dimstyle.dxf.dimasz = text_h
    dimstyle.dxf.dimexo = text_h / 2
    dimstyle.dxf.dimexe = text_h / 2
    dimstyle.dxf.dimgap = text_h / 4
    dimstyle.dxf.dimdec = 2
    dimstyle.dxf.dimtad = 1
    dimstyle.dxf.dimpost = "<> m"

    msp = doc.modelspace()
    n = len(poly)

    # Trazo crudo (antes del suavizado)
    if raw_trace is not None:
        msp.add_lwpolyline(raw_trace, close=True, dxfattribs={"layer": "CRUDO"})

    # Muros
    if not only_raw:
        msp.add_lwpolyline(poly, close=True, dxfattribs={"layer": "MUROS"})

    # Cotas alineadas por muro, desplazadas hacia afuera del ambiente
    offset = _paper(DIM_OFFSET_MM, denominator)
    for i in range(0 if only_raw else n):
        p1, p2 = poly[i], poly[(i + 1) % n]
        # ezdxf coloca la cota a la izquierda de p1→p2 con distancia positiva.
        # En sentido antihorario el exterior está a la derecha → distancia negativa.
        distance = -offset if ccw else offset
        dim = msp.add_aligned_dim(
            p1=p1, p2=p2, distance=distance, dimstyle="METRIK", dxfattribs={"layer": "COTAS"}
        )
        dim.render()

    # Área y perímetro en el centro del ambiente
    cx = sum(p[0] for p in poly) / n
    cy = sum(p[1] for p in poly) / n
    summary: list[str] = []
    if not only_raw:
        summary += [f"Area: {analysis.area_m2:.2f} m2", f"Perimetro: {analysis.perimeter_m:.2f} m"]
    if raw_trace is not None:
        raw_area, raw_perimeter = trace_metrics(raw_trace)
        summary += [f"Crudo: Area: {raw_area:.2f} m2", f"Crudo: Perimetro: {raw_perimeter:.2f} m"]
        if not only_raw:
            summary.append(
                f"Diferencia suavizado - crudo: Area {analysis.area_m2 - raw_area:+.2f} m2, "
                f"Perimetro {analysis.perimeter_m - raw_perimeter:+.2f} m"
            )
    for k, line in enumerate(summary):
        msp.add_text(line, height=text_h, dxfattribs={"layer": "TEXTO"}).set_placement(
            (cx, cy - k * text_h * 1.8), align=TextEntityAlignment.MIDDLE_CENTER
        )

    # Rótulo debajo del plano
    drawn = [*poly, *(raw_trace or [])] if not only_raw else list(raw_trace or [])
    min_x = min(p[0] for p in drawn)
    max_x = max(p[0] for p in drawn)
    min_y = min(p[1] for p in drawn)
    width = max(max_x - min_x, _paper(120, denominator))
    height = _paper(28, denominator)
    top = min_y - _paper(20, denominator)
    x0, y0 = min_x, top - height
    msp.add_lwpolyline(
        [(x0, y0), (x0 + width, y0), (x0 + width, top), (x0, top)], close=True, dxfattribs={"layer": "ROTULO"}
    )
    lines = [
        (meta.title, _paper(TITLE_TEXT_HEIGHT_MM, denominator)),
        (f"Proyecto: {meta.project}", text_h),
        (f"Escala 1:{denominator}   Unidades: metros", text_h),
        (f"Autor: {meta.author}   Fecha: {(meta.survey_date or date.today()).isoformat()}", text_h),
        ("Generado por MetriK", text_h),
    ]
    y = top - _paper(5, denominator)
    for text, h in lines:
        msp.add_text(text, height=h, dxfattribs={"layer": "ROTULO"}).set_placement(
            (x0 + _paper(4, denominator), y), align=TextEntityAlignment.MIDDLE_LEFT
        )
        y -= h * 1.6

    # Extensión del dibujo y vista inicial: AutoCAD/LibreCAD abren el plano centrado y completo
    # (sin esto $EXTMIN/$EXTMAX quedan vacíos y el visor arranca en el origen, con la figura a un costado).
    extents = bbox.extents(msp, fast=True)
    if extents.has_data:
        # ezdxf copia la extensión del layout al encabezado al escribir.
        msp.dxf.extmin = (extents.extmin.x, extents.extmin.y, 0)
        msp.dxf.extmax = (extents.extmax.x, extents.extmax.y, 0)
        doc.set_modelspace_vport(
            height=max(extents.size.y, extents.size.x * 0.6) * 1.1,
            center=(extents.center.x, extents.center.y),
        )

    stream = io.StringIO()
    doc.write(stream)
    return stream.getvalue()

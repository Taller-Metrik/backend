"""Importación de planos DXF de LibreCAD/AutoCAD (RF-11, observación del profesor).

El plano oficial se importa en formato CAD (no como imagen) para tener sus medidas reales y hacer el *match* con el
recorrido. El contorno se toma de:

1. La polilínea cerrada (LWPOLYLINE / POLYLINE 2D) de mayor área del espacio modelo, o
2. si se dibujó muro por muro, el ciclo cerrado de mayor área que forman las LINE.

Las coordenadas se pasan a metros según ``$INSUNITS`` (LibreCAD guarda mm por defecto) y se **anclan al punto de
partida**: el primer vértice del contorno (donde empezó el dibujo) queda en (0, 0), igual que H1 del recorrido
caminado. Así el plano ya no aparece desplazado: comparte origen con la medición.
"""

import io
import re
from dataclasses import dataclass

import ezdxf
from ezdxf import recover

from app.services.geometry import GeometryError, Point, analyze, euclidean, normalize_polygon, signed_area

MAX_BYTES = 10 * 1024 * 1024

# $INSUNITS → (nombre, metros por unidad). 0 = sin unidades.
UNITS: dict[int, tuple[str, float]] = {
    1: ("in", 0.0254),
    2: ("ft", 0.3048),
    4: ("mm", 0.001),
    5: ("cm", 0.01),
    6: ("m", 1.0),
    14: ("dm", 0.1),
}
UNITS_BY_NAME: dict[str, float] = {name: factor for name, factor in UNITS.values()}

_JOIN_TOL = 1e-6  # tolerancia relativa al tamaño del dibujo para unir extremos de líneas
_WALL_LAYER = re.compile(r"muro|pared|wall|perimetr|contorno|lindero|terreno", re.IGNORECASE)
_IGNORED_LAYER = re.compile(r"rotulo|rótulo|cajetin|cajetín|marco|margen|title|border|frame|cota|dim|texto|text",
                            re.IGNORECASE)


class DxfImportError(ValueError):
    """El archivo no es un DXF legible o no tiene un contorno cerrado."""


@dataclass(frozen=True)
class ImportedPlan:
    vertices: list[Point]  # metros, anclados: vertices[0] == (0, 0)
    area_m2: float
    perimeter_m: float
    wall_lengths_m: list[float]
    origin: Point  # punto de partida en coordenadas del dibujo, ya en metros
    units: str
    units_assumed: bool  # True si el DXF no declaraba unidades y se asumió metros
    layer: str


def parse_dxf(data: bytes, units: str | None = None, layer: str | None = None) -> ImportedPlan:
    """Lee el DXF y devuelve el contorno del plano en metros, anclado a su punto de partida.

    ``units`` fuerza la unidad del dibujo (``mm``, ``cm``, ``m``…) cuando el archivo no la declara bien.
    ``layer`` toma el contorno solo de esa capa.
    """
    if len(data) > MAX_BYTES:
        raise DxfImportError("El archivo DXF supera los 10 MB")
    if units is not None and units not in UNITS_BY_NAME:
        raise DxfImportError(f"Unidad desconocida '{units}'. Usa una de: {', '.join(UNITS_BY_NAME)}")
    doc = _read(data)

    if units is not None:
        unit_name, factor, assumed = units, UNITS_BY_NAME[units], False
    else:
        code = int(doc.header.get("$INSUNITS", 0) or 0)
        unit_name, factor = UNITS.get(code, ("m", 1.0))
        assumed = code not in UNITS

    layer, raw = _pick_outline(_closed_polylines(doc) + _line_cycles(doc), layer)
    try:
        poly = normalize_polygon([(x * factor, y * factor) for x, y in raw])
        ox, oy = poly[0]
        anchored = [(x - ox, y - oy) for x, y in poly]
        analysis = analyze(anchored)
    except GeometryError as exc:
        raise DxfImportError(str(exc)) from None
    return ImportedPlan(
        vertices=analysis.vertices,
        area_m2=analysis.area_m2,
        perimeter_m=analysis.perimeter_m,
        wall_lengths_m=analysis.wall_lengths_m,
        origin=(ox, oy),
        units=unit_name,
        units_assumed=assumed,
        layer=layer,
    )


def _pick_outline(candidates: list[tuple[str, list[Point]]], layer: str | None) -> tuple[str, list[Point]]:
    """El contorno de mayor área, priorizando capas de muros y descartando marco, rótulo, cotas y textos.

    Un plano de LibreCAD suele traer un marco o cajetín cerrado alrededor del dibujo, más grande que el ambiente.
    """
    if layer is not None:
        candidates = [c for c in candidates if c[0].casefold() == layer.casefold()]
        if not candidates:
            raise DxfImportError(f"La capa '{layer}' no tiene un contorno cerrado")
    else:
        usable = [c for c in candidates if not _IGNORED_LAYER.search(c[0])] or candidates
        preferred = [c for c in usable if _WALL_LAYER.search(c[0])]
        candidates = preferred or usable
    if not candidates:
        raise DxfImportError(
            "No se encontró un contorno cerrado. Dibuja el perímetro en LibreCAD con una polilínea cerrada "
            "o con líneas que se unan en sus extremos."
        )
    return max(candidates, key=lambda c: abs(signed_area(c[1])))


def _read(data: bytes):
    try:
        doc, _auditor = recover.read(io.BytesIO(data))
    except (ezdxf.DXFStructureError, ezdxf.DXFError, UnicodeDecodeError, ValueError) as exc:
        raise DxfImportError(f"El archivo no es un DXF válido: {exc}") from None
    return doc


def _closed_polylines(doc) -> list[tuple[str, list[Point]]]:
    out: list[tuple[str, list[Point]]] = []
    msp = doc.modelspace()
    for e in msp.query("LWPOLYLINE"):
        pts = [(float(x), float(y)) for x, y in e.get_points("xy")]
        if e.closed or (len(pts) > 3 and euclidean(pts[0], pts[-1]) < 1e-9):
            out.append((e.dxf.layer, pts))
    for e in msp.query("POLYLINE"):
        if not e.is_2d_polyline:
            continue
        pts = [(float(v.dxf.location.x), float(v.dxf.location.y)) for v in e.vertices]
        if e.is_closed or (len(pts) > 3 and euclidean(pts[0], pts[-1]) < 1e-9):
            out.append((e.dxf.layer, pts))
    return [(layer, pts) for layer, pts in out if len(pts) >= 3]


def _line_cycles(doc) -> list[tuple[str, list[Point]]]:
    """Ciclos cerrados formados por LINE (muro por muro), en el orden en que se dibujaron.

    Cada ciclo empieza en el extremo inicial de su primera línea dibujada (el punto de partida del dibujante).
    """
    lines = [
        (e.dxf.layer, (e.dxf.start.x, e.dxf.start.y), (e.dxf.end.x, e.dxf.end.y))
        for e in doc.modelspace().query("LINE")
    ]
    lines = [ln for ln in lines if euclidean(ln[1], ln[2]) > 0]
    if len(lines) < 3:
        return []
    span = max(max(abs(c) for p in (a, b) for c in p) for _, a, b in lines) or 1.0
    tol = max(span * _JOIN_TOL, 1e-9)

    used = [False] * len(lines)
    cycles: list[tuple[str, list[Point]]] = []
    for i, (layer, start, end) in enumerate(lines):
        if used[i]:
            continue
        chain, idx, current = [start], [i], end
        while euclidean(current, start) > tol:
            nxt = next(
                (
                    (j, b if euclidean(a, current) <= tol else a)
                    for j, (_, a, b) in enumerate(lines)
                    if not used[j] and j not in idx and (euclidean(a, current) <= tol or euclidean(b, current) <= tol)
                ),
                None,
            )
            if nxt is None:
                break
            j, far = nxt
            chain.append(current)
            idx.append(j)
            current = far
        if euclidean(current, start) <= tol and len(chain) >= 3:
            for j in idx:
                used[j] = True
            cycles.append((layer, chain))
    return cycles

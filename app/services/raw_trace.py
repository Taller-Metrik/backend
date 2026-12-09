"""Trazo crudo de un recorrido: lo que captó el celular ANTES del suavizado.

Sirve para la validación experimental (OE3): exportar el trazo sin suavizar a DXF, medirlo en
AutoCAD/LibreCAD y compararlo con el plano suavizado y con la wincha. Si solo se exportara el plano
suavizado, compararlo con la app daría 0 de error y no mediría nada.

El trazo queda en el mismo marco de coordenadas que `Survey.vertices`, así ambos se superponen:
- Interior: lo que entró a `smooth_track` (las esquinas marcadas si las hay, si no el recorrido del
  odómetro). El suavizado gira y traslada solo internamente y devuelve los vértices en ese marco.
- Exterior: TODAS las lecturas GPS (sin filtros de precisión, señal ni saltos), proyectadas con el
  mismo origen que el polígono (`uncertainty.origin_latlon`).
- Plano importado: sus esquinas (no se suaviza).
"""

from collections.abc import Sequence
from typing import Any

from app.services.geometry import Point, euclidean, signed_area
from app.services.gps_core import GpsReading, to_enu
from app.services.smoothing import path_length

_EPS = 1e-9


def _clean(points: Sequence[Sequence[float]]) -> list[Point]:
    """Puntos como tuplas, sin repetidos consecutivos ni el punto de cierre duplicado."""
    cleaned: list[Point] = []
    for p in points:
        q = (float(p[0]), float(p[1]))
        if not cleaned or euclidean(cleaned[-1], q) > _EPS:
            cleaned.append(q)
    if len(cleaned) > 1 and euclidean(cleaned[0], cleaned[-1]) <= _EPS:
        cleaned.pop()
    return cleaned


def raw_trace(
    mode: str,
    *,
    raw_points: Sequence[Sequence[float]] | None = None,
    corners: Sequence[Sequence[float]] | None = None,
    gps_points: Sequence[dict[str, Any]] | None = None,
    origin: tuple[float, float] | None = None,
) -> list[Point]:
    """Devuelve el trazo sin suavizar del recorrido, en metros y en el marco del plano."""
    if mode == "exterior":
        readings = [GpsReading(lat=g["lat"], lon=g["lon"]) for g in gps_points or []]
        trace = _clean(to_enu(readings, origin=origin))
    elif mode == "interior":
        trace = _clean(corners if corners else raw_points or [])
    else:
        trace = _clean(corners or [])
    if len(trace) < 3:
        raise ValueError("El trazo crudo necesita al menos 3 puntos distintos para formar un polígono")
    return trace


def trace_metrics(trace: Sequence[Sequence[float]]) -> tuple[float, float]:
    """Área (m²) y perímetro (m) del trazo cerrado sobre sí mismo."""
    pts = _clean(trace)
    return abs(signed_area(pts)), path_length([*pts, pts[0]])

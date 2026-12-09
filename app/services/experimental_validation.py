"""Validación experimental (OE3): la app SIN suavizar, la app suavizada y la wincha.

Por cada caso (un ambiente o un terreno) y cada corrida de la app se compara:

1. el trazo crudo, tal como lo captó el celular (capa CRUDO del DXF «comparar»);
2. el plano suavizado que entrega la app (capa MUROS del mismo DXF);
3. la realidad medida con wincha: cada lado y al menos n − 3 diagonales, 3 lecturas cada una.

Método (para citarlo en el informe):

- **Esquinas según la wincha.** Las distancias medidas fijan la forma del polígono (no su posición). Las
  coordenadas se obtienen por mínimos cuadrados (Gauss-Newton) minimizando Σ(|pᵢ − pⱼ| − dᵢⱼ)², con la
  esquina A en el origen y B sobre el eje x. El residuo RMS indica la coherencia de las medidas.
- **Error de cada esquina.** El plano suavizado se lleva al marco de la wincha con la transformación rígida
  (rotación + traslación, sin escala) de mínimos cuadrados (Kabsch en 2D), probando cada esquina de partida y
  ambos sentidos. eᵢ = |R·aᵢ + t − pᵢ|. El trazo crudo comparte el marco del suavizado, así que se mueve con la
  misma transformación; su error en la esquina i es la distancia de pᵢ al trazo.
- **Área y perímetro.** Wincha: área de las esquinas ajustadas (fórmula de Gauss) y perímetro = suma de los
  lados medidos. Crudo y suavizado: los de su polígono. Error = valor − referencia, en unidades y en %.
- **Resumen.** n, media, desviación estándar muestral, MAE, RMSE, máximo absoluto e IC 95 % de la media por
  bootstrap percentil con semilla fija (resultados reproducibles).
"""

import io
import math
import random
import statistics
from collections.abc import Sequence
from dataclasses import dataclass

import ezdxf

from app.services.dxf_import import UNITS
from app.services.geometry import GeometryError, Point, analyze, area, perimeter
from app.services.raw_trace import trace_metrics

BOOTSTRAP_RESAMPLES = 10_000
DEFAULT_SEED = 20261208


@dataclass(frozen=True)
class TapeReading:
    """Una distancia medida con wincha entre dos esquinas (por etiqueta), con sus lecturas repetidas."""

    a: str
    b: str
    readings: tuple[float, ...]

    @property
    def mean(self) -> float:
        return statistics.fmean(self.readings)

    @property
    def sd(self) -> float:
        return statistics.stdev(self.readings) if len(self.readings) > 1 else 0.0


@dataclass(frozen=True)
class TapeFit:
    corners: list[Point]  # en el orden de las etiquetas
    rms_residual_m: float
    max_residual_m: float


@dataclass(frozen=True)
class Alignment:
    # order[i] = índice del vértice de la app que corresponde a la esquina i de la referencia
    order: list[int]
    rotation_deg: float
    translation: Point
    corner_errors_m: list[float]

    def apply(self, points: Sequence[Point]) -> list[Point]:
        a = math.radians(self.rotation_deg)
        c, s = math.cos(a), math.sin(a)
        tx, ty = self.translation
        return [(c * x - s * y + tx, s * x + c * y + ty) for x, y in points]


@dataclass(frozen=True)
class ComparisonDxf:
    smoothed: list[Point]
    raw: list[Point]


@dataclass(frozen=True)
class Measures:
    area_m2: float
    perimeter_m: float


@dataclass(frozen=True)
class Diff:
    """Valor − referencia."""

    area_m2: float
    area_pct: float
    perimeter_m: float
    perimeter_pct: float


@dataclass(frozen=True)
class RunResult:
    run: str
    tape: Measures
    raw: Measures
    smoothed: Measures
    raw_vs_tape: Diff
    smoothed_vs_tape: Diff
    smoothed_vs_raw: Diff
    smoothed_corner_errors_m: list[float]  # vacío si el suavizado no tiene las mismas esquinas que la wincha
    raw_corner_errors_m: list[float]
    tape_rms_residual_m: float
    warnings: list[str]


@dataclass(frozen=True)
class Summary:
    n: int
    mean: float
    sd: float
    mae: float
    rmse: float
    max_abs: float
    ci95_low: float
    ci95_high: float


# ---------------------------------------------------------------------------------------------- wincha


def _solve(matrix: list[list[float]], rhs: list[float]) -> list[float]:
    """Eliminación gaussiana con pivoteo parcial (sistemas pequeños: 2n − 3 incógnitas)."""
    n = len(rhs)
    m = [row[:] + [rhs[i]] for i, row in enumerate(matrix)]
    scale = max((abs(m[i][i]) for i in range(n)), default=1.0) or 1.0
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[pivot][col]) < 1e-12 * scale:
            raise ValueError(
                "Las medidas de wincha no fijan la forma: agrega diagonales entre esquinas no vecinas"
            )
        m[col], m[pivot] = m[pivot], m[col]
        for r in range(col + 1, n):
            f = m[r][col] / m[col][col]
            if f:
                for c in range(col, n + 1):
                    m[r][c] -= f * m[col][c]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (m[r][n] - sum(m[r][c] * x[c] for c in range(r + 1, n))) / m[r][r]
    return x


def _to_gauge(points: Sequence[Point]) -> list[Point]:
    """Primera esquina en el origen y la segunda sobre el eje x positivo."""
    x0, y0 = points[0]
    a = -math.atan2(points[1][1] - y0, points[1][0] - x0)
    c, s = math.cos(a), math.sin(a)
    return [(c * (x - x0) - s * (y - y0), s * (x - x0) + c * (y - y0)) for x, y in points]


def tape_coordinates(
    labels: Sequence[str], readings: Sequence[TapeReading], *, initial: Sequence[Point], max_iter: int = 100
) -> TapeFit:
    """Esquinas (en el orden de `labels`) que mejor cumplen las distancias medidas con wincha."""
    n = len(labels)
    index = {label: i for i, label in enumerate(labels)}
    if len(initial) != n:
        raise ValueError(f"La aproximación inicial tiene {len(initial)} esquinas y la wincha {n}")
    obs: list[tuple[int, int, float]] = []
    for r in readings:
        if r.a not in index or r.b not in index:
            raise ValueError(f"La medida {r.a}-{r.b} usa una esquina que no está en {list(labels)}")
        obs.append((index[r.a], index[r.b], r.mean))
    unknowns = 2 * n - 3
    if len(obs) < unknowns:
        raise ValueError(
            f"Faltan medidas: con {n} esquinas se necesitan los {n} lados y al menos {n - 3} diagonal(es) "
            f"entre esquinas no vecinas; hay {len(obs)} distancias"
        )

    def column(i: int, axis: int) -> int | None:
        """Columna de la incógnita: A queda fija en el origen y B sobre el eje x (solo varía su x)."""
        if i == 0 or (i == 1 and axis == 1):
            return None
        return 0 if i == 1 else 1 + 2 * (i - 2) + axis

    pts = [list(p) for p in _to_gauge(initial)]
    for _ in range(max_iter):
        jac: list[list[float]] = []
        res: list[float] = []
        for i, j, d in obs:
            dx, dy = pts[i][0] - pts[j][0], pts[i][1] - pts[j][1]
            length = math.hypot(dx, dy) or 1e-12
            res.append(length - d)
            row = [0.0] * unknowns
            for point, sign in ((i, 1.0), (j, -1.0)):
                for axis, comp in ((0, dx), (1, dy)):
                    col = column(point, axis)
                    if col is not None:
                        row[col] += sign * comp / length
            jac.append(row)
        normal = [[sum(r[a] * r[b] for r in jac) for b in range(unknowns)] for a in range(unknowns)]
        grad = [-sum(r[a] * e for r, e in zip(jac, res, strict=True)) for a in range(unknowns)]
        step = _solve(normal, grad)
        for i in range(1, n):
            for axis in (0, 1):
                col = column(i, axis)
                if col is not None:
                    pts[i][axis] += step[col]
        if max(abs(s) for s in step) < 1e-12:
            break

    residuals = [math.dist(pts[i], pts[j]) - d for i, j, d in obs]
    return TapeFit(
        corners=[(p[0], p[1]) for p in pts],
        rms_residual_m=math.sqrt(statistics.fmean(r * r for r in residuals)),
        max_residual_m=max(abs(r) for r in residuals),
    )


def tape_perimeter(labels: Sequence[str], readings: Sequence[TapeReading]) -> float | None:
    """Suma de los lados medidos (consecutivos); None si falta alguno."""
    sides: dict[frozenset[str], list[float]] = {}
    for r in readings:
        sides.setdefault(frozenset((r.a, r.b)), []).append(r.mean)
    total = 0.0
    for i, label in enumerate(labels):
        side = sides.get(frozenset((label, labels[(i + 1) % len(labels)])))
        if side is None:
            return None
        total += statistics.fmean(side)
    return total


# ------------------------------------------------------------------------------------------ alineación


def _kabsch(src: Sequence[Point], dst: Sequence[Point]) -> tuple[float, Point]:
    """Rotación (rad) y traslación que llevan src sobre dst por mínimos cuadrados, sin escala."""
    n = len(src)
    sx, sy = sum(p[0] for p in src) / n, sum(p[1] for p in src) / n
    dx, dy = sum(p[0] for p in dst) / n, sum(p[1] for p in dst) / n
    cross = dot = 0.0
    for (ax, ay), (bx, by) in zip(src, dst, strict=True):
        ax, ay, bx, by = ax - sx, ay - sy, bx - dx, by - dy
        cross += ax * by - ay * bx
        dot += ax * bx + ay * by
    theta = math.atan2(cross, dot)
    c, s = math.cos(theta), math.sin(theta)
    return theta, (dx - (c * sx - s * sy), dy - (s * sx + c * sy))


def align_rigid(app: Sequence[Point], reference: Sequence[Point]) -> Alignment:
    """Alinea los vértices de la app con la referencia probando cada esquina de partida y ambos sentidos."""
    n = len(reference)
    if len(app) != n:
        raise ValueError(f"La app tiene {len(app)} esquinas y la referencia {n}")
    best: Alignment | None = None
    best_cost = math.inf
    for start in range(n):
        for direction in (1, -1):
            order = [(start + direction * i) % n for i in range(n)]
            matched = [app[k] for k in order]
            theta, t = _kabsch(matched, reference)
            moved = Alignment(order, math.degrees(theta), t, []).apply(matched)
            errors = [math.dist(p, q) for p, q in zip(moved, reference, strict=True)]
            cost = sum(e * e for e in errors)
            if cost < best_cost:
                best_cost = cost
                best = Alignment(order, math.degrees(theta), t, errors)
    assert best is not None
    return best


def _distance_to_polyline(p: Point, poly: Sequence[Point]) -> float:
    best = math.inf
    n = len(poly)
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        vx, vy = bx - ax, by - ay
        length2 = vx * vx + vy * vy
        t = 0.0 if length2 == 0 else max(0.0, min(1.0, ((p[0] - ax) * vx + (p[1] - ay) * vy) / length2))
        best = min(best, math.hypot(p[0] - (ax + t * vx), p[1] - (ay + t * vy)))
    return best


# -------------------------------------------------------------------------------------------------- DXF


def read_comparison_dxf(data: bytes) -> ComparisonDxf:
    """Lee el DXF exportado con «DXF comparar» (capas MUROS = suavizado y CRUDO = sin suavizar), en metros."""
    doc = ezdxf.read(io.StringIO(data.decode("utf-8", errors="replace")))
    _, factor = UNITS.get(int(doc.header.get("$INSUNITS", 6) or 6), ("m", 1.0))
    msp = doc.modelspace()

    def layer(name: str) -> list[Point]:
        found = msp.query(f'LWPOLYLINE[layer=="{name}"]')
        if not found:
            raise ValueError(
                f"El DXF no tiene la capa {name}: expórtalo desde la app con «DXF comparar» (suavizado + crudo)"
            )
        return [(x * factor, y * factor) for x, y in found[0].get_points("xy")]

    return ComparisonDxf(smoothed=layer("MUROS"), raw=layer("CRUDO"))


# ------------------------------------------------------------------------------------------- corridas


def _diff(value: Measures, reference: Measures) -> Diff:
    da = value.area_m2 - reference.area_m2
    dp = value.perimeter_m - reference.perimeter_m
    return Diff(da, 100 * da / reference.area_m2, dp, 100 * dp / reference.perimeter_m)


def evaluate_run(
    run: str,
    dxf: ComparisonDxf,
    labels: Sequence[str],
    readings: Sequence[TapeReading],
    *,
    sketch: Sequence[Point] | None = None,
) -> RunResult:
    """Errores de una corrida de la app (crudo y suavizado) frente a la wincha.

    La aproximación inicial del ajuste de la wincha es el plano suavizado (si tiene tantas esquinas como la
    wincha) o, si no, el croquis `sketch` en el orden de `labels`. Del plano suavizado se toma la esquina de
    partida y el sentido cuyas distancias más se parecen a las de la wincha: en un polígono cóncavo (una estrella)
    hay formas «dobladas» que cumplen todas las distancias, así que el ajuste debe partir de la correspondencia
    correcta y no de la que deje menos residuo.
    """
    warnings: list[str] = []
    n = len(labels)
    same_corners = len(dxf.smoothed) == n
    if same_corners:
        index = {label: i for i, label in enumerate(labels)}
        candidates = [[dxf.smoothed[(s + d * i) % n] for i in range(n)] for s in range(n) for d in (1, -1)]

        def mismatch(start: list[Point]) -> float:
            return sum(
                (math.dist(start[index[r.a]], start[index[r.b]]) - r.mean) ** 2
                for r in readings
                if r.a in index and r.b in index
            )

        start = min(candidates, key=mismatch)
    elif sketch is not None:
        start = list(sketch)
        warnings.append(
            f"El plano suavizado tiene {len(dxf.smoothed)} esquinas y la wincha {n}: sin error por esquina del suavizado"
        )
    else:
        raise ValueError(
            f"El plano suavizado tiene {len(dxf.smoothed)} esquinas y la wincha {n}: agrega un croquis "
            "aproximado de las esquinas (en metros) en caso.json"
        )
    fit = tape_coordinates(labels, readings, initial=start)
    try:
        folded = not analyze(fit.corners).is_simple
    except GeometryError:
        folded = True
    if folded:
        warnings.append(
            "Las esquinas según la wincha forman un polígono que se cruza: mide más diagonales "
            "(en figuras cóncavas, también entre puntas no vecinas)"
        )

    tape = Measures(area(fit.corners), tape_perimeter(labels, readings) or perimeter(fit.corners))
    raw_area, raw_perimeter = trace_metrics(dxf.raw)
    raw = Measures(raw_area, raw_perimeter)
    smoothed = Measures(area(dxf.smoothed), perimeter(dxf.smoothed))

    smoothed_errors: list[float] = []
    if same_corners:
        alignment = align_rigid(dxf.smoothed, fit.corners)
        smoothed_errors = alignment.corner_errors_m
        moved_raw = alignment.apply(dxf.raw)
    else:
        theta, t = _kabsch(list(sketch or []), fit.corners)
        moved_raw = Alignment([], math.degrees(theta), t, []).apply(dxf.raw)
    raw_errors = [_distance_to_polyline(p, moved_raw) for p in fit.corners]

    return RunResult(
        run=run,
        tape=tape,
        raw=raw,
        smoothed=smoothed,
        raw_vs_tape=_diff(raw, tape),
        smoothed_vs_tape=_diff(smoothed, tape),
        smoothed_vs_raw=_diff(smoothed, raw),
        smoothed_corner_errors_m=smoothed_errors,
        raw_corner_errors_m=raw_errors,
        tape_rms_residual_m=fit.rms_residual_m,
        warnings=warnings,
    )


# ---------------------------------------------------------------------------------------------- resumen


def bootstrap_mean_ci(
    values: Sequence[float],
    *,
    seed: int = DEFAULT_SEED,
    resamples: int = BOOTSTRAP_RESAMPLES,
    level: float = 0.95,
) -> tuple[float, float]:
    """IC de la media por bootstrap percentil; con la misma semilla da siempre el mismo resultado."""
    data = list(values)
    if not data:
        raise ValueError("Sin datos para el intervalo de confianza")
    if len(data) == 1:
        return data[0], data[0]
    rng = random.Random(seed)
    n = len(data)
    means = sorted(sum(rng.choice(data) for _ in range(n)) / n for _ in range(resamples))
    alpha = (1 - level) / 2
    low = means[math.floor(alpha * (resamples - 1))]
    high = means[math.ceil((1 - alpha) * (resamples - 1))]
    return low, high


def summarize(values: Sequence[float], *, seed: int = DEFAULT_SEED) -> Summary:
    """Métricas de error de varias corridas (mismo signo: valor − referencia)."""
    data = list(values)
    if not data:
        raise ValueError("Sin datos para resumir")
    low, high = bootstrap_mean_ci(data, seed=seed)
    return Summary(
        n=len(data),
        mean=statistics.fmean(data),
        sd=statistics.stdev(data) if len(data) > 1 else 0.0,
        mae=statistics.fmean(abs(v) for v in data),
        rmse=math.sqrt(statistics.fmean(v * v for v in data)),
        max_abs=max(abs(v) for v in data),
        ci95_low=low,
        ci95_high=high,
    )

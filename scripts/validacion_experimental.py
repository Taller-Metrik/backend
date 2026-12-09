"""Validación experimental de MetriK (OE3): app SIN suavizar vs app suavizada vs wincha.

Uso (desde backend/):
    python scripts/validacion_experimental.py --casos ../validacion/casos --salida ../validacion/resultados/2026-12-10
    python scripts/validacion_experimental.py --plantilla ../validacion/casos/C01_ejemplo

Cada caso es una carpeta con:
- caso.json: {"nombre", "tipo" (interior|exterior), "forma", "esquinas": ["A", "B", ...] (en orden, por el
  borde), "corridas": ["corrida1.dxf", ...], opcional "croquis": [[x, y], ...] y opcional "cad":
  {"corrida1.dxf": {"crudo": {"area_m2", "perimetro_m"}, "suavizado": {...}}} con lo medido en AutoCAD/LibreCAD}.
- wincha.csv: desde;hasta;lectura_1;lectura_2;lectura_3 (los lados y al menos n − 3 diagonales). Acepta ; o ,
  como separador y coma decimal (formato de Excel en español).
- Un DXF por corrida, exportado desde la app con «DXF comparar» (capas MUROS = suavizado, CRUDO = sin suavizar).

Escribe en --salida: corridas.csv, esquinas.csv, resumen.csv, resumen.md y entorno.txt. Con la misma semilla y los
mismos datos, los cuatro primeros salen idénticos byte a byte (resultados deterministas y repetibles).
"""

import argparse
import csv
import io
import json
import platform
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import ezdxf

from app.services.experimental_validation import (
    DEFAULT_SEED,
    RunResult,
    TapeReading,
    evaluate_run,
    read_comparison_dxf,
    summarize,
)

CORRIDAS_COLUMNS = [
    "caso", "nombre", "tipo", "forma", "corrida", "esquinas",
    "wincha_area_m2", "wincha_perimetro_m", "wincha_residuo_rms_m",
    "crudo_area_m2", "crudo_perimetro_m", "suavizado_area_m2", "suavizado_perimetro_m",
    "crudo_vs_wincha_area_m2", "crudo_vs_wincha_area_pct", "crudo_vs_wincha_perimetro_m", "crudo_vs_wincha_perimetro_pct",
    "suavizado_vs_wincha_area_m2", "suavizado_vs_wincha_area_pct",
    "suavizado_vs_wincha_perimetro_m", "suavizado_vs_wincha_perimetro_pct",
    "suavizado_vs_crudo_area_m2", "suavizado_vs_crudo_area_pct",
    "suavizado_vs_crudo_perimetro_m", "suavizado_vs_crudo_perimetro_pct",
    "efecto_suavizado_area_pp", "efecto_suavizado_perimetro_pp",
    "esquina_crudo_media_m", "esquina_suavizado_media_m",
    "cad_crudo_dif_area_m2", "cad_crudo_dif_perimetro_m", "cad_suavizado_dif_area_m2", "cad_suavizado_dif_perimetro_m",
    "avisos",
]  # fmt: skip

ESQUINAS_COLUMNS = ["caso", "tipo", "corrida", "esquina", "error_crudo_m", "error_suavizado_m"]
RESUMEN_COLUMNS = ["grupo", "metrica", "n", "media", "de", "mae", "rmse", "max_abs", "ic95_inf", "ic95_sup"]

# (título, columna de corridas.csv o de esquinas.csv)
METRICAS = [
    ("Crudo vs wincha — área (%)", "crudo_vs_wincha_area_pct"),
    ("Crudo vs wincha — perímetro (%)", "crudo_vs_wincha_perimetro_pct"),
    ("Suavizado vs wincha — área (%)", "suavizado_vs_wincha_area_pct"),
    ("Suavizado vs wincha — perímetro (%)", "suavizado_vs_wincha_perimetro_pct"),
    ("Suavizado vs crudo — área (%)", "suavizado_vs_crudo_area_pct"),
    ("Suavizado vs crudo — perímetro (%)", "suavizado_vs_crudo_perimetro_pct"),
    ("Efecto del suavizado — área (p.p.; < 0 mejora)", "efecto_suavizado_area_pp"),
    ("Efecto del suavizado — perímetro (p.p.; < 0 mejora)", "efecto_suavizado_perimetro_pp"),
    ("Error por esquina — crudo (m)", "error_crudo_m"),
    ("Error por esquina — suavizado (m)", "error_suavizado_m"),
]


def _num(value: float | None) -> str:
    return "" if value is None else f"{value:.6f}"


def _mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def _es(value: float, decimals: int = 3) -> str:
    """Número con coma decimal, como en el informe."""
    return f"{value:.{decimals}f}".replace(".", ",")


def read_tape_csv(path: Path) -> list[TapeReading]:
    """Planilla de wincha: desde;hasta;lectura_1;lectura_2;lectura_3 (también con comas)."""
    text = path.read_text(encoding="utf-8-sig")
    header = text.splitlines()[0] if text else ""
    delimiter = ";" if ";" in header else ","
    readings: list[TapeReading] = []
    for raw_row in csv.DictReader(io.StringIO(text), delimiter=delimiter):
        row = {k.strip().lower(): (v or "").strip() for k, v in raw_row.items() if k}
        values = tuple(
            float(v.replace(",", ".")) for k, v in sorted(row.items()) if k.startswith("lectura") and v
        )
        if not row.get("desde") or not values:
            continue
        readings.append(TapeReading(row["desde"].upper(), row["hasta"].upper(), values))
    if not readings:
        raise ValueError(f"{path}: la planilla de wincha está vacía")
    return readings


def _row(case_id: str, case: dict, result: RunResult) -> dict[str, str]:
    cad = case.get("cad", {}).get(result.run, {})

    def cad_diff(stage: str, field: str, value: float) -> str:
        measured = cad.get(stage, {}).get(field)
        return "" if measured is None else _num(float(measured) - value)

    diffs = {
        f"{prefix}_{field}": _num(getattr(diff, attr))
        for prefix, diff in (
            ("crudo_vs_wincha", result.raw_vs_tape),
            ("suavizado_vs_wincha", result.smoothed_vs_tape),
            ("suavizado_vs_crudo", result.smoothed_vs_raw),
        )
        for field, attr in (
            ("area_m2", "area_m2"),
            ("area_pct", "area_pct"),
            ("perimetro_m", "perimeter_m"),
            ("perimetro_pct", "perimeter_pct"),
        )
    }
    return {
        "caso": case_id,
        "nombre": case.get("nombre", case_id),
        "tipo": case.get("tipo", ""),
        "forma": case.get("forma", ""),
        "corrida": result.run,
        "esquinas": str(len(case["esquinas"])),
        "wincha_area_m2": _num(result.tape.area_m2),
        "wincha_perimetro_m": _num(result.tape.perimeter_m),
        "wincha_residuo_rms_m": _num(result.tape_rms_residual_m),
        "crudo_area_m2": _num(result.raw.area_m2),
        "crudo_perimetro_m": _num(result.raw.perimeter_m),
        "suavizado_area_m2": _num(result.smoothed.area_m2),
        "suavizado_perimetro_m": _num(result.smoothed.perimeter_m),
        **diffs,
        "efecto_suavizado_area_pp": _num(
            abs(result.smoothed_vs_tape.area_pct) - abs(result.raw_vs_tape.area_pct)
        ),
        "efecto_suavizado_perimetro_pp": _num(
            abs(result.smoothed_vs_tape.perimeter_pct) - abs(result.raw_vs_tape.perimeter_pct)
        ),
        "esquina_crudo_media_m": _num(_mean(result.raw_corner_errors_m)),
        "esquina_suavizado_media_m": _num(_mean(result.smoothed_corner_errors_m)),
        "cad_crudo_dif_area_m2": cad_diff("crudo", "area_m2", result.raw.area_m2),
        "cad_crudo_dif_perimetro_m": cad_diff("crudo", "perimetro_m", result.raw.perimeter_m),
        "cad_suavizado_dif_area_m2": cad_diff("suavizado", "area_m2", result.smoothed.area_m2),
        "cad_suavizado_dif_perimetro_m": cad_diff("suavizado", "perimetro_m", result.smoothed.perimeter_m),
        "avisos": " | ".join(result.warnings),
    }


def _write_csv(path: Path, columns: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _summaries(
    run_rows: list[dict[str, str]], corner_rows: list[dict[str, str]], seed: int
) -> tuple[list[dict[str, str]], list[str]]:
    groups = ["todos", *sorted({r["tipo"] for r in run_rows if r["tipo"]})]
    rows: list[dict[str, str]] = []
    md: list[str] = []
    for group in groups:
        md += [
            "",
            f"## {group.capitalize()}",
            "",
            "| Métrica | n | Media | DE | MAE | RMSE | Máx. abs. | IC 95 % |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
        for title, column in METRICAS:
            source = corner_rows if column.startswith("error_") else run_rows
            values = [float(r[column]) for r in source if r[column] and group in ("todos", r["tipo"])]
            if not values:
                continue
            s = summarize(values, seed=seed)
            rows.append(
                {
                    "grupo": group,
                    "metrica": title,
                    "n": str(s.n),
                    "media": _num(s.mean),
                    "de": _num(s.sd),
                    "mae": _num(s.mae),
                    "rmse": _num(s.rmse),
                    "max_abs": _num(s.max_abs),
                    "ic95_inf": _num(s.ci95_low),
                    "ic95_sup": _num(s.ci95_high),
                }
            )
            md.append(
                f"| {title} | {s.n} | {_es(s.mean)} | {_es(s.sd)} | {_es(s.mae)} | {_es(s.rmse)} | "
                f"{_es(s.max_abs)} | [{_es(s.ci95_low)}; {_es(s.ci95_high)}] |"
            )
    return rows, md


def _commit() -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=False, timeout=10
        )
        return out.stdout.strip() or "desconocido"
    except (OSError, subprocess.SubprocessError):
        return "desconocido"


def run(casos: Path, salida: Path, *, seed: int = DEFAULT_SEED) -> dict[str, int]:
    """Evalúa todos los casos de `casos` y escribe las tablas en `salida`."""
    case_dirs = sorted(p for p in casos.iterdir() if (p / "caso.json").is_file())
    if not case_dirs:
        raise ValueError(f"No hay casos (carpetas con caso.json) en {casos}")
    salida.mkdir(parents=True, exist_ok=True)

    run_rows: list[dict[str, str]] = []
    corner_rows: list[dict[str, str]] = []
    for case_dir in case_dirs:
        case = json.loads((case_dir / "caso.json").read_text(encoding="utf-8-sig"))
        labels = [str(label).upper() for label in case["esquinas"]]
        readings = read_tape_csv(case_dir / "wincha.csv")
        sketch = [tuple(p) for p in case["croquis"]] if case.get("croquis") else None
        for archivo in case["corridas"]:
            try:
                dxf = read_comparison_dxf((case_dir / archivo).read_bytes())
                result = evaluate_run(archivo, dxf, labels, readings, sketch=sketch)
            except (OSError, ValueError) as exc:
                raise ValueError(f"{case_dir.name}/{archivo}: {exc}") from exc
            run_rows.append(_row(case_dir.name, case, result))
            smoothed = result.smoothed_corner_errors_m
            for i, label in enumerate(labels):
                corner_rows.append(
                    {
                        "caso": case_dir.name,
                        "tipo": case.get("tipo", ""),
                        "corrida": archivo,
                        "esquina": label,
                        "error_crudo_m": _num(result.raw_corner_errors_m[i]),
                        "error_suavizado_m": _num(smoothed[i]) if smoothed else "",
                    }
                )

    summary_rows, summary_md = _summaries(run_rows, corner_rows, seed)
    _write_csv(salida / "corridas.csv", CORRIDAS_COLUMNS, run_rows)
    _write_csv(salida / "esquinas.csv", ESQUINAS_COLUMNS, corner_rows)
    _write_csv(salida / "resumen.csv", RESUMEN_COLUMNS, summary_rows)
    header = [
        "# Validación experimental de MetriK: app sin suavizar vs suavizada vs wincha",
        "",
        (
            f"Casos: {len(case_dirs)} · corridas: {len(run_rows)} · semilla del bootstrap: {seed}. "
            "Error = valor − referencia. IC 95 % de la media por bootstrap percentil (10 000 remuestreos)."
        ),
    ]
    (salida / "resumen.md").write_text("\n".join(header + summary_md) + "\n", encoding="utf-8")
    (salida / "entorno.txt").write_text(
        f"fecha: {datetime.now().isoformat(timespec='seconds')}\n"
        f"commit: {_commit()}\n"
        f"python: {platform.python_version()} ({platform.system()})\n"
        f"ezdxf: {ezdxf.__version__}\n"
        f"semilla: {seed}\n"
        f"casos: {', '.join(p.name for p in case_dirs)}\n",
        encoding="utf-8",
    )
    return {"casos": len(case_dirs), "corridas": len(run_rows), "esquinas": len(corner_rows)}


def write_template(folder: Path) -> None:
    """Carpeta de ejemplo de un caso para llenar en el campo."""
    folder.mkdir(parents=True, exist_ok=False)
    caso = {
        "nombre": "Sala del 2.º piso",
        "tipo": "interior",
        "forma": "rectángulo",
        "esquinas": ["A", "B", "C", "D"],
        "corridas": ["corrida1.dxf", "corrida2.dxf", "corrida3.dxf"],
        "cad": {
            "corrida1.dxf": {
                "crudo": {"area_m2": None, "perimetro_m": None},
                "suavizado": {"area_m2": None, "perimetro_m": None},
            }
        },
    }
    (folder / "caso.json").write_text(json.dumps(caso, ensure_ascii=False, indent=2), encoding="utf-8")
    (folder / "wincha.csv").write_text(
        "desde;hasta;lectura_1;lectura_2;lectura_3\nA;B;;;\nB;C;;;\nC;D;;;\nD;A;;;\nA;C;;;\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--casos", type=Path, help="Carpeta con una subcarpeta por caso")
    p.add_argument("--salida", type=Path, help="Carpeta donde se escriben las tablas")
    p.add_argument(
        "--semilla", type=int, default=DEFAULT_SEED, help=f"Semilla del bootstrap ({DEFAULT_SEED})"
    )
    p.add_argument("--plantilla", type=Path, help="Crea una carpeta de caso de ejemplo y termina")
    args = p.parse_args()
    if args.plantilla:
        write_template(args.plantilla)
        print(f"Plantilla creada en {args.plantilla}")
        sys.exit(0)
    if not args.casos or not args.salida:
        p.error("indica --casos y --salida (o --plantilla)")
    totals = run(args.casos, args.salida, seed=args.semilla)
    print(
        f"{totals['casos']} casos, {totals['corridas']} corridas, {totals['esquinas']} esquinas → {args.salida}"
    )

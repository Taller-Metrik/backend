"""Resume N corridas de pruebas a partir de los reportes ORIGINALES de la herramienta (JUnit XML).

Uso (lo llama scripts/correr_pruebas.sh al terminar):
    python scripts/resumir_corridas.py ../evidencias/corridas/2026-12-08_1530_a1b2c3d_sqlite

Lee cada `run-*/junit.xml` (pytest --junitxml) o `run-*/**/TEST-*.xml` (Gradle) y, si existe,
`run-*/coverage.xml` (Cobertura de pytest-cov). Escribe `resumen.md` y `resumen.csv` en la misma carpeta:
totales por corrida, tiempo medio ± DE, cobertura y las pruebas **inestables** (las que no dieron el mismo
resultado en todas las corridas). No se copia ningún número a mano: todo sale de los XML de la herramienta.
"""

import csv
import re
import statistics
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

OUTCOMES = ("aprobada", "fallida", "error", "omitida")


@dataclass(frozen=True)
class Run:
    name: str
    total: int
    passed: int
    failed: int
    errors: int
    skipped: int
    time_s: float
    coverage_pct: float | None
    outcomes: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class RunsSummary:
    runs: list[Run]
    time_mean_s: float
    time_sd_s: float
    flaky: list[str]


def _outcome(case: ET.Element) -> str:
    if case.find("failure") is not None:
        return "fallida"
    if case.find("error") is not None:
        return "error"
    if case.find("skipped") is not None:
        return "omitida"
    return "aprobada"


def read_run(folder: Path) -> Run:
    """Una corrida: todos los junit*.xml / TEST-*.xml de la carpeta (Gradle deja uno por clase)."""
    files = sorted(folder.glob("junit*.xml")) + sorted(folder.glob("**/TEST-*.xml"))
    if not files:
        raise ValueError(f"{folder}: no hay reportes JUnit (junit.xml o TEST-*.xml)")
    outcomes: dict[str, str] = {}
    time_s = 0.0
    for path in files:
        root = ET.parse(path).getroot()
        suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
        for suite in suites:
            time_s += float(suite.get("time", 0) or 0)
            for case in suite.iter("testcase"):
                outcomes[f"{case.get('classname', '')}::{case.get('name', '')}"] = _outcome(case)
    counts = {o: sum(1 for v in outcomes.values() if v == o) for o in OUTCOMES}
    coverage: float | None = None
    cov_file = folder / "coverage.xml"
    if cov_file.exists():
        coverage = 100 * float(ET.parse(cov_file).getroot().get("line-rate", 0) or 0)
    return Run(
        name=folder.name,
        total=len(outcomes),
        passed=counts["aprobada"],
        failed=counts["fallida"],
        errors=counts["error"],
        skipped=counts["omitida"],
        time_s=time_s,
        coverage_pct=coverage,
        outcomes=outcomes,
    )


def _run_number(path: Path) -> int:
    match = re.search(r"(\d+)$", path.name)
    return int(match.group(1)) if match else 0


def summarize_runs(folder: Path) -> RunsSummary:
    run_dirs = sorted((p for p in folder.glob("run-*") if p.is_dir()), key=_run_number)
    if not run_dirs:
        raise ValueError(f"{folder}: no hay carpetas run-*")
    runs = [read_run(p) for p in run_dirs]
    times = [r.time_s for r in runs]
    names = sorted({name for r in runs for name in r.outcomes})
    flaky = [name for name in names if len({r.outcomes.get(name, "ausente") for r in runs}) > 1]
    return RunsSummary(
        runs=runs,
        time_mean_s=statistics.fmean(times),
        time_sd_s=statistics.stdev(times) if len(times) > 1 else 0.0,
        flaky=flaky,
    )


def _es(value: float, decimals: int = 2) -> str:
    return f"{value:.{decimals}f}".replace(".", ",")


def write_summary(folder: Path, summary: RunsSummary) -> None:
    with (folder / "resumen.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            ["corrida", "total", "aprobadas", "fallidas", "errores", "omitidas", "tiempo_s", "cobertura_pct"]
        )
        for r in summary.runs:
            cov = "" if r.coverage_pct is None else f"{r.coverage_pct:.2f}"
            writer.writerow(
                [r.name, r.total, r.passed, r.failed, r.errors, r.skipped, f"{r.time_s:.3f}", cov]
            )

    lines = [
        f"# Resumen de {len(summary.runs)} corridas",
        "",
        "Generado desde los reportes JUnit XML originales de cada corrida (carpetas `run-*`).",
        "",
        "| Corrida | Total | Aprobadas | Fallidas | Errores | Omitidas | Tiempo (s) | Cobertura (%) |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in summary.runs:
        cov = "—" if r.coverage_pct is None else _es(r.coverage_pct)
        lines.append(
            f"| {r.name} | {r.total} | {r.passed} | {r.failed} | {r.errors} | {r.skipped} | {_es(r.time_s)} | {cov} |"
        )
    lines += [
        "",
        f"**Tiempo por corrida:** {_es(summary.time_mean_s)} ± {_es(summary.time_sd_s)} s (media ± DE).",
        "",
        f"**Inestables** (resultado distinto entre corridas): {len(summary.flaky)}.",
    ]
    for name in summary.flaky:
        results = ", ".join(f"{r.name}={r.outcomes.get(name, 'ausente')}" for r in summary.runs)
        lines.append(f"- `{name}`: {results}")
    (folder / "resumen.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    target = Path(sys.argv[1])
    result = summarize_runs(target)
    write_summary(target, result)
    print((target / "resumen.md").read_text(encoding="utf-8"))
    sys.exit(1 if result.flaky or any(r.failed or r.errors for r in result.runs) else 0)

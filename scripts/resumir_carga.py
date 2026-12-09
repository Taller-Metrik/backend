"""Resume una prueba de carga de Locust desde sus CSV originales (scripts/correr_carga.sh).

Uso:
    python scripts/resumir_carga.py <carpeta>     # la carpeta tiene u<usuarios>/run-<k>/locust_stats.csv

Lee la fila «Aggregated» de cada locust_stats.csv (lo que escribe Locust, sin copiar a mano) y escribe en <carpeta>:
- resumen.csv (separador «;», punto decimal) y resumen.md (coma decimal, para el informe), con una fila por nivel
  de usuarios simultáneos: corridas, pedidos y fallas totales, % de error y media ± DE de pedidos/s, mediana y p95.
"""

import csv
import re
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class LoadRun:
    users: int
    name: str
    requests: int
    failures: int
    rps: float
    median_ms: float
    p95_ms: float
    p99_ms: float
    max_ms: float

    @property
    def error_pct(self) -> float:
        return 100.0 * self.failures / self.requests if self.requests else 0.0


@dataclass(frozen=True)
class LoadLevel:
    users: int
    runs: list[LoadRun]
    requests: int
    failures: int
    rps_mean: float
    rps_sd: float
    median_mean_ms: float
    p95_mean_ms: float
    p95_sd_ms: float
    max_ms: float

    @property
    def error_pct(self) -> float:
        return 100.0 * self.failures / self.requests if self.requests else 0.0


def _users(folder: Path) -> int:
    m = re.fullmatch(r"u(\d+)", folder.name)
    if not m:
        raise ValueError(f"carpeta de nivel inesperada: {folder}")
    return int(m.group(1))


def read_load_run(folder: Path) -> LoadRun:
    """Lee la fila «Aggregated» de <folder>/locust_stats.csv; el nivel sale del nombre de la carpeta padre (u<usuarios>)."""
    with (folder / "locust_stats.csv").open(encoding="utf-8", newline="") as f:
        fila = next((r for r in csv.DictReader(f) if r["Name"] == "Aggregated"), None)
    if fila is None:
        raise ValueError(f"{folder / 'locust_stats.csv'} no tiene la fila Aggregated")
    return LoadRun(
        users=_users(folder.parent),
        name=folder.name,
        requests=int(fila["Request Count"]),
        failures=int(fila["Failure Count"]),
        rps=float(fila["Requests/s"]),
        median_ms=float(fila["Median Response Time"]),
        p95_ms=float(fila["95%"]),
        p99_ms=float(fila["99%"]),
        max_ms=float(fila["Max Response Time"]),
    )


def _sd(values: list[float]) -> float:
    return statistics.stdev(values) if len(values) > 1 else 0.0


def summarize_load(folder: Path) -> list[LoadLevel]:
    levels = []
    for level_dir in sorted((p for p in folder.glob("u*") if p.is_dir()), key=_users):
        runs = [
            read_load_run(r) for r in sorted(level_dir.glob("run-*")) if (r / "locust_stats.csv").exists()
        ]
        if not runs:
            continue
        rps = [r.rps for r in runs]
        p95 = [r.p95_ms for r in runs]
        levels.append(
            LoadLevel(
                users=_users(level_dir),
                runs=runs,
                requests=sum(r.requests for r in runs),
                failures=sum(r.failures for r in runs),
                rps_mean=statistics.fmean(rps),
                rps_sd=_sd(rps),
                median_mean_ms=statistics.fmean(r.median_ms for r in runs),
                p95_mean_ms=statistics.fmean(p95),
                p95_sd_ms=_sd(p95),
                max_ms=max(r.max_ms for r in runs),
            )
        )
    if not levels:
        raise ValueError(f"no hay corridas de carga (u*/run-*/locust_stats.csv) en {folder}")
    return levels


def _es(x: float, d: int = 2) -> str:
    return f"{x:.{d}f}".replace(".", ",")


def write_load_summary(folder: Path, levels: list[LoadLevel]) -> None:
    with (folder / "resumen.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["usuarios", "corridas", "pedidos", "fallas", "error_pct", "rps_media", "rps_de",
                    "mediana_ms", "p95_media_ms", "p95_de_ms", "max_ms"])  # fmt: skip
        for lv in levels:
            w.writerow([lv.users, len(lv.runs), lv.requests, lv.failures, f"{lv.error_pct:.3f}", f"{lv.rps_mean:.3f}",
                        f"{lv.rps_sd:.3f}", f"{lv.median_mean_ms:.1f}", f"{lv.p95_mean_ms:.1f}", f"{lv.p95_sd_ms:.1f}",
                        f"{lv.max_ms:.1f}"])  # fmt: skip
    lineas = [
        f"# Prueba de carga: {len(levels)} niveles de usuarios simultáneos",
        "",
        "Generado desde los `locust_stats.csv` originales de Locust (fila «Aggregated» de cada corrida `u*/run-*`).",
        "",
        (
            "| Usuarios simultáneos | Corridas | Pedidos | Fallas | Error (%) | Pedidos/s (media ± DE) "
            "| Mediana (ms) | p95 (ms, media ± DE) | Máx. (ms) |"
        ),
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for lv in levels:
        lineas.append(
            f"| {lv.users} | {len(lv.runs)} | {lv.requests} | {lv.failures} | {_es(lv.error_pct)} "
            f"| {_es(lv.rps_mean)} ± {_es(lv.rps_sd)} | {_es(lv.median_mean_ms, 0)} "
            f"| {_es(lv.p95_mean_ms, 0)} ± {_es(lv.p95_sd_ms, 0)} | {_es(lv.max_ms, 0)} |"
        )
    lineas += ["", "## Detalle por corrida", "", "| Usuarios | Corrida | Pedidos | Fallas | Pedidos/s | p95 (ms) | p99 (ms) |",
               "| --- | --- | --- | --- | --- | --- | --- |"]  # fmt: skip
    for lv in levels:
        for r in lv.runs:
            lineas.append(f"| {r.users} | {r.name} | {r.requests} | {r.failures} | {_es(r.rps)} "
                          f"| {_es(r.p95_ms, 0)} | {_es(r.p99_ms, 0)} |")  # fmt: skip
    (folder / "resumen.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main() -> None:
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    target = Path(sys.argv[1])
    levels = summarize_load(target)
    write_load_summary(target, levels)
    print((target / "resumen.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()

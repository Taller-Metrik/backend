"""Pruebas unitarias del resumen de varias corridas de pruebas (reportes JUnit originales de pytest)."""

import pytest

from scripts.resumir_corridas import read_run, summarize_runs, write_summary

JUNIT = """<?xml version="1.0" encoding="utf-8"?>
<testsuites name="pytest tests"><testsuite name="pytest" errors="0" failures="{fallas}" skipped="0" tests="3"
 time="{tiempo}" timestamp="2026-12-08T20:00:00" hostname="x">
<testcase classname="tests.unit.test_a" name="test_uno" time="0.010" />
<testcase classname="tests.unit.test_a" name="test_dos" time="0.020" />
<testcase classname="tests.integration.test_b" name="test_tres" time="0.300">{falla}</testcase>
</testsuite></testsuites>
"""
COBERTURA = '<?xml version="1.0" ?><coverage line-rate="{tasa}" branch-rate="0" version="7"></coverage>'


def _corrida(carpeta, k, *, falla=False, tiempo=1.5, tasa=0.91):
    run = carpeta / f"run-{k}"
    run.mkdir(parents=True)
    texto_falla = '<failure message="assert 1 == 2">AssertionError</failure>' if falla else ""
    (run / "junit.xml").write_text(
        JUNIT.format(fallas=int(falla), tiempo=tiempo, falla=texto_falla), encoding="utf-8"
    )
    (run / "coverage.xml").write_text(COBERTURA.format(tasa=tasa), encoding="utf-8")
    return run


@pytest.mark.evidencia(
    id="BU-132",
    nombre="Leer el reporte JUnit original de una corrida",
    requisito="RNF determinismo (evidencias reales)",
    objetivo="Verificar que el resumen se arma desde el XML que genera pytest (no se copia a mano) e incluye la cobertura.",
    entrada="junit.xml con 3 pruebas (1 fallida) y coverage.xml con line-rate 0,91",
    esperado="3 pruebas, 2 aprobadas, 1 fallida, cobertura 91 %, resultado por prueba",
)
def test_leer_corrida(tmp_path, evidencia):
    corrida = read_run(_corrida(tmp_path, 1, falla=True))
    evidencia["obtenido"] = (
        f"total={corrida.total}, aprobadas={corrida.passed}, fallidas={corrida.failed}, "
        f"cobertura={corrida.coverage_pct}, tiempo={corrida.time_s}"
    )
    assert (corrida.total, corrida.passed, corrida.failed, corrida.errors, corrida.skipped) == (3, 2, 1, 0, 0)
    assert corrida.coverage_pct == pytest.approx(91.0)
    assert corrida.outcomes["tests.integration.test_b::test_tres"] == "fallida"
    assert corrida.outcomes["tests.unit.test_a::test_uno"] == "aprobada"


@pytest.mark.evidencia(
    id="BU-133",
    nombre="Resumen de N corridas y detección de pruebas inestables",
    requisito="RNF determinismo (varias corridas)",
    objetivo="Verificar que con varias corridas se resumen tiempos y resultados y se marcan las pruebas que no dan "
    "siempre el mismo resultado.",
    entrada="3 corridas: la 2.ª con test_tres fallida; tiempos 1,0 · 2,0 · 3,0 s",
    esperado="3 corridas, tiempo medio 2,0 ± 1,0 s, 1 prueba inestable (test_tres), resumen.md y resumen.csv escritos",
)
def test_resumen_corridas(tmp_path, evidencia):
    for k, (falla, tiempo) in enumerate([(False, 1.0), (True, 2.0), (False, 3.0)], start=1):
        _corrida(tmp_path, k, falla=falla, tiempo=tiempo)
    resumen = summarize_runs(tmp_path)
    write_summary(tmp_path, resumen)
    md = (tmp_path / "resumen.md").read_text(encoding="utf-8")
    evidencia["obtenido"] = (
        f"corridas={len(resumen.runs)}, tiempo={resumen.time_mean_s:.2f} ± {resumen.time_sd_s:.2f} s, "
        f"inestables={resumen.flaky}"
    )
    assert len(resumen.runs) == 3
    assert resumen.time_mean_s == pytest.approx(2.0)
    assert resumen.time_sd_s == pytest.approx(1.0)
    assert resumen.flaky == ["tests.integration.test_b::test_tres"]
    assert "test_tres" in md and "Inestables" in md
    assert (tmp_path / "resumen.csv").exists()


@pytest.mark.evidencia(
    id="BU-134",
    nombre="Corridas estables: todas con el mismo resultado",
    requisito="RNF determinismo",
    objetivo="Verificar que si todas las corridas dan lo mismo no se marca ninguna prueba inestable.",
    entrada="5 corridas idénticas sin fallas",
    esperado="0 inestables, 100 % aprobadas en cada corrida",
)
def test_corridas_estables(tmp_path, evidencia):
    for k in range(1, 6):
        _corrida(tmp_path, k)
    resumen = summarize_runs(tmp_path)
    evidencia["obtenido"] = f"inestables={resumen.flaky}, aprobadas={[r.passed for r in resumen.runs]}"
    assert resumen.flaky == []
    assert all(r.passed == r.total == 3 for r in resumen.runs)

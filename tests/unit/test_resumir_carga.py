"""Pruebas unitarias del resumen de la prueba de carga (reportes CSV originales de Locust)."""

import pytest

from scripts.resumir_carga import read_load_run, summarize_load, write_load_summary

CABECERA = (
    '"Type","Name","Request Count","Failure Count","Median Response Time","Average Response Time",'
    '"Min Response Time","Max Response Time","Average Content Size","Requests/s","Failures/s",'
    '"50%","66%","75%","80%","90%","95%","98%","99%","99.9%","99.99%","100%"'
)


def _stats(carpeta, usuarios, k, *, pedidos, fallas, rps, p95, mediana=40, maximo=900):
    run = carpeta / f"u{usuarios}" / f"run-{k}"
    run.mkdir(parents=True)
    filas = [
        CABECERA,
        (
            f'"GET","projects [GET]",{pedidos - 10},{fallas},{mediana},50,5,{maximo},120,{rps - 1},0,'
            f"{mediana},50,60,70,90,{p95},150,200,300,400,{maximo}"
        ),
        '"POST","auth/register",10,0,300,310,250,400,150,1,0,300,310,320,330,350,380,390,400,400,400,400',
        (
            f'"","Aggregated",{pedidos},{fallas},{mediana},55,5,{maximo},121,{rps},{fallas / 180:.4f},'
            f"{mediana},50,60,70,90,{p95},150,200,300,400,{maximo}"
        ),
    ]
    (run / "locust_stats.csv").write_text("\n".join(filas) + "\n", encoding="utf-8")
    return run


@pytest.mark.evidencia(
    id="BU-135",
    nombre="Leer el CSV original de Locust de una corrida de carga",
    requisito="RNF rendimiento (evidencias reales de carga)",
    objetivo="Verificar que el resumen de carga sale de la fila «Aggregated» del locust_stats.csv que escribe Locust.",
    entrada="u50/run-1/locust_stats.csv con 1000 pedidos, 20 fallas, 16,5 pedidos/s y p95 de 120 ms",
    esperado="50 usuarios, 1000 pedidos, 20 fallas (2 %), 16,5 pedidos/s, p95 120 ms",
)
def test_leer_corrida_de_carga(tmp_path, evidencia):
    run = read_load_run(_stats(tmp_path, 50, 1, pedidos=1000, fallas=20, rps=16.5, p95=120))
    evidencia["obtenido"] = (
        f"usuarios={run.users}, pedidos={run.requests}, fallas={run.failures}, error={run.error_pct}, "
        f"rps={run.rps}, p95={run.p95_ms}"
    )
    assert (run.users, run.requests, run.failures) == (50, 1000, 20)
    assert run.error_pct == pytest.approx(2.0)
    assert run.rps == pytest.approx(16.5)
    assert (run.median_ms, run.p95_ms, run.max_ms) == (40, 120, 900)


@pytest.mark.evidencia(
    id="BU-136",
    nombre="Resumen por nivel de concurrencia con media y desviación entre repeticiones",
    requisito="RNF rendimiento (varias corridas por nivel)",
    objetivo="Verificar que cada nivel de usuarios simultáneos se resume con media ± DE de sus repeticiones "
    "y que las fallas se suman, no se esconden.",
    entrada="10 usuarios: 2 corridas sin fallas; 200 usuarios: 2 corridas con 0 y 30 fallas",
    esperado="niveles ordenados 10, 200; p95 medio de 200 = 900 ms ± 141,4; 30 fallas en total",
)
def test_resumen_por_nivel(tmp_path, evidencia):
    _stats(tmp_path, 10, 1, pedidos=500, fallas=0, rps=5.0, p95=60)
    _stats(tmp_path, 10, 2, pedidos=520, fallas=0, rps=5.2, p95=80)
    _stats(tmp_path, 200, 1, pedidos=3000, fallas=0, rps=40.0, p95=800)
    _stats(tmp_path, 200, 2, pedidos=3000, fallas=30, rps=38.0, p95=1000)
    niveles = summarize_load(tmp_path)
    alto = niveles[-1]
    evidencia["obtenido"] = (
        f"niveles={[n.users for n in niveles]}, p95_200={alto.p95_mean_ms:.1f}±{alto.p95_sd_ms:.1f}, "
        f"fallas_200={alto.failures}"
    )
    assert [n.users for n in niveles] == [10, 200]
    assert [len(n.runs) for n in niveles] == [2, 2]
    assert alto.p95_mean_ms == pytest.approx(900.0)
    assert alto.p95_sd_ms == pytest.approx(141.42, abs=0.01)
    assert alto.rps_mean == pytest.approx(39.0)
    assert (alto.requests, alto.failures) == (6000, 30)
    assert alto.error_pct == pytest.approx(0.5)


@pytest.mark.evidencia(
    id="BU-137",
    nombre="Escribir el resumen de carga en CSV y Markdown",
    requisito="RNF rendimiento (evidencias reales de carga)",
    objetivo="Verificar que el resumen queda en archivos junto a los reportes originales, con las fallas visibles.",
    entrada="1 nivel (100 usuarios) con 1 corrida de 2000 pedidos y 4 fallas",
    esperado="resumen.csv y resumen.md con 100 usuarios, 2000 pedidos y 4 fallas (0,2 %)",
)
def test_escribir_resumen_de_carga(tmp_path, evidencia):
    _stats(tmp_path, 100, 1, pedidos=2000, fallas=4, rps=20.0, p95=300)
    write_load_summary(tmp_path, summarize_load(tmp_path))
    md = (tmp_path / "resumen.md").read_text(encoding="utf-8")
    csv = (tmp_path / "resumen.csv").read_text(encoding="utf-8")
    evidencia["obtenido"] = md.splitlines()[0]
    assert "| 100 | 1 | 2000 | 4 | 0,20 |" in md
    assert csv.splitlines()[1].startswith("100;1;2000;4;0.200")

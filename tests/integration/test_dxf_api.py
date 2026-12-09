"""Pruebas de integración: descarga del DXF desde la API."""

import io

import ezdxf
import pytest

from tests.helpers import AMBIENTE_L, RECTANGULO_5x4, simulate_gps_walk, simulate_walk


async def _crear_recorrido(auth_client, project, api) -> dict:
    resp = await auth_client.post(
        f"{api}/projects/{project['id']}/surveys",
        json={"name": "Aula Ñandú 2", "mode": "imported", "corners": AMBIENTE_L, "scale_denominator": 50},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


@pytest.mark.evidencia(
    id="BI-19",
    nombre="GET /surveys/{id}/export/dxf descarga el plano",
    requisito="RF-04, RF-12",
    objetivo="Verificar que la API entrega el DXF del recorrido guardado como archivo adjunto.",
    entrada="Recorrido 'Aula Ñandú 2' (ambiente en L) guardado a escala 1:50",
    esperado="HTTP 200, application/dxf, nombre de archivo seguro y DXF legible con 6 cotas",
)
async def test_descarga_dxf(auth_client, project, api, evidencia):
    survey = await _crear_recorrido(auth_client, project, api)
    resp = await auth_client.get(f"{api}/surveys/{survey['id']}/export/dxf")
    doc = ezdxf.read(io.StringIO(resp.content.decode("utf-8")))
    cotas = len(doc.modelspace().query("DIMENSION"))
    evidencia["obtenido"] = (
        f"HTTP {resp.status_code}, {resp.headers['content-type']}, "
        f"{resp.headers['content-disposition']}, cotas={cotas}"
    )
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/dxf"
    assert 'filename="metrik_aula_nandu_2_1-50.dxf"' in resp.headers["content-disposition"]
    assert cotas == 6


@pytest.mark.evidencia(
    id="BI-20",
    nombre="Exportar DXF con otra escala",
    requisito="RF-10",
    objetivo="Verificar que se puede pedir el DXF en una escala distinta a la guardada.",
    entrada="GET /surveys/{id}/export/dxf?scale=100",
    esperado="HTTP 200, rótulo con 'Escala 1:100' y nombre con 1-100",
)
async def test_dxf_otra_escala(auth_client, project, api, evidencia):
    survey = await _crear_recorrido(auth_client, project, api)
    resp = await auth_client.get(f"{api}/surveys/{survey['id']}/export/dxf", params={"scale": 100})
    textos = [t.dxf.text for t in ezdxf.read(io.StringIO(resp.text)).modelspace().query("TEXT")]
    evidencia["obtenido"] = f"HTTP {resp.status_code}, {resp.headers['content-disposition']}"
    assert resp.status_code == 200
    assert any("Escala 1:100" in t for t in textos)
    assert "1-100.dxf" in resp.headers["content-disposition"]


@pytest.mark.evidencia(
    id="BI-21",
    nombre="DXF de un recorrido ajeno o inexistente",
    requisito="RNF-07",
    objetivo="Verificar que no se puede descargar el plano de otro usuario.",
    entrada="GET /surveys/9999/export/dxf",
    esperado="HTTP 404",
)
async def test_dxf_inexistente(auth_client, api, evidencia):
    resp = await auth_client.get(f"{api}/surveys/9999/export/dxf")
    evidencia["obtenido"] = f"HTTP {resp.status_code}"
    assert resp.status_code == 404


async def _crear_interior_con_trazo(auth_client, project, api) -> dict:
    resp = await auth_client.post(
        f"{api}/projects/{project['id']}/surveys",
        json={"name": "Sala cruda", "mode": "interior", "points": simulate_walk(RECTANGULO_5x4)},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


@pytest.mark.evidencia(
    id="BI-61",
    nombre="Exportar el trazo crudo (sin suavizar) a DXF",
    requisito="RF-12, OE3",
    objetivo="Verificar que se puede descargar el plano tal como lo captó el celular, antes del suavizado, para medirlo en CAD.",
    entrada="Recorrido interior simulado del rectángulo 5×4 m; GET /surveys/{id}/export/dxf?etapa=crudo",
    esperado="HTTP 200, capa CRUDO con el trazo, sin MUROS ni cotas, archivo terminado en _crudo.dxf",
)
async def test_dxf_trazo_crudo(auth_client, project, api, evidencia):
    survey = await _crear_interior_con_trazo(auth_client, project, api)
    resp = await auth_client.get(f"{api}/surveys/{survey['id']}/export/dxf", params={"etapa": "crudo"})
    msp = ezdxf.read(io.StringIO(resp.text)).modelspace()
    crudo = msp.query('LWPOLYLINE[layer=="CRUDO"]')
    evidencia["obtenido"] = (
        f"HTTP {resp.status_code}, {resp.headers.get('content-disposition')}, "
        f"puntos crudos={len(crudo[0]) if crudo else 0}, cotas={len(msp.query('DIMENSION'))}"
    )
    assert resp.status_code == 200
    assert len(crudo) == 1 and len(crudo[0]) > 100
    assert len(msp.query('LWPOLYLINE[layer=="MUROS"]')) == 0
    assert len(msp.query("DIMENSION")) == 0
    assert resp.headers["content-disposition"].endswith('_crudo.dxf"')


@pytest.mark.evidencia(
    id="BI-62",
    nombre="Exportar el DXF comparativo (suavizado + crudo)",
    requisito="RF-12, OE3",
    objetivo="Verificar que el DXF para comparar trae el plano suavizado con cotas y el trazo crudo superpuesto.",
    entrada="GET /surveys/{id}/export/dxf?etapa=comparar",
    esperado="HTTP 200, MUROS con cotas, CRUDO y texto 'Diferencia'; archivo terminado en _comparar.dxf",
)
async def test_dxf_comparar(auth_client, project, api, evidencia):
    survey = await _crear_interior_con_trazo(auth_client, project, api)
    resp = await auth_client.get(f"{api}/surveys/{survey['id']}/export/dxf", params={"etapa": "comparar"})
    msp = ezdxf.read(io.StringIO(resp.text)).modelspace()
    textos = [t.dxf.text for t in msp.query('TEXT[layer=="TEXTO"]')]
    evidencia["obtenido"] = f"HTTP {resp.status_code}, textos={textos}"
    assert resp.status_code == 200
    assert len(msp.query('LWPOLYLINE[layer=="MUROS"]')) == 1
    assert len(msp.query('LWPOLYLINE[layer=="CRUDO"]')) == 1
    assert len(msp.query("DIMENSION")) == len(survey["vertices"])
    assert any(t.startswith("Diferencia") for t in textos)
    assert resp.headers["content-disposition"].endswith('_comparar.dxf"')


@pytest.mark.evidencia(
    id="BI-63",
    nombre="Trazo crudo de un terreno GPS en el marco del plano",
    requisito="RF-08, OE3",
    objetivo="Verificar que las lecturas GPS crudas se dibujan sobre el plano suavizado (mismo origen), no desplazadas.",
    entrada="Recorrido GPS simulado del rectángulo 40×25 m con ruido de 1 m; etapa=comparar",
    esperado="HTTP 200 y el centro del trazo crudo a menos de 3 m del centro del plano suavizado",
)
async def test_dxf_crudo_exterior(auth_client, project, api, evidencia):
    terreno = [(0, 0), (40, 0), (40, 25), (0, 25)]
    resp = await auth_client.post(
        f"{api}/projects/{project['id']}/surveys",
        json={"name": "Lote", "mode": "exterior", "gps_points": simulate_gps_walk(terreno, noise_m=1.0, accuracy_m=3.0)},
    )
    assert resp.status_code == 201, resp.text
    survey = resp.json()
    resp = await auth_client.get(f"{api}/surveys/{survey['id']}/export/dxf", params={"etapa": "comparar"})
    msp = ezdxf.read(io.StringIO(resp.text)).modelspace()

    def centro(entidad):
        pts = list(entidad.get_points("xy"))
        return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)

    (mx, my) = centro(msp.query('LWPOLYLINE[layer=="MUROS"]')[0])
    (cx, cy) = centro(msp.query('LWPOLYLINE[layer=="CRUDO"]')[0])
    distancia = ((mx - cx) ** 2 + (my - cy) ** 2) ** 0.5
    evidencia["obtenido"] = f"HTTP {resp.status_code}, distancia entre centros={distancia:.2f} m"
    assert resp.status_code == 200
    assert distancia < 3.0


@pytest.mark.evidencia(
    id="BI-64",
    nombre="Etapa de exportación inválida",
    requisito="RF-12",
    objetivo="Verificar que una etapa desconocida se rechaza y que sin etapa se exporta el plano suavizado de siempre.",
    entrada="GET /surveys/{id}/export/dxf?etapa=otra y sin etapa",
    esperado="HTTP 422 con etapa=otra; HTTP 200 sin capa CRUDO cuando no se envía",
)
async def test_dxf_etapa_invalida(auth_client, project, api, evidencia):
    survey = await _crear_interior_con_trazo(auth_client, project, api)
    mala = await auth_client.get(f"{api}/surveys/{survey['id']}/export/dxf", params={"etapa": "otra"})
    normal = await auth_client.get(f"{api}/surveys/{survey['id']}/export/dxf")
    capas_crudo = len(ezdxf.read(io.StringIO(normal.text)).modelspace().query('LWPOLYLINE[layer=="CRUDO"]'))
    evidencia["obtenido"] = f"etapa=otra → HTTP {mala.status_code}; sin etapa → HTTP {normal.status_code}, CRUDO={capas_crudo}"
    assert mala.status_code == 422
    assert normal.status_code == 200 and capas_crudo == 0

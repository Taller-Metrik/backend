"""Pruebas de integración: importar un plano DXF de LibreCAD/AutoCAD por la API (RF-11)."""

import io

import ezdxf
import pytest

from tests.helpers import RECTANGULO_5x4


def _dxf_mm() -> bytes:
    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = 4  # LibreCAD: milímetros
    doc.modelspace().add_lwpolyline([(30_000 + x * 1000, 10_000 + y * 1000) for x, y in RECTANGULO_5x4], close=True)
    buf = io.StringIO()
    doc.write(buf)
    return buf.getvalue().encode()


@pytest.mark.evidencia(
    id="BI-59",
    nombre="POST /geometry/import-dxf devuelve el contorno anclado al punto de partida",
    requisito="RF-11",
    objetivo="Verificar que la API recibe el archivo DXF, lo convierte a metros y lo ancla en su primer vértice.",
    entrada="Archivo plano.dxf de LibreCAD en mm (5000×4000) que empieza en (30000, 10000)",
    esperado="HTTP 200, vértices desde (0,0), área 20 m², unidades mm",
)
async def test_importar_dxf(client, api, evidencia):
    resp = await client.post(
        f"{api}/geometry/import-dxf", files={"file": ("plano.dxf", _dxf_mm(), "application/dxf")}
    )
    body = resp.json()
    evidencia["obtenido"] = f"HTTP {resp.status_code}, {body}"
    assert resp.status_code == 200, resp.text
    assert body["vertices"][0] == [0.0, 0.0]
    assert body["vertices"][1] == pytest.approx([5.0, 0.0])
    assert body["area_m2"] == pytest.approx(20.0)
    assert body["perimeter_m"] == pytest.approx(18.0)
    assert body["units"] == "mm"
    assert body["origin"] == pytest.approx([30.0, 10.0])
    assert body["units_assumed"] is False


@pytest.mark.evidencia(
    id="BI-60",
    nombre="POST /geometry/import-dxf rechaza archivos sin contorno o con unidad inválida",
    requisito="EX-05",
    objetivo="Verificar que la API responde 422 con un mensaje claro.",
    entrada="Bytes que no son DXF; unidad 'pulgadas-raras'",
    esperado="HTTP 422 en ambos casos",
)
async def test_importar_dxf_invalido(client, api, evidencia):
    malo = await client.post(f"{api}/geometry/import-dxf", files={"file": ("x.dxf", b"hola", "application/dxf")})
    unidad = await client.post(
        f"{api}/geometry/import-dxf?units=pulgadas-raras", files={"file": ("p.dxf", _dxf_mm(), "application/dxf")}
    )
    evidencia["obtenido"] = f"HTTP {malo.status_code} y {unidad.status_code}"
    assert malo.status_code == 422
    assert unidad.status_code == 422

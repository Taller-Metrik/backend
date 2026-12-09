"""Genera la colección de Postman de MetriK, su entorno local y los casos de caja negra.

Uso (desde backend/pruebas/postman/, solo biblioteca estándar):
    python generar_coleccion.py

Escribe:
- MetriK.postman_collection.json  → importar en Postman (Import → archivo) o correr con Newman.
- local.postman_environment.json  → base_url = http://localhost:8000/api/v1 (docker-compose.pruebas.yml).
- casos_caja_negra.json            → datos de la carpeta «02 Caja negra» (newman -d).

Carpetas de la colección:
- 00 Preparación: usuario nuevo, sesión, proyecto, recorrido interior y exterior (sus ids quedan en variables).
- 01 Integración (PI-xx): cada endpoint con datos válidos y lo que debe responder.
- 02 Caja negra (PC-xx): clases de equivalencia y valores límite tomados de la especificación (esquemas de la API),
  sin mirar el código; un caso por fila de casos_caja_negra.json.
- 03 Extremo a extremo (PE-xx): el flujo completo de un usuario nuevo, de registrarse a borrar su proyecto.

Los recorridos simulados usan semilla fija: la colección generada es siempre la misma.
"""

import json
import math
import random
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ORIGEN = (-8.1300, -79.0400)  # Trujillo
R_TIERRA = 6_371_000.0
LIMITE_MS = 5000

# --------------------------------------------------------------------------------------------- datos


def recorrido_interior(ancho=5.0, largo=4.0, paso=0.05, ruido=0.03, giro=20.0, seed=1):
    """Trazo del odómetro alrededor de un rectángulo, con ruido gaussiano y girado (como el de la app)."""
    rng = random.Random(seed)
    a = math.radians(giro)
    poly = [(0, 0), (ancho, 0), (ancho, largo), (0, largo)]
    pts = []
    for i in range(4):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % 4]
        n = max(1, int(math.hypot(x2 - x1, y2 - y1) / paso))
        for k in range(n):
            t = k / n
            x = x1 + (x2 - x1) * t + rng.gauss(0, ruido)
            y = y1 + (y2 - y1) * t + rng.gauss(0, ruido)
            pts.append(
                [round(x * math.cos(a) - y * math.sin(a), 4), round(x * math.sin(a) + y * math.cos(a), 4)]
            )
    pts.append(pts[0])
    return pts


def recorrido_gps(ancho=40.0, largo=25.0, paso=2.0, ruido=1.0, precision=3.0, seed=2):
    """Lecturas GPS caminando el borde de un terreno de ancho × largo metros."""
    rng = random.Random(seed)
    lat0, lon0 = ORIGEN
    poly = [(0, 0), (ancho, 0), (ancho, largo), (0, largo)]
    lecturas, t = [], 0.0
    for i in range(4):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % 4]
        n = max(1, int(math.hypot(x2 - x1, y2 - y1) / paso))
        for k in range(n):
            f = k / n
            x = x1 + (x2 - x1) * f + rng.gauss(0, ruido)
            y = y1 + (y2 - y1) * f + rng.gauss(0, ruido)
            lecturas.append(
                {
                    "lat": round(lat0 + math.degrees(y / R_TIERRA), 8),
                    "lon": round(lon0 + math.degrees(x / (R_TIERRA * math.cos(math.radians(lat0)))), 8),
                    "accuracy_m": precision,
                    "timestamp_s": t,
                }
            )
            t += 1.5
    return lecturas


INTERIOR = recorrido_interior()
GPS = recorrido_gps()
AMBIENTE_L = [[0, 0], [6, 0], [6, 3], [3, 3], [3, 5], [0, 5]]  # 24 m², 22 m

# ----------------------------------------------------------------------------------------- utilidades


def status(code: int) -> list[str]:
    return [f'pm.test("HTTP {code}", () => pm.response.to.have.status({code}));']


def request(
    name: str,
    method: str,
    path: str,
    *,
    body=None,
    raw: str | None = None,
    form: dict | None = None,
    tests: list[str] | None = None,
    prerequest: list[str] | None = None,
    auth: str | None = "{{token}}",
    description: str = "",
) -> dict:
    req: dict = {"method": method, "header": [], "url": "{{base_url}}" + path, "description": description}
    if body is not None or raw is not None:
        req["header"].append({"key": "Content-Type", "value": "application/json"})
        req["body"] = {"mode": "raw", "raw": raw if raw is not None else json.dumps(body, ensure_ascii=False)}
    if form is not None:
        req["body"] = {"mode": "urlencoded", "urlencoded": [{"key": k, "value": v} for k, v in form.items()]}
    if auth is None:
        req["auth"] = {"type": "noauth"}
    else:
        req["auth"] = {"type": "bearer", "bearer": [{"key": "token", "value": auth, "type": "string"}]}
    events = []
    if prerequest:
        events.append({"listen": "prerequest", "script": {"type": "text/javascript", "exec": prerequest}})
    if tests:
        events.append({"listen": "test", "script": {"type": "text/javascript", "exec": tests}})
    return {"name": name, "event": events, "request": req}


def folder(name: str, description: str, items: list[dict]) -> dict:
    return {"name": name, "description": description, "item": items}


# --------------------------------------------------------------------------------------- 00 Preparación


def preparacion() -> dict:
    solo_primera = ["if (pm.info.iteration > 0) { pm.execution.skipRequest(); }"]
    return folder(
        "00 Preparación",
        "Crea un usuario nuevo, inicia sesión y deja un proyecto con un recorrido interior y uno exterior. "
        "Con datos de caja negra (newman -d) solo se ejecuta en la primera iteración.",
        [
            request(
                "Registrar usuario de prueba",
                "POST",
                "/auth/register",
                raw='{"email": "{{email}}", "full_name": "Usuario Postman", "password": "{{password}}"}',
                auth=None,
                prerequest=[
                    *solo_primera,
                    "const sufijo = Date.now() + '.' + Math.floor(Math.random() * 1e6);",
                    "pm.collectionVariables.set('email', `postman.${sufijo}@pruebas.metrik.pe`);",
                    "pm.collectionVariables.set('password', 'clave-postman-123');",
                ],
                tests=status(201),
            ),
            request(
                "Iniciar sesión",
                "POST",
                "/auth/login",
                form={"username": "{{email}}", "password": "{{password}}"},
                auth=None,
                prerequest=solo_primera,
                tests=[
                    *status(200),
                    "pm.collectionVariables.set('token', pm.response.json().access_token);",
                    'pm.test("Entrega un token bearer", () => pm.expect(pm.response.json().token_type).to.eql("bearer"));',
                ],
            ),
            request(
                "Crear proyecto",
                "POST",
                "/projects",
                body={"name": "Proyecto Postman", "description": "Creado por la colección de pruebas"},
                prerequest=solo_primera,
                tests=[*status(201), "pm.collectionVariables.set('project_id', pm.response.json().id);"],
            ),
            request(
                "Guardar recorrido interior (5 × 4 m)",
                "POST",
                "/projects/{{project_id}}/surveys",
                body={"name": "Sala Postman", "mode": "interior", "points": INTERIOR},
                prerequest=solo_primera,
                tests=[
                    *status(201),
                    "const s = pm.response.json(); pm.collectionVariables.set('survey_int', s.id);",
                    'pm.test("Área ≈ 20 m² (± 1,5)", () => pm.expect(s.area_m2).to.be.within(18.5, 21.5));',
                    'pm.test("Plano de 4 muros", () => pm.expect(s.vertices.length).to.eql(4));',
                ],
            ),
            request(
                "Guardar recorrido exterior GPS (40 × 25 m)",
                "POST",
                "/projects/{{project_id}}/surveys",
                body={"name": "Lote Postman", "mode": "exterior", "gps_points": GPS},
                prerequest=solo_primera,
                tests=[
                    *status(201),
                    "const s = pm.response.json(); pm.collectionVariables.set('survey_ext', s.id);",
                    'pm.test("Área ≈ 1000 m² (± 10 %)", () => pm.expect(s.area_m2).to.be.within(900, 1100));',
                    'pm.test("Trae incertidumbre U95", () => pm.expect(s.uncertainty).to.be.an("object"));',
                ],
            ),
        ],
    )


# ---------------------------------------------------------------------------------------- 01 Integración


def integracion() -> dict:
    items = [
        request(
            "PI-01 Usuario de la sesión",
            "GET",
            "/auth/me",
            tests=[
                *status(200),
                (
                    'pm.test("Es el usuario registrado", () => '
                    "pm.expect(pm.response.json().email).to.eql(pm.collectionVariables.get('email')));"
                ),
            ],
        ),
        request(
            "PI-02 Sin token no hay acceso",
            "GET",
            "/projects",
            auth=None,
            tests=status(401),
            description="RNF de seguridad: toda ruta de datos exige el token.",
        ),
        request(
            "PI-03 Contraseña incorrecta",
            "POST",
            "/auth/login",
            form={"username": "{{email}}", "password": "otra-clave-999"},
            auth=None,
            tests=status(401),
        ),
        request(
            "PI-04 Listar proyectos",
            "GET",
            "/projects",
            tests=[
                *status(200),
                (
                    'pm.test("Incluye el proyecto creado", () => pm.expect(pm.response.json().map(p => p.id))'
                    ".to.include(Number(pm.collectionVariables.get('project_id'))));"
                ),
            ],
        ),
        request(
            "PI-05 Recorridos del proyecto",
            "GET",
            "/projects/{{project_id}}/surveys",
            tests=[
                *status(200),
                'pm.test("Dos recorridos", () => pm.expect(pm.response.json().length).to.eql(2));',
            ],
        ),
        request(
            "PI-06 Detalle del recorrido interior",
            "GET",
            "/surveys/{{survey_int}}",
            tests=[
                *status(200),
                'pm.test("Tiene vértices", () => pm.expect(pm.response.json().vertices.length).to.be.above(2));',
            ],
        ),
        request(
            "PI-07 Renombrar recorrido",
            "PATCH",
            "/surveys/{{survey_int}}",
            body={"name": "Sala Postman renombrada"},
            tests=[
                *status(200),
                'pm.test("Nombre nuevo", () => pm.expect(pm.response.json().name).to.eql("Sala Postman renombrada"));',
            ],
        ),
        request(
            "PI-08 Exportar DXF suavizado",
            "GET",
            "/surveys/{{survey_int}}/export/dxf",
            tests=[
                *status(200),
                'pm.test("Tipo application/dxf", () => pm.expect(pm.response.headers.get("Content-Type")).to.include("dxf"));',
                (
                    'pm.test("Muros dibujados y sin trazo crudo", () => { const t = pm.response.text(); '
                    'pm.expect(t).to.include("MUROS"); pm.expect(t).to.not.include("Crudo: Area"); });'
                ),
            ],
        ),
        request(
            "PI-09 Exportar DXF sin suavizar (crudo)",
            "GET",
            "/surveys/{{survey_int}}/export/dxf?etapa=crudo",
            tests=[
                *status(200),
                'pm.test("Trae el trazo crudo", () => pm.expect(pm.response.text()).to.include("Crudo: Area"));',
                (
                    'pm.test("Archivo _crudo.dxf", () => pm.expect(pm.response.headers.get("Content-Disposition"))'
                    '.to.include("_crudo.dxf"));'
                ),
            ],
        ),
        request(
            "PI-10 Exportar DXF comparativo",
            "GET",
            "/surveys/{{survey_int}}/export/dxf?etapa=comparar",
            tests=[
                *status(200),
                (
                    'pm.test("MUROS, CRUDO y Diferencia", () => { const t = pm.response.text(); '
                    '["MUROS", "CRUDO", "Diferencia"].forEach(x => pm.expect(t).to.include(x)); });'
                ),
            ],
        ),
        request(
            "PI-11 Informe técnico PDF",
            "GET",
            "/surveys/{{survey_int}}/report.pdf",
            tests=[
                *status(200),
                'pm.test("Es un PDF", () => pm.expect(pm.response.headers.get("Content-Type")).to.include("pdf"));',
            ],
        ),
        request(
            "PI-12 Analizar polígono en L",
            "POST",
            "/geometry/analyze",
            body={"vertices": AMBIENTE_L},
            tests=[
                *status(200),
                "const g = pm.response.json();",
                'pm.test("Área 24 m²", () => pm.expect(g.area_m2).to.be.closeTo(24, 1e-6));',
                'pm.test("Perímetro 22 m", () => pm.expect(g.perimeter_m).to.be.closeTo(22, 1e-6));',
            ],
        ),
        request(
            "PI-13 Suavizar trazo",
            "POST",
            "/geometry/smooth",
            body={"points": INTERIOR},
            tests=[
                *status(200),
                'pm.test("4 vértices", () => pm.expect(pm.response.json().vertices.length).to.eql(4));',
            ],
        ),
        request(
            "PI-14 Distancia entre dos puntos",
            "POST",
            "/geometry/distance",
            body={"a": [0, 0], "b": [30, 40]},
            tests=[
                *status(200),
                'pm.test("50 m", () => pm.expect(JSON.stringify(pm.response.json())).to.include("50"));',
            ],
        ),
        request(
            "PI-15 Área GPS",
            "POST",
            "/gps/area",
            body={"points": GPS},
            tests=[
                *status(200),
                'pm.test("≈ 1000 m² (± 10 %)", () => pm.expect(pm.response.json().analysis.area_m2).to.be.within(900, 1100));',
            ],
        ),
        request(
            "PI-16 Cerco de alambre",
            "POST",
            "/surveys/{{survey_ext}}/fence",
            body={"kind": "wire"},
            tests=[
                *status(200),
                'pm.test("Con partidas", () => pm.expect(pm.response.json().items.length).to.be.above(0));',
            ],
        ),
        request(
            "PI-17 Metrado de acabados",
            "POST",
            "/surveys/{{survey_int}}/finishes",
            body={
                "height_m": 2.5,
                "openings": [{"wall": 0, "kind": "door", "width_m": 0.9, "height_m": 2.1}],
            },
            tests=status(200),
        ),
        request(
            "PI-18 Catálogo de precios",
            "GET",
            "/prices",
            tests=[
                *status(200),
                'pm.test("Es una lista", () => pm.expect(pm.response.json()).to.be.an("array"));',
            ],
        ),
        request(
            "PI-19 Medidas de wincha",
            "PUT",
            "/surveys/{{survey_int}}/references",
            body={
                "walls": [
                    {"wall_index": i, "readings_m": [5.0, 5.01, 4.99] if i % 2 == 0 else [4.0]}
                    for i in range(4)
                ]
            },
            tests=status(200),
        ),
        request(
            "PI-20 Margen de error del recorrido",
            "GET",
            "/surveys/{{survey_int}}/validation",
            tests=status(200),
        ),
        request(
            "PI-21 Plano de vivienda",
            "POST",
            "/projects/{{project_id}}/floor-plan",
            raw='{"rooms": [{{survey_int}}], "joins": []}',
            tests=status(200),
        ),
    ]
    return folder(
        "01 Integración", "Cada endpoint con datos válidos contra el servidor real (API + PostgreSQL).", items
    )


# ---------------------------------------------------------------------------------------- 02 Caja negra

TRES_GPS = GPS[:3]


def casos_caja_negra() -> list[dict]:
    """Clases de equivalencia (V = válida, I = inválida) y valores límite tomados de la especificación."""
    c = []

    def caso(cid, metodo, ruta, cuerpo, esperado, clase, descripcion):
        c.append(
            {
                "id": cid,
                "metodo": metodo,
                "ruta": ruta,
                "cuerpo": json.dumps(cuerpo, ensure_ascii=False),
                "esperado": esperado,
                "clase": clase,
                "descripcion": descripcion,
            }
        )

    usuario = {"email": "{email_nuevo}", "full_name": "Caja Negra"}
    caso(
        "PC-01",
        "POST",
        "/auth/register",
        {**usuario, "password": "a" * 7},
        422,
        "I",
        "Contraseña de 7 (límite − 1)",
    )
    caso(
        "PC-02",
        "POST",
        "/auth/register",
        {**usuario, "password": "a" * 8},
        201,
        "V",
        "Contraseña de 8 (límite)",
    )
    caso(
        "PC-03",
        "POST",
        "/auth/register",
        {**usuario, "password": "a" * 72},
        201,
        "V",
        "Contraseña de 72 (límite)",
    )
    caso(
        "PC-04",
        "POST",
        "/auth/register",
        {**usuario, "password": "a" * 73},
        422,
        "I",
        "Contraseña de 73 (límite + 1)",
    )
    caso("PC-05", "POST", "/auth/register", {**usuario, "email": "no-es-correo", "password": "a" * 8}, 422, "I",
         "Correo con formato inválido")  # fmt: skip
    caso("PC-06", "POST", "/auth/register", {"email": "{email}", "full_name": "Otra", "password": "a" * 8}, 409, "I",
         "Correo ya registrado")  # fmt: skip
    caso("PC-07", "POST", "/projects", {"name": ""}, 422, "I", "Nombre de proyecto vacío (límite − 1)")
    caso("PC-08", "POST", "/projects", {"name": "P" * 120}, 201, "V", "Nombre de 120 caracteres (límite)")
    caso("PC-09", "POST", "/projects", {"name": "P" * 121}, 422, "I", "Nombre de 121 caracteres (límite + 1)")
    caso(
        "PC-10",
        "POST",
        "/geometry/analyze",
        {"vertices": [[0, 0], [4, 0], [0, 3]]},
        200,
        "V",
        "3 vértices (mínimo)",
    )
    caso(
        "PC-11",
        "POST",
        "/geometry/analyze",
        {"vertices": [[0, 0], [4, 0]]},
        422,
        "I",
        "2 vértices (mínimo − 1)",
    )
    caso("PC-12", "POST", "/geometry/analyze", {"vertices": "abc"}, 422, "I", "Vértices de tipo texto")
    caso("PC-13", "POST", "/geometry/analyze", {}, 422, "I", "Cuerpo sin vértices")
    caso(
        "PC-14",
        "POST",
        "/geometry/scale",
        {"lengths_m": [5], "denominator": 50},
        200,
        "V",
        "Escala normalizada 1:50",
    )
    caso(
        "PC-15",
        "POST",
        "/geometry/scale",
        {"lengths_m": [5], "denominator": 33},
        422,
        "I",
        "Escala no normalizada 1:33",
    )
    caso("PC-16", "POST", "/gps/area", {"points": TRES_GPS}, 200, "V", "3 lecturas GPS (mínimo)")
    caso("PC-17", "POST", "/gps/area", {"points": TRES_GPS[:2]}, 422, "I", "2 lecturas GPS (mínimo − 1)")
    fuera = [{**TRES_GPS[0], "lat": 90.0001}, *TRES_GPS[1:]]
    caso("PC-18", "POST", "/gps/area", {"points": fuera}, 422, "I", "Latitud 90,0001 (fuera de rango)")
    negativa = [{**TRES_GPS[0], "accuracy_m": -1}, *TRES_GPS[1:]]
    caso("PC-19", "POST", "/gps/area", {"points": negativa}, 422, "I", "Precisión negativa")
    caso(
        "PC-20",
        "POST",
        "/gps/area",
        {"points": TRES_GPS, "transport": "avion"},
        422,
        "I",
        "Transporte desconocido",
    )
    caso(
        "PC-21",
        "POST",
        "/gps/area",
        {"points": TRES_GPS, "max_accuracy_m": 0},
        422,
        "I",
        "Precisión máxima 0",
    )
    caso("PC-22", "POST", "/projects/{project_id}/surveys", {"name": "Lote", "mode": "exterior", "gps_points": TRES_GPS[:2]},
         422, "I", "Recorrido exterior con 2 lecturas")  # fmt: skip
    caso("PC-23", "POST", "/projects/{project_id}/surveys", {"name": "", "mode": "interior", "points": INTERIOR[:50]},
         422, "I", "Recorrido sin nombre")  # fmt: skip
    caso(
        "PC-24",
        "POST",
        "/surveys/{survey_ext}/fence",
        {"kind": "madera"},
        422,
        "I",
        "Tipo de cerco desconocido",
    )
    caso("PC-25", "POST", "/surveys/{survey_ext}/fence", {"kind": "wire", "gates": [{"side": 9, "width_m": 3}]}, 422,
         "I", "Portón en un lado que no existe")  # fmt: skip
    caso("PC-26", "POST", "/surveys/{survey_ext}/fence", {"kind": "wire", "prices": {"posts_total": -1}}, 422, "I",
         "Precio negativo")  # fmt: skip
    caso("PC-27", "POST", "/surveys/999999/fence", {"kind": "wire"}, 404, "I", "Recorrido inexistente")
    caso(
        "PC-28",
        "POST",
        "/surveys/{survey_int}/finishes",
        {"height_m": 1.79},
        422,
        "I",
        "Altura 1,79 m (límite − 0,01)",
    )
    caso(
        "PC-29",
        "POST",
        "/surveys/{survey_int}/finishes",
        {"height_m": 1.8},
        200,
        "V",
        "Altura 1,80 m (límite)",
    )
    caso(
        "PC-30",
        "POST",
        "/surveys/{survey_int}/finishes",
        {"height_m": 6.0},
        200,
        "V",
        "Altura 6,00 m (límite)",
    )
    caso(
        "PC-31",
        "POST",
        "/surveys/{survey_int}/finishes",
        {"height_m": 6.01},
        422,
        "I",
        "Altura 6,01 m (límite + 0,01)",
    )
    caso(
        "PC-32",
        "POST",
        "/surveys/{survey_ext}/finishes",
        {"height_m": 2.5},
        422,
        "I",
        "Acabados en un terreno GPS",
    )
    muro = {"wall_index": 0, "readings_m": [5.0]}
    caso(
        "PC-33",
        "PUT",
        "/surveys/{survey_int}/references",
        {"walls": [muro]},
        200,
        "V",
        "1 lectura de wincha (mínimo)",
    )
    caso("PC-34", "PUT", "/surveys/{survey_int}/references", {"walls": [{**muro, "readings_m": [5.0] * 5}]}, 200, "V",
         "5 lecturas (máximo)")  # fmt: skip
    caso("PC-35", "PUT", "/surveys/{survey_int}/references", {"walls": [{**muro, "readings_m": [5.0] * 6}]}, 422, "I",
         "6 lecturas (máximo + 1)")  # fmt: skip
    caso("PC-36", "PUT", "/surveys/{survey_int}/references", {"walls": [{**muro, "readings_m": []}]}, 422, "I",
         "Sin lecturas")  # fmt: skip
    caso("PC-37", "PUT", "/surveys/{survey_int}/references", {"walls": [{**muro, "wall_index": -1}]}, 422, "I",
         "Índice de muro −1")  # fmt: skip
    caso("PC-38", "PUT", "/surveys/{survey_int}/references", {"walls": [muro], "real_area_m2": 0}, 422, "I",
         "Área real 0")  # fmt: skip
    caso("PC-39", "PUT", "/surveys/{survey_int}/references", {"walls": []}, 422, "I", "Sin muros")
    return c


def caja_negra() -> dict:
    def preparar(metodo: str) -> list[str]:
        return [
            "// Sin datos de caja negra (newman sin -d) o si el caso es de otro método, no se ejecuta",
            (
                f"if (!pm.iterationData.has('id') || pm.iterationData.get('metodo') !== '{metodo}') "
                "{ pm.execution.skipRequest(); }"
            ),
            "const v = n => String(pm.collectionVariables.get(n));",
            "const nuevo = `negra.${Date.now()}.${Math.floor(Math.random() * 1e6)}@pruebas.metrik.pe`;",
            (
                "const reemplazar = t => String(t).replaceAll('{project_id}', v('project_id'))"
                ".replaceAll('{survey_int}', v('survey_int')).replaceAll('{survey_ext}', v('survey_ext'))"
                ".replaceAll('{email_nuevo}', nuevo).replaceAll('{email}', v('email'));"
            ),
            "pm.variables.set('ruta_final', reemplazar(pm.iterationData.get('ruta')));",
            "pm.variables.set('cuerpo_final', reemplazar(pm.iterationData.get('cuerpo')));",
        ]

    probar = [
        "const d = pm.iterationData;",
        "pm.test(`${d.get('id')} [${d.get('clase')}] ${d.get('descripcion')} → HTTP ${d.get('esperado')}`, () =>",
        "  pm.response.to.have.status(Number(d.get('esperado'))));",
    ]
    items = [
        request(
            f"PC Caso de caja negra ({metodo})",
            metodo,
            "{{ruta_final}}",
            raw="{{cuerpo_final}}",
            prerequest=preparar(metodo),
            tests=probar,
        )
        for metodo in ("POST", "PUT")
    ]
    return folder(
        "02 Caja negra",
        "Clases de equivalencia y valores límite según la especificación (esquemas de la API). Correr con "
        "newman -d casos_caja_negra.json --folder '00 Preparación' --folder '02 Caja negra'.",
        items,
    )


# ------------------------------------------------------------------------------------ 03 Extremo a extremo


def extremo_a_extremo() -> dict:
    tok = "{{e2e_token}}"
    items = [
        request(
            "PE-01 Registrarse",
            "POST",
            "/auth/register",
            raw='{"email": "{{e2e_email}}", "full_name": "Usuario E2E", "password": "clave-e2e-12345"}',
            auth=None,
            prerequest=[
                (
                    "pm.collectionVariables.set('e2e_email', "
                    "`e2e.${Date.now()}.${Math.floor(Math.random() * 1e6)}@pruebas.metrik.pe`);"
                )
            ],
            tests=status(201),
        ),
        request(
            "PE-02 Iniciar sesión",
            "POST",
            "/auth/login",
            form={"username": "{{e2e_email}}", "password": "clave-e2e-12345"},
            auth=None,
            tests=[*status(200), "pm.collectionVariables.set('e2e_token', pm.response.json().access_token);"],
        ),
        request(
            "PE-03 Crear proyecto",
            "POST",
            "/projects",
            body={"name": "Casa E2E"},
            auth=tok,
            tests=[*status(201), "pm.collectionVariables.set('e2e_project', pm.response.json().id);"],
        ),
        request(
            "PE-04 Medir la sala (recorrido interior)",
            "POST",
            "/projects/{{e2e_project}}/surveys",
            body={"name": "Sala E2E", "mode": "interior", "points": INTERIOR},
            auth=tok,
            tests=[
                *status(201),
                "const s = pm.response.json(); pm.collectionVariables.set('e2e_survey', s.id);",
                'pm.test("Área ≈ 20 m²", () => pm.expect(s.area_m2).to.be.within(18.5, 21.5));',
            ],
        ),
        request(
            "PE-05 Descargar DXF comparativo",
            "GET",
            "/surveys/{{e2e_survey}}/export/dxf?etapa=comparar",
            auth=tok,
            tests=[
                *status(200),
                'pm.test("Capa CRUDO", () => pm.expect(pm.response.text()).to.include("CRUDO"));',
            ],
        ),
        request(
            "PE-06 Cargar medidas de wincha",
            "PUT",
            "/surveys/{{e2e_survey}}/references",
            body={
                "walls": [{"wall_index": i, "readings_m": [5.0] if i % 2 == 0 else [4.0]} for i in range(4)]
            },
            auth=tok,
            tests=status(200),
        ),
        request(
            "PE-07 Ver el margen de error",
            "GET",
            "/surveys/{{e2e_survey}}/validation",
            auth=tok,
            tests=status(200),
        ),
        request(
            "PE-08 Metrado de acabados",
            "POST",
            "/surveys/{{e2e_survey}}/finishes",
            body={"height_m": 2.5},
            auth=tok,
            tests=status(200),
        ),
        request(
            "PE-09 Informe técnico PDF",
            "GET",
            "/surveys/{{e2e_survey}}/report.pdf",
            auth=tok,
            tests=[
                *status(200),
                'pm.test("Es un PDF", () => pm.expect(pm.response.headers.get("Content-Type")).to.include("pdf"));',
            ],
        ),
        request(
            "PE-10 Borrar el proyecto", "DELETE", "/projects/{{e2e_project}}", auth=tok, tests=status(204)
        ),
        request(
            "PE-11 El proyecto ya no existe", "GET", "/projects/{{e2e_project}}", auth=tok, tests=status(404)
        ),
        request(
            "PE-12 Otro usuario no ve el recorrido borrado",
            "GET",
            "/surveys/{{e2e_survey}}",
            tests=status(404),
            description="Con el token del usuario de preparación: el recorrido de otro usuario (ya borrado) no existe.",
        ),
    ]
    return folder(
        "03 Extremo a extremo", "Flujo completo de un usuario nuevo contra el servidor real.", items
    )


# ------------------------------------------------------------------------------------------------ salida


def coleccion() -> dict:
    variables = ["email", "password", "token", "project_id", "survey_int", "survey_ext",
                 "e2e_email", "e2e_token", "e2e_project", "e2e_survey"]  # fmt: skip
    return {
        "info": {
            "name": "MetriK API — pruebas",
            "description": __doc__.strip(),
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
        },
        "event": [
            {
                "listen": "test",
                "script": {
                    "type": "text/javascript",
                    "exec": [
                        (
                            f'pm.test("Responde en menos de {LIMITE_MS} ms", () => '
                            f"pm.expect(pm.response.responseTime).to.be.below({LIMITE_MS}));"
                        ),
                    ],
                },
            }
        ],
        "variable": [{"key": k, "value": ""} for k in variables],
        "item": [preparacion(), integracion(), caja_negra(), extremo_a_extremo()],
    }


def main() -> None:
    def escribir(nombre: str, datos) -> None:
        (AQUI / nombre).write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    escribir("MetriK.postman_collection.json", coleccion())
    escribir(
        "local.postman_environment.json",
        {
            "name": "MetriK local (docker-compose.pruebas.yml)",
            "values": [{"key": "base_url", "value": "http://localhost:8000/api/v1", "enabled": True}],
        },
    )
    escribir("casos_caja_negra.json", casos_caja_negra())
    print("Colección, entorno y casos de caja negra generados en", AQUI)


if __name__ == "__main__":
    main()

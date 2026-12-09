"""Pruebas de integración: endpoints de autenticación + base de datos."""

import pytest
from sqlalchemy import select

from app.models.user import User
from tests.conftest import USUARIO


@pytest.mark.evidencia(
    id="BI-01",
    nombre="Registro de usuario persiste en la base de datos",
    requisito="RF-16",
    objetivo="Verificar que POST /auth/register crea el usuario en BD con la contraseña hasheada.",
    entrada=f"email={USUARIO['email']}, full_name={USUARIO['full_name']}",
    esperado="HTTP 201, usuario en BD, hashed_password distinto de la contraseña",
)
async def test_registro_persiste(client, db_session, api, evidencia):
    resp = await client.post(f"{api}/auth/register", json=USUARIO)
    user = (await db_session.execute(select(User).where(User.email == USUARIO["email"]))).scalar_one()
    evidencia["obtenido"] = f"HTTP {resp.status_code}, id={user.id}, hash={user.hashed_password[:7]}..."
    assert resp.status_code == 201
    assert "password" not in resp.json() and "hashed_password" not in resp.json()
    assert user.hashed_password != USUARIO["password"]


@pytest.mark.evidencia(
    id="BI-02",
    nombre="Registro con correo duplicado",
    requisito="RF-16",
    objetivo="Verificar que no se puede registrar dos veces el mismo correo.",
    entrada="Dos registros con el mismo email",
    esperado="El segundo devuelve HTTP 409",
)
async def test_registro_duplicado(client, registered_user, api, evidencia):
    resp = await client.post(f"{api}/auth/register", json=USUARIO)
    evidencia["obtenido"] = f"HTTP {resp.status_code}: {resp.json()['detail']}"
    assert resp.status_code == 409


@pytest.mark.evidencia(
    id="BI-03",
    nombre="Inicio de sesión con credenciales válidas",
    requisito="RF-16",
    objetivo="Verificar que POST /auth/login devuelve un token JWT.",
    entrada="Usuario registrado con su contraseña correcta",
    esperado="HTTP 200 y access_token de tipo bearer",
)
async def test_login_valido(client, registered_user, api, evidencia):
    resp = await client.post(
        f"{api}/auth/login", data={"username": USUARIO["email"], "password": USUARIO["password"]}
    )
    body = resp.json()
    evidencia["obtenido"] = f"HTTP {resp.status_code}, token_type={body.get('token_type')}"
    assert resp.status_code == 200
    assert body["token_type"] == "bearer" and body["access_token"]


@pytest.mark.evidencia(
    id="BI-04",
    nombre="Inicio de sesión con contraseña incorrecta",
    requisito="RNF-07",
    objetivo="Verificar que una contraseña incorrecta no permite iniciar sesión.",
    entrada="Usuario registrado con contraseña 'incorrecta'",
    esperado="HTTP 401",
)
async def test_login_invalido(client, registered_user, api, evidencia):
    resp = await client.post(
        f"{api}/auth/login", data={"username": USUARIO["email"], "password": "incorrecta"}
    )
    evidencia["obtenido"] = f"HTTP {resp.status_code}: {resp.json()['detail']}"
    assert resp.status_code == 401


@pytest.mark.evidencia(
    id="BI-05",
    nombre="Acceso a ruta protegida sin token",
    requisito="RNF-07",
    objetivo="Verificar que GET /auth/me exige autenticación.",
    entrada="Petición sin cabecera Authorization",
    esperado="HTTP 401",
)
async def test_me_sin_token(client, api, evidencia):
    resp = await client.get(f"{api}/auth/me")
    evidencia["obtenido"] = f"HTTP {resp.status_code}"
    assert resp.status_code == 401


@pytest.mark.evidencia(
    id="BI-65",
    nombre="Inicio de sesión con cuerpo JSON",
    requisito="RF-16",
    objetivo="Verificar que POST /auth/login/json acepta {email, password} en JSON y entrega un token que sirve "
    "para las rutas protegidas (igual que /auth/login con formulario).",
    entrada=f'{{"email": "{USUARIO["email"]}", "password": "<contraseña correcta>"}}',
    esperado="HTTP 200, token_type bearer y GET /auth/me con ese token devuelve el mismo usuario",
)
async def test_login_json(client, registered_user, api, evidencia):
    resp = await client.post(
        f"{api}/auth/login/json", json={"email": USUARIO["email"], "password": USUARIO["password"]}
    )
    token = resp.json().get("access_token", "")
    me = await client.get(f"{api}/auth/me", headers={"Authorization": f"Bearer {token}"})
    evidencia["obtenido"] = (
        f"HTTP {resp.status_code}, token_type={resp.json().get('token_type')}, me={me.status_code}"
    )
    assert resp.status_code == 200
    assert resp.json()["token_type"] == "bearer"
    assert me.status_code == 200 and me.json()["email"] == USUARIO["email"]


@pytest.mark.evidencia(
    id="BI-66",
    nombre="Inicio de sesión JSON con credenciales incorrectas",
    requisito="RF-16, RNF-07",
    objetivo="Verificar que /auth/login/json rechaza la contraseña incorrecta y el correo inexistente igual que "
    "el inicio de sesión con formulario.",
    entrada="Contraseña incorrecta; correo no registrado",
    esperado="HTTP 401 en ambos casos, con WWW-Authenticate: Bearer",
)
async def test_login_json_incorrecto(client, registered_user, api, evidencia):
    r1 = await client.post(
        f"{api}/auth/login/json", json={"email": USUARIO["email"], "password": "otra-clave-999"}
    )
    r2 = await client.post(
        f"{api}/auth/login/json", json={"email": "nadie@metrik.pe", "password": "clave-123456"}
    )
    evidencia["obtenido"] = f"{r1.status_code}, {r2.status_code}"
    assert (r1.status_code, r2.status_code) == (401, 401)
    assert r1.headers.get("www-authenticate") == "Bearer"


@pytest.mark.evidencia(
    id="BI-67",
    nombre="Inicio de sesión JSON con cuerpo inválido",
    requisito="RF-16",
    objetivo="Verificar que /auth/login/json valida el cuerpo: correo con formato inválido o sin contraseña.",
    entrada='{"email": "no-es-correo", "password": "x"}; {"email": "<correo válido>"}',
    esperado="HTTP 422 en ambos casos",
)
async def test_login_json_invalido(client, api, evidencia):
    r1 = await client.post(f"{api}/auth/login/json", json={"email": "no-es-correo", "password": "x"})
    r2 = await client.post(f"{api}/auth/login/json", json={"email": USUARIO["email"]})
    evidencia["obtenido"] = f"{r1.status_code}, {r2.status_code}"
    assert (r1.status_code, r2.status_code) == (422, 422)

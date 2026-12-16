"""Pruebas unitarias de seguridad: hash de contraseñas y tokens JWT."""

import time
from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.core.config import settings
from app.core.security import (
    TOKEN_CLOCK_LEEWAY_S,
    InvalidTokenError,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


@pytest.mark.evidencia(
    id="BU-01",
    nombre="Hash y verificación de contraseña correcta",
    requisito="RNF-07",
    objetivo="Verificar que la contraseña se guarda con hash bcrypt y se valida correctamente.",
    entrada="Contraseña 'clave-segura-123'",
    esperado="El hash es distinto al texto plano, empieza con '$2b$' y verify_password devuelve True",
)
def test_hash_y_verificacion_correcta(evidencia):
    hashed = hash_password("clave-segura-123")
    ok = verify_password("clave-segura-123", hashed)
    evidencia["obtenido"] = f"hash={hashed[:7]}... verificado={ok}"
    assert hashed != "clave-segura-123"
    assert hashed.startswith("$2b$")
    assert ok is True


@pytest.mark.evidencia(
    id="BU-02",
    nombre="Rechazo de contraseña incorrecta",
    requisito="RNF-07",
    objetivo="Verificar que una contraseña distinta no se valida contra el hash.",
    entrada="Hash de 'clave-segura-123', intento con 'otra-clave'",
    esperado="verify_password devuelve False",
)
def test_contrasena_incorrecta(evidencia):
    hashed = hash_password("clave-segura-123")
    ok = verify_password("otra-clave", hashed)
    evidencia["obtenido"] = f"verificado={ok}"
    assert ok is False


@pytest.mark.evidencia(
    id="BU-03",
    nombre="Generación y lectura de token JWT",
    requisito="RF-16",
    objetivo="Verificar que el token JWT conserva el id del usuario.",
    entrada="Usuario con id 42",
    esperado="decode_access_token devuelve '42'",
)
def test_token_ida_y_vuelta(evidencia):
    token = create_access_token(42)
    sujeto = decode_access_token(token)
    evidencia["obtenido"] = f"sujeto='{sujeto}'"
    assert sujeto == "42"


@pytest.mark.evidencia(
    id="BU-04",
    nombre="Rechazo de token expirado",
    requisito="RNF-07",
    objetivo="Verificar que un token vencido no es aceptado.",
    entrada="Token con expiración de -1 minuto",
    esperado="Se lanza InvalidTokenError",
)
def test_token_expirado(evidencia):
    token = create_access_token(1, expires_minutes=-1)
    time.sleep(0.01)
    with pytest.raises(InvalidTokenError) as exc:
        decode_access_token(token)
    evidencia["obtenido"] = f"InvalidTokenError: {exc.value}"


@pytest.mark.evidencia(
    id="BU-05",
    nombre="Rechazo de token alterado",
    requisito="RNF-07",
    objetivo="Verificar que un token modificado (firma inválida) es rechazado.",
    entrada="Token válido con el último carácter cambiado",
    esperado="Se lanza InvalidTokenError",
)
def test_token_alterado(evidencia):
    token = create_access_token(1)
    alterado = token[:-1] + ("A" if token[-1] != "A" else "B")
    with pytest.raises(InvalidTokenError) as exc:
        decode_access_token(alterado)
    evidencia["obtenido"] = f"InvalidTokenError: {exc.value}"


async def _max_gap_while(coro_factory, n: int) -> tuple[float, list]:
    """Ejecuta n corutinas a la vez y mide el mayor hueco entre «latidos» del bucle de eventos (cada 5 ms)."""
    import asyncio

    gaps, last, done = [], time.perf_counter(), False

    async def latido():
        nonlocal last
        while not done:
            await asyncio.sleep(0.005)
            now = time.perf_counter()
            gaps.append(now - last)
            last = now

    tarea = asyncio.create_task(latido())
    resultados = await asyncio.gather(*(coro_factory() for _ in range(n)))
    done = True
    await tarea
    return max(gaps), resultados


@pytest.mark.evidencia(
    id="BU-138",
    nombre="Cifrar contraseñas sin bloquear el servidor",
    requisito="RNF rendimiento (prueba de carga: register/login frenaban al resto de pedidos)",
    objetivo="Verificar que el hash bcrypt corre fuera del bucle de eventos: mientras se cifran 4 contraseñas, "
    "el servidor sigue atendiendo (el bucle late cada pocos milisegundos).",
    entrada="4 hash_password_async a la vez (bcrypt costo 12, ~0,2 s cada uno) y un latido cada 5 ms",
    esperado="hashes válidos ($2b$) y ningún hueco del bucle mayor a 100 ms",
)
async def test_hash_no_bloquea_el_bucle(evidencia):
    from app.core.security import hash_password_async

    hueco, hashes = await _max_gap_while(lambda: hash_password_async("clave-segura-123"), 4)
    evidencia["obtenido"] = f"hueco máximo={hueco * 1000:.1f} ms, hashes={len(hashes)}"
    assert all(h.startswith("$2b$") for h in hashes)
    assert hueco < 0.100


@pytest.mark.evidencia(
    id="BU-139",
    nombre="Verificar contraseñas sin bloquear el servidor",
    requisito="RNF rendimiento y RNF-07",
    objetivo="Verificar que el inicio de sesión valida la contraseña fuera del bucle de eventos y con el mismo "
    "resultado que la versión directa (correcta, incorrecta y hash dañado).",
    entrada="4 verify_password_async a la vez con la clave correcta; una incorrecta; un hash inválido",
    esperado="True ×4, False, False y ningún hueco del bucle mayor a 100 ms",
)
async def test_verificar_no_bloquea_el_bucle(evidencia):
    from app.core.security import verify_password_async

    hashed = hash_password("clave-segura-123")
    hueco, oks = await _max_gap_while(lambda: verify_password_async("clave-segura-123", hashed), 4)
    mala = await verify_password_async("otra-clave", hashed)
    dañado = await verify_password_async("clave-segura-123", "no-es-un-hash")
    evidencia["obtenido"] = (
        f"hueco máximo={hueco * 1000:.1f} ms, correctas={oks}, incorrecta={mala}, dañado={dañado}"
    )
    assert oks == [True] * 4
    assert (mala, dañado) == (False, False)
    assert hueco < 0.100


def _token_con_iat_adelantado(segundos: int) -> str:
    ahora = datetime.now(UTC)
    payload = {"sub": "7", "iat": ahora + timedelta(seconds=segundos), "exp": ahora + timedelta(minutes=5)}
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


@pytest.mark.evidencia(
    id="BU-142",
    nombre="Token con la hora de emisión ligeramente adelantada es válido",
    requisito="RNF-07",
    objetivo="Un salto del reloj hacia atrás entre emitir y verificar el token no debe dar 401 (causa de las pruebas inestables).",
    entrada=f"Token con iat adelantado 3 s (tolerancia = {TOKEN_CLOCK_LEEWAY_S} s)",
    esperado="decode_access_token devuelve el sujeto '7'",
)
def test_token_con_iat_adelantado_dentro_de_tolerancia(evidencia):
    sujeto = decode_access_token(_token_con_iat_adelantado(3))
    evidencia["obtenido"] = f"sujeto={sujeto}"
    assert sujeto == "7"


@pytest.mark.evidencia(
    id="BU-143",
    nombre="Token con la hora de emisión muy adelantada se rechaza",
    requisito="RNF-07",
    objetivo="La tolerancia es limitada: un token emitido en el futuro lejano sigue siendo inválido.",
    entrada=f"Token con iat adelantado {TOKEN_CLOCK_LEEWAY_S + 60} s",
    esperado="InvalidTokenError",
)
def test_token_con_iat_muy_adelantado_se_rechaza(evidencia):
    with pytest.raises(InvalidTokenError) as exc:
        decode_access_token(_token_con_iat_adelantado(TOKEN_CLOCK_LEEWAY_S + 60))
    evidencia["obtenido"] = f"InvalidTokenError: {exc.value}"

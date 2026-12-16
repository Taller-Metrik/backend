"""Hash de contraseñas (bcrypt) y tokens JWT."""

from datetime import UTC, datetime, timedelta

import bcrypt
import jwt
from anyio import to_thread

from app.core.config import settings


# Tolerancia (s) entre el reloj que emite el token y el que lo verifica. Sin ella, un reloj que retrocede
# unos instantes (p. ej. la VM de Docker Desktop) hace que PyJWT rechace por "iat" un token recién emitido.
TOKEN_CLOCK_LEEWAY_S = 10


class InvalidTokenError(Exception):
    """El token es inválido, expiró o no tiene sujeto."""


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


# bcrypt es lento a propósito (~0,2 s con costo 12) y libera el GIL: se corre en un hilo para no detener el bucle
# de eventos. Sin esto, cada registro o inicio de sesión frenaba todos los demás pedidos del servidor
# (prueba de carga con Locust, 50 usuarios: p95 de 8,2 s).
async def hash_password_async(password: str) -> str:
    return await to_thread.run_sync(hash_password, password)


async def verify_password_async(password: str, hashed: str) -> bool:
    return await to_thread.run_sync(verify_password, password, hashed)


def create_access_token(subject: str | int, expires_minutes: int | None = None) -> str:
    minutes = expires_minutes if expires_minutes is not None else settings.access_token_expire_minutes
    now = datetime.now(UTC)
    payload = {"sub": str(subject), "iat": now, "exp": now + timedelta(minutes=minutes)}
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> str:
    """Devuelve el sujeto (id de usuario) del token o lanza InvalidTokenError."""
    try:
        payload = jwt.decode(
            token, settings.secret_key, algorithms=[settings.jwt_algorithm], leeway=TOKEN_CLOCK_LEEWAY_S
        )
    except jwt.PyJWTError as exc:
        raise InvalidTokenError(str(exc)) from exc
    subject = payload.get("sub")
    if not subject:
        raise InvalidTokenError("Token sin sujeto")
    return str(subject)

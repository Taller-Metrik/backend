from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.core.deps import CurrentUserDep, DbDep
from app.schemas.auth import LoginJson, TokenResponse, UserCreate, UserResponse
from app.services.user_service import DuplicateEmailError, UserService

router = APIRouter(prefix="/auth", tags=["Autenticación"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: UserCreate, db: DbDep) -> UserResponse:
    try:
        user = await UserService(db).register(payload)
    except DuplicateEmailError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="El correo ya está registrado"
        ) from None
    return UserResponse.model_validate(user)


async def _token(db: DbDep, email: str, password: str) -> TokenResponse:
    token = await UserService(db).authenticate(email, password)
    if token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Correo o contraseña incorrectos",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
async def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbDep) -> TokenResponse:
    """Formulario OAuth2 (username = correo): lo usan la app y el botón Authorize de /docs."""
    return await _token(db, form.username, form.password)


@router.post("/login/json", response_model=TokenResponse)
async def login_json(payload: LoginJson, db: DbDep) -> TokenResponse:
    """Mismo inicio de sesión con cuerpo JSON {email, password}."""
    return await _token(db, payload.email, payload.password)


@router.get("/me", response_model=UserResponse)
async def me(current_user: CurrentUserDep) -> UserResponse:
    return UserResponse.model_validate(current_user)

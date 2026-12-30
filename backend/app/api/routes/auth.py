from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.api.deps import current_user, get_services
from app.services import auth_service
from app.services.container import Services

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterIn(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(min_length=1, max_length=100)


class LoginIn(BaseModel):
    email: str
    password: str


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(body: RegisterIn, services: Services = Depends(get_services)) -> dict[str, Any]:
    try:
        return await auth_service.register(services, body.email, body.password, body.name)
    except auth_service.AuthError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc


@router.post("/login")
async def login(body: LoginIn, services: Services = Depends(get_services)) -> dict[str, Any]:
    try:
        return await auth_service.login(services, body.email, body.password)
    except auth_service.AuthError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(exc)) from exc


@router.get("/me")
async def me(user: dict = Depends(current_user)) -> dict[str, Any]:
    return user

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from ..config import get_settings
from ..security import (COOKIE, MAX_AGE, check_origin, client_ip, limiter,
                        make_token, password_ok, require_auth, valid_token)

router = APIRouter(prefix="/api/auth")


class LoginIn(BaseModel):
    password: str = Field(min_length=1, max_length=256)


@router.post("/login")
async def login(body: LoginIn, request: Request, response: Response):
    check_origin(request)
    s = get_settings()
    if not s.access_password or len(s.secret_key) < 16:
        raise HTTPException(503, "Servidor sem NEXUS_ACCESS_PASSWORD / SECRET_KEY (mín. 16 caracteres).")
    key = f"login:{client_ip(request)}"
    if limiter.full(key, 5, 300):
        raise HTTPException(429, "Muitas tentativas de login. Aguarde alguns minutos.")
    if not password_ok(body.password):
        limiter.add(key)
        raise HTTPException(401, "Senha incorreta.")
    response.set_cookie(COOKIE, make_token(), max_age=MAX_AGE, httponly=True,
                        secure=s.cookie_secure, samesite="strict", path="/")
    return {"ok": True}


@router.post("/logout")
async def logout(request: Request, response: Response):
    check_origin(request)
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@router.get("/me", dependencies=[Depends(require_auth)])
async def me():
    return {"ok": True}

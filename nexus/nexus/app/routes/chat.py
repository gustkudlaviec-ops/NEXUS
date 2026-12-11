from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, field_validator

from ..config import MAX_MESSAGE_CHARS
from ..providers import get_provider
from ..providers.base import Provider, ProviderError
from ..security import client_ip, limiter, require_auth

router = APIRouter(prefix="/api")


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)
    session_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")

    @field_validator("message")
    @classmethod
    def not_blank(cls, v):
        if not v.strip():
            raise ValueError("mensagem vazia")
        return v.strip()


@router.post("/chat", dependencies=[Depends(require_auth)])
async def chat(body: ChatIn, request: Request, provider: Provider = Depends(get_provider)):
    limiter.check(f"chat:{client_ip(request)}", 20, 60)
    try:
        text = await provider.chat(body.message, body.session_id)
    except ProviderError as e:
        raise HTTPException(e.status, e.message)
    return {"response": text, "provider": provider.name}

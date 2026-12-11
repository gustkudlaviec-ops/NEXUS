from fastapi import APIRouter, Depends, HTTPException, Request

from ..providers import get_provider
from ..providers.base import Provider, ProviderError
from ..security import client_ip, limiter, require_auth

router = APIRouter(prefix="/api/model", dependencies=[Depends(require_auth)])


async def _run(request: Request, coro_fn):
    limiter.check(f"model:{client_ip(request)}", 10, 60)
    try:
        return await coro_fn()
    except ProviderError as e:
        raise HTTPException(e.status, e.message)


@router.get("/status")
async def status(request: Request, p: Provider = Depends(get_provider)):
    return await p.health()


@router.post("/start")
async def start(request: Request, p: Provider = Depends(get_provider)):
    return {"result": await _run(request, p.start)}


@router.post("/stop")
async def stop(request: Request, p: Provider = Depends(get_provider)):
    return {"result": await _run(request, p.stop)}

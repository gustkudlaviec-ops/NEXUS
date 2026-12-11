from fastapi import APIRouter, Depends

from ..providers import get_provider
from ..providers.base import Provider
from ..security import require_auth

router = APIRouter(prefix="/api")


@router.get("/health", dependencies=[Depends(require_auth)])
async def health(provider: Provider = Depends(get_provider)):
    return {"gateway": "ok", "provider": provider.name, "colab": await provider.health()}

import httpx

from ..config import get_settings
from .base import Provider, ProviderError


def _loaded(d: dict):
    """O formato de /status não foi especificado: interpreta chaves comuns, senão None (desconhecido)."""
    for k in ("model_loaded", "loaded", "is_loaded", "ready"):
        if isinstance(d.get(k), bool):
            return d[k]
    s = d.get("status") or d.get("state")
    if isinstance(s, str):
        s = s.lower()
        if s in ("loaded", "ready", "running", "online"):
            return True
        if s in ("unloaded", "stopped", "offline", "idle", "not_loaded"):
            return False
    return None


class ColabProvider(Provider):
    name = "colab"

    def __init__(self, base_url: str, api_key: str, client: httpx.AsyncClient | None = None):
        self.base_url, self.api_key = base_url, api_key
        self.client = client or httpx.AsyncClient()

    async def _request(self, method, path, timeout, json=None) -> dict:
        if not self.base_url or not self.api_key:
            raise ProviderError("COLAB_API_URL / COLAB_API_KEY não configuradas no servidor.", 503, "config")
        headers = {"X-API-Key": self.api_key, "ngrok-skip-browser-warning": "1"}
        try:
            r = await self.client.request(method, self.base_url + path, headers=headers, json=json, timeout=timeout)
        except httpx.TimeoutException:
            raise ProviderError("O Colab demorou demais para responder.", 504, "timeout")
        except httpx.HTTPError:
            raise ProviderError("Não foi possível conectar ao Colab. A sessão pode estar offline ou a URL do ngrok mudou.", 503, "offline")
        if "ngrok-error-code" in r.headers or r.text[:500].find("ERR_NGROK") >= 0:
            raise ProviderError("O túnel do ngrok está offline (sessão do Colab encerrada ou URL alterada).", 503, "offline")
        if r.status_code in (401, 403):
            raise ProviderError("O Colab recusou a API Key (verifique COLAB_API_KEY).", 502, "auth")
        try:
            data = r.json()
        except ValueError:
            data = None
        if r.status_code >= 400:
            detail = data.get("detail") if isinstance(data, dict) else None
            msg = f"O Colab respondeu com erro {r.status_code}" + (f": {detail}" if isinstance(detail, str) else ".")
            raise ProviderError(msg, 502, "upstream")
        if not isinstance(data, dict):
            raise ProviderError("Resposta inesperada do Colab (não é JSON).", 502, "bad_response")
        return data

    async def health(self) -> dict:
        out = {"reachable": False, "authorized": False, "model_loaded": None, "detail": None, "raw": None}
        try:
            data = await self._request("GET", "/status", 10)
        except ProviderError as e:
            out["detail"] = e.message
            if e.code == "auth":
                out["reachable"] = True
            return out
        return {**out, "reachable": True, "authorized": True, "model_loaded": _loaded(data), "raw": data}

    async def chat(self, message: str, session_id: str) -> str:
        data = await self._request("POST", "/chat", 120, {"message": message, "session_id": session_id})
        text = data.get("response")
        if not isinstance(text, str):
            raise ProviderError("O Colab não devolveu o campo 'response'.", 502, "bad_response")
        return text

    async def start(self) -> dict:
        return await self._request("POST", "/start", 240)

    async def stop(self) -> dict:
        return await self._request("POST", "/stop", 60)

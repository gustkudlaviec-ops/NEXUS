import hmac
import time
from collections import defaultdict, deque
from urllib.parse import urlparse

from fastapi import HTTPException, Request
from itsdangerous import BadSignature, URLSafeTimedSerializer

from .config import get_settings

COOKIE = "nexus_session"
MAX_AGE = 7 * 24 * 3600


class RateLimiter:
    def __init__(self):
        self.hits = defaultdict(deque)

    def _prune(self, key, window):
        q, now = self.hits[key], time.monotonic()
        while q and now - q[0] > window:
            q.popleft()
        return q

    def full(self, key, limit, window):
        return len(self._prune(key, window)) >= limit

    def add(self, key):
        self.hits[key].append(time.monotonic())

    def check(self, key, limit, window):
        if self.full(key, limit, window):
            raise HTTPException(429, "Muitas requisições. Aguarde um momento e tente novamente.")
        self.add(key)

    def reset(self):
        self.hits.clear()


limiter = RateLimiter()


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _ser():
    return URLSafeTimedSerializer(get_settings().secret_key, salt="nexus-session")


def make_token() -> str:
    return _ser().dumps({"ok": 1})


def valid_token(token) -> bool:
    if not token or len(get_settings().secret_key) < 16:
        return False
    try:
        _ser().loads(token, max_age=MAX_AGE)
        return True
    except BadSignature:
        return False


def password_ok(candidate: str) -> bool:
    expected = get_settings().access_password
    return bool(expected) and hmac.compare_digest(candidate.encode(), expected.encode())


def check_origin(request: Request):
    """Bloqueia requisições de escrita vindas de outro site (CSRF), além do SameSite=Strict."""
    origin = request.headers.get("origin")
    if origin and urlparse(origin).netloc != request.headers.get("host"):
        raise HTTPException(403, "Origem não permitida.")


def require_auth(request: Request):
    if not valid_token(request.cookies.get(COOKIE)):
        raise HTTPException(401, "Acesso não autorizado. Faça login.")
    if request.method not in ("GET", "HEAD"):
        check_origin(request)

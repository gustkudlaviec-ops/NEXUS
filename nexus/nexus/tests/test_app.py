from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.providers import get_provider
from app.providers.colab import ColabProvider
from app.security import limiter

PW, KEY = "senha-de-teste", "chave-colab"
calls, state = [], {"mode": "ok"}


def handler(req: httpx.Request):
    calls.append(req)
    m = state["mode"]
    if m == "offline":
        raise httpx.ConnectError("sem rota")
    if m == "badkey" or req.headers.get("x-api-key") != KEY:
        return httpx.Response(401, json={"detail": "bad key"})
    if req.url.path == "/status":
        return httpx.Response(200, json={"model_loaded": m != "unloaded"})
    if req.url.path == "/chat":
        if m == "unloaded":
            return httpx.Response(409, json={"detail": "Modelo não carregado"})
        return httpx.Response(200, json={"response": "Olá do Qwen!"})
    if req.url.path in ("/start", "/stop"):
        return httpx.Response(200, json={"status": "ok"})
    return httpx.Response(404)


@pytest.fixture
def client(monkeypatch):
    for k, v in dict(COLAB_API_URL="https://x.ngrok.test", COLAB_API_KEY=KEY,
                     NEXUS_ACCESS_PASSWORD=PW, SECRET_KEY="s" * 32).items():
        monkeypatch.setenv(k, v)
    limiter.reset(); calls.clear(); state["mode"] = "ok"
    prov = ColabProvider("https://x.ngrok.test", KEY, httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    app.dependency_overrides[get_provider] = lambda: prov
    yield TestClient(app, base_url="https://testserver")
    app.dependency_overrides.clear()


def login(c):
    r = c.post("/api/auth/login", json={"password": PW})
    assert r.status_code == 200
    return r


CHAT = {"message": "Olá, NEXUS!", "session_id": "abc123"}


def test_startup_and_index(client):
    assert client.get("/healthz").json() == {"status": "ok"}
    r = client.get("/")
    assert r.status_code == 200 and "NEXUS" in r.text
    assert "default-src 'self'" in r.headers["content-security-policy"]


@pytest.mark.parametrize("method,path", [("get", "/api/health"), ("post", "/api/chat"), ("get", "/api/model/status"),
                                         ("post", "/api/model/start"), ("post", "/api/model/stop"), ("get", "/api/auth/me")])
def test_protected_without_login(client, method, path):
    kw = {"json": CHAT} if path == "/api/chat" else {}
    assert getattr(client, method)(path, **kw).status_code == 401
    assert not calls  # nada chegou ao Colab


def test_login_cookie_flags_and_wrong_password(client):
    assert client.post("/api/auth/login", json={"password": "errada"}).status_code == 401
    sc = login(client).headers["set-cookie"].lower()
    assert "httponly" in sc and "secure" in sc and "samesite=strict" in sc
    assert client.get("/api/auth/me").status_code == 200
    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").status_code == 401


def test_login_lockout(client):
    for _ in range(5):
        assert client.post("/api/auth/login", json={"password": "x"}).status_code == 401
    assert client.post("/api/auth/login", json={"password": PW}).status_code == 429


def test_chat_ok_and_upstream_request(client):
    login(client)
    r = client.post("/api/chat", json=CHAT)
    assert r.status_code == 200 and r.json()["response"] == "Olá do Qwen!"
    req = calls[-1]
    assert req.url == "https://x.ngrok.test/chat"
    assert req.headers["x-api-key"] == KEY and req.headers["ngrok-skip-browser-warning"] == "1"
    assert b"abc123" in req.content and b"NEXUS" in req.content


@pytest.mark.parametrize("body", [{"message": "", "session_id": "a"}, {"message": "   ", "session_id": "a"},
                                  {"message": "x" * 4001, "session_id": "a"}, {"message": "oi", "session_id": "../x"},
                                  {"message": "oi"}])
def test_chat_invalid(client, body):
    login(client)
    assert client.post("/api/chat", json=body).status_code == 422
    assert not calls


def test_colab_offline(client):
    login(client); state["mode"] = "offline"
    r = client.post("/api/chat", json=CHAT)
    assert r.status_code == 503 and "Colab" in r.json()["detail"]
    h = client.get("/api/health").json()
    assert h["gateway"] == "ok" and h["colab"]["reachable"] is False


def test_model_unloaded(client):
    login(client); state["mode"] = "unloaded"
    assert client.get("/api/health").json()["colab"]["model_loaded"] is False
    r = client.post("/api/chat", json=CHAT)
    assert r.status_code == 502 and "Modelo não carregado" in r.json()["detail"]


def test_colab_rejects_key(client):
    login(client); state["mode"] = "badkey"
    c = client.get("/api/health").json()["colab"]
    assert c["reachable"] is True and c["authorized"] is False


def test_model_start_stop(client):
    login(client)
    assert client.post("/api/model/start").status_code == 200
    assert client.post("/api/model/stop").status_code == 200
    assert [r.url.path for r in calls] == ["/start", "/stop"]


def test_chat_rate_limit(client):
    login(client)
    codes = [client.post("/api/chat", json=CHAT).status_code for _ in range(21)]
    assert codes[:20] == [200] * 20 and codes[20] == 429


def test_cross_origin_post_blocked(client):
    login(client)
    r = client.post("/api/chat", json=CHAT, headers={"Origin": "https://evil.example"})
    assert r.status_code == 403 and not calls


def test_no_secrets_in_frontend():
    for f in Path("app/static").rglob("*"):
        if f.is_file():
            t = f.read_text()
            assert KEY not in t and PW not in t
            assert "COLAB_API_KEY" not in t and "X-API-Key" not in t

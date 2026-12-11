# NEXUS

Central pessoal de IA: frontend (HTML/CSS/JS) + Gateway FastAPI no mesmo serviço do Render, falando com a API do Colab (Qwen 2.5 1.5B) via ngrok. O navegador nunca fala com o Colab.

```
Navegador → NEXUS (Render: estáticos + /api/*) → ngrok → Colab (FastAPI + Qwen)
```

## Variáveis de ambiente
| Variável | Para quê |
|---|---|
| `COLAB_API_URL` | URL HTTPS do ngrok (sem `/` no final) |
| `COLAB_API_KEY` | A mesma chave que o Colab espera em `X-API-Key` |
| `NEXUS_ACCESS_PASSWORD` | Sua senha de acesso ao site |
| `SECRET_KEY` | Assina o cookie de sessão (≥16 caracteres). `render.yaml` pede ao Render para gerar |

## Rodar localmente (Windows/PowerShell)
```
python -m venv .venv; .venv\Scripts\activate
pip install -r requirements-dev.txt
$env:COLAB_API_URL="https://..."; $env:COLAB_API_KEY="..."; $env:NEXUS_ACCESS_PASSWORD="..."; $env:SECRET_KEY="uma-chave-longa-aleatoria"; $env:COOKIE_SECURE="false"
uvicorn app.main:app --reload
```
Abra http://localhost:8000. `COOKIE_SECURE=false` só em localhost. Testes: `python -m pytest` e `node --test tests/store.test.mjs`.

## Deploy no Render
1. Suba a pasta para um repositório no GitHub (o `.env` está no `.gitignore`).
2. Render → **New → Blueprint** (usa `render.yaml`) ou **New Web Service** com build `pip install -r requirements.txt` e start `uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'`, health check `/healthz`.
3. Em **Environment**, preencha as 4 variáveis. Gere a `SECRET_KEY` com `python -c "import secrets; print(secrets.token_urlsafe(48))"` se não usar o Blueprint.
4. Acesse a URL `*.onrender.com` e entre com a senha. A 1ª visita após inatividade leva ~1 min (plano gratuito dorme).

## Quando a URL do ngrok mudar
Render → serviço → **Environment** → edite `COLAB_API_URL` → Save (o serviço reinicia sozinho). Para evitar isso, use o domínio estático gratuito da sua conta ngrok (`ngrok http --url=SEU-DOMINIO 8000`).

## Decisões técnicas
- **Sessão**: cookie assinado (itsdangerous), HttpOnly+Secure+SameSite=Strict, 7 dias, sem banco (o disco do Render free é efêmero). Checagem extra de `Origin` em POSTs. Login: 5 erros/5 min por IP → bloqueio. Chat 20/min, modelo 10/min (limites em memória: reiniciam com o serviço).
- **Providers**: `app/providers/base.py` define `Provider` (health, chat, start, stop). Novo provedor = nova classe + trocar `get_provider()`. Seleção por usuário na UI ainda não existe.
- **Histórico**: localStorage. "Limpar" cria novo `session_id`, porque o Colab guarda contexto por sessão e não há endpoint para apagá-lo.
- **CSP** estrita: sem scripts/estilos inline.

## Limitações
- O formato de `GET /status` não foi informado; o Gateway reconhece `model_loaded`/`loaded`/`ready` ou `status` (loaded/unloaded...). Se não reconhecer, o modelo aparece como "desconhecido" e o JSON bruto fica em "Consultar estado do modelo". Ajuste `_loaded()` em `providers/colab.py`.
- Sem streaming (a resposta aparece inteira). Respostas > ~2 min dão timeout.
- Colab/ngrok/Render gratuitos podem cair ou dormir; o NEXUS mostra o erro real e nunca simula resposta nem reinicia o modelo sozinho.
- Limpar dados do navegador apaga o histórico.

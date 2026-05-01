# Secure AI Chat Backend

A FastAPI backend for a secure AI chat application backed by Claude (Anthropic).

## Features

- **Real AI responses** via Anthropic Claude (streaming SSE) with full conversation history
- **JWT / OIDC authentication** prepared for ZITADEL; dev-bypass token for local integration
- **Conversation storage** with strict user isolation (no cross-user data leakage)
- **Rate limiting** — per-user and per-IP sliding-window; `Retry-After` + `X-RateLimit-*` headers
- **Prompt injection defense** — 11 regex-based patterns covering jailbreak, delimiter injection, data exfiltration, and role override attempts
- **Input sanitisation** — NFC normalisation, C0/C1 control-character stripping, Unicode direction-override removal
- **Security headers** — CSP, HSTS, X-Frame-Options, Permissions-Policy, X-Permitted-Cross-Domain-Policies
- **JWKS cache with TTL** — signing keys refreshed every 15 minutes for key-rotation support
- **Structured security event logging** (JSON, stdout)

---

## Project structure

```text
app/
  main.py              # FastAPI app, middleware, lifespan, routers
  config.py            # Pydantic-settings (env-driven)
  db.py                # SQLAlchemy engine + session
  dependencies.py      # Auth + IP extraction FastAPI dependencies
  api/
    auth.py            # GET /api/auth/me
    chat.py            # POST /api/chat/stream (SSE)
    conversations.py   # CRUD for conversations (+ PATCH rename)
    health.py          # GET /api/health (includes DB probe)
  core/
    logging.py         # JSON structured security event logger
    prompt_defense.py  # Regex-based prompt injection detection
    rate_limit.py      # In-memory sliding-window rate limiter
    sanitization.py    # Unicode-aware text normalisation
    security.py        # OIDC JWT verification + JWKS cache
  middleware/
    security_headers.py  # HTTP security response headers
  models/              # SQLAlchemy ORM models (User, Conversation, Message)
  schemas/             # Pydantic request/response schemas
  services/
    conversation_service.py  # DB helpers for conversations/messages
    llm_service.py           # Anthropic streaming + mock fallback
```

---

## Quick start

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# Edit .env — at minimum set ANTHROPIC_API_KEY

# 4. Run
uvicorn app.main:app --reload

# 5. API docs (only available when DEBUG=true)
open http://127.0.0.1:8000/docs
```

---

## Authentication

### Development (frontend integration)

```env
ALLOW_DEV_AUTH=true
DEV_BEARER_TOKEN=dev-token
```

```http
Authorization: Bearer dev-token
```

The backend auto-provisions a local dev user. **Never use this in production.**

### Production (ZITADEL / OIDC)

```env
ALLOW_DEV_AUTH=false
OIDC_ISSUER=https://your-zitadel-instance.example.com
OIDC_AUDIENCE=your-api-audience
OIDC_JWKS_URL=https://your-zitadel-instance.example.com/oauth/v2/keys
```

JWT access tokens are verified against the JWKS endpoint (RS256). Keys are cached for 15 minutes.

---

## API endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/api/health` | No | Health check (includes DB probe) |
| `GET` | `/api/auth/me` | Yes | Current user info |
| `GET` | `/api/conversations` | Yes | List conversations (newest first) |
| `POST` | `/api/conversations` | Yes | Create a conversation |
| `GET` | `/api/conversations/{id}` | Yes | Get conversation + messages |
| `PATCH` | `/api/conversations/{id}` | Yes | Rename a conversation |
| `DELETE` | `/api/conversations/{id}` | Yes | Delete a conversation |
| `POST` | `/api/chat/stream` | Yes | Stream a chat response (SSE) |

---

## SSE event protocol

`POST /api/chat/stream` body:
```json
{ "message": "Hello!", "conversation_id": null }
```

Response (`text/event-stream`):
```
data: {"type":"start","conversation_id":1}

data: {"type":"token","content":"H"}

data: {"type":"token","content":"ello"}

data: {"type":"done","conversation_id":1}
```

Error event:
```
data: {"type":"error","message":"Streaming failed. Please try again."}
```

Response headers include rate-limit info:
```
X-RateLimit-Limit: 10
X-RateLimit-Remaining: 9
X-RateLimit-Reset: 60
```

---

## Anthropic / Claude integration

Set `ANTHROPIC_API_KEY` in `.env`. If absent, the service falls back to mock responses so frontend development can continue without a key.

```env
ANTHROPIC_API_KEY=sk-ant-...
ANTHROPIC_MODEL=claude-opus-4-6
ANTHROPIC_MAX_TOKENS=1024
```

The full conversation history (up to 40 messages) is sent with every request so Claude maintains context across turns.

---

## Security controls

| Control | Implementation |
|---------|---------------|
| Authentication | OIDC JWT (RS256) verified against live JWKS |
| JWKS key rotation | Cache TTL 15 min — new keys picked up automatically |
| Rate limiting | Sliding window per-user + per-IP; `Retry-After` on 429 |
| Concurrent stream cap | `MAX_CONCURRENT_STREAMS_PER_USER` (default 2) |
| Prompt injection | 11 regex patterns: jailbreak, delimiter injection, role override, exfiltration |
| Input sanitisation | NFC, control chars, Unicode direction overrides |
| Conversation isolation | All queries filter by `user_id` |
| Security headers | CSP, HSTS, X-Frame-Options, Permissions-Policy, etc. |
| Schema docs | Hidden in production (`DEBUG=false`) |
| Security logging | JSON events for auth, rate-limit, injection, stream errors |

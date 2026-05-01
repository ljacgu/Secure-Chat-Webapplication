from contextlib import asynccontextmanager

import swagger_ui_bundle
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from fastapi.staticfiles import StaticFiles

from app.api import auth, chat, conversations, health
from app.config import get_settings
from app.core.logging import log_security_event
from app.db import Base, engine
from app.middleware.ip_blocking import IPBlockingMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.models import Conversation, Message, User  # noqa: F401

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    log_security_event('server_startup', severity='info', env=settings.app_env)
    yield
    log_security_event('server_shutdown', severity='info')
    await engine.dispose()


app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url='/openapi.json' if settings.debug else None,
)

# Serve Swagger UI from local disk — no CDN needed
if settings.debug:
    app.mount(
        '/swagger-static',
        StaticFiles(directory=swagger_ui_bundle.swagger_ui_path),
        name='swagger-static',
    )

    @app.get('/docs', include_in_schema=False)
    async def swagger_ui_page():
        return get_swagger_ui_html(
            openapi_url='/openapi.json',
            title=f'{settings.app_name} - API Docs',
            swagger_js_url='/swagger-static/swagger-ui-bundle.js',
            swagger_css_url='/swagger-static/swagger-ui.css',
        )

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=['GET', 'POST', 'PATCH', 'DELETE', 'OPTIONS'],
    allow_headers=['Authorization', 'Content-Type', 'Accept', 'Cache-Control'],
)
# IPBlockingMiddleware is added last so Starlette places it outermost,
# meaning it runs first and short-circuits blocked IPs before CORS or auth.
app.add_middleware(IPBlockingMiddleware)

app.include_router(health.router, prefix='/api')
app.include_router(auth.router, prefix='/api/auth')
app.include_router(conversations.router, prefix='/api/conversations')
app.include_router(chat.router, prefix='/api/chat')


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    app.openapi_schema = get_openapi(
        title=settings.app_name,
        version='0.1.0',
        openapi_version='3.0.3',
        routes=app.routes,
    )
    return app.openapi_schema


app.openapi = custom_openapi


@app.get('/')
async def root():
    return {'message': 'Secure AI Chat Backend is running'}

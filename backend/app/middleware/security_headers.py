from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

# Docs paths only exist in DEBUG mode. Skip the strict CSP so Swagger UI
# can load its JS and CSS from local static files without being blocked.
_DOCS_PATHS = {'/docs', '/redoc', '/openapi.json', '/swagger-static'}


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)

        # Prevent MIME-type sniffing
        response.headers['X-Content-Type-Options'] = 'nosniff'

        # Prevent clickjacking
        response.headers['X-Frame-Options'] = 'DENY'

        # Limit referrer information leakage
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'

        # Disable caching for all API responses
        response.headers['Cache-Control'] = 'no-store'

        # Skip strict CSP for docs paths — Swagger UI needs to load local JS/CSS
        is_docs = any(request.url.path.startswith(p) for p in _DOCS_PATHS)
        if not is_docs:
            response.headers['Content-Security-Policy'] = (
                "default-src 'none'; frame-ancestors 'none'; base-uri 'self'"
            )

        # Force HTTPS for 2 years (only meaningful when served over TLS)
        response.headers['Strict-Transport-Security'] = (
            'max-age=63072000; includeSubDomains; preload'
        )

        # Block Adobe Flash / PDF cross-domain policy files
        response.headers['X-Permitted-Cross-Domain-Policies'] = 'none'

        # Restrict browser feature access
        response.headers['Permissions-Policy'] = (
            'geolocation=(), microphone=(), camera=(), payment=()'
        )

        return response

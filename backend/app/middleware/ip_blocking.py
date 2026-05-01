from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.core.ip_blocker import is_ip_blocked
from app.core.logging import log_security_event


class IPBlockingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Honour X-Forwarded-For so proxied requests are blocked by their real IP.
        # Only the first (left-most) address is trusted; others may be injected.
        xff = request.headers.get('x-forwarded-for')
        if xff:
            ip = xff.split(',')[0].strip()
        elif request.client:
            ip = request.client.host
        else:
            ip = 'unknown'

        if ip != 'unknown' and is_ip_blocked(ip):
            log_security_event(
                'blocked_ip_request',
                severity='warning',
                ip=ip,
                method=request.method,
                path=request.url.path,
            )
            return JSONResponse(
                status_code=403,
                content={'detail': 'Access denied: Your IP address has been blocked.'},
            )

        return await call_next(request)
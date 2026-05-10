"""Pure-ASGI middleware that sets OWASP-recommended security headers.

Implemented as a callable class with no inheritance — keeps the architectural
test happy and avoids the ``BaseHTTPMiddleware`` complexity. Reads no
environment variables; receives :class:`Settings` from the composition root.
"""

from __future__ import annotations

from dataclasses import dataclass

from starlette.middleware import Middleware
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from naruszenia.kernel.identity.config import Settings

__all__ = ["add_security_headers"]


_BASE_HEADERS: tuple[tuple[bytes, bytes], ...] = (
    (b"x-content-type-options", b"nosniff"),
    (b"x-frame-options", b"DENY"),
    (b"referrer-policy", b"strict-origin-when-cross-origin"),
)

_PRODUCTION_HEADERS: tuple[tuple[bytes, bytes], ...] = (
    (b"strict-transport-security", b"max-age=31536000; includeSubDomains"),
    (b"content-security-policy", b"default-src 'self'; script-src 'self'"),
)


@dataclass
class _SecurityHeadersMiddleware:
    """Pure-ASGI middleware: appends security headers to every HTTP response.

    Composed (no class inheritance). Production-only headers are appended when
    ``settings.is_production`` is ``True``.
    """

    app: ASGIApp
    settings: Settings

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Wrap the downstream ASGI app and inject headers on response start."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        is_prod = self.settings.is_production

        async def _send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers: list[tuple[bytes, bytes]] = list(message.get("headers") or [])
                headers.extend(_BASE_HEADERS)
                if is_prod:
                    headers.extend(_PRODUCTION_HEADERS)
                message["headers"] = headers
            await send(message)

        await self.app(scope, receive, _send_with_headers)


def add_security_headers(settings: Settings) -> Middleware:
    """Return a Starlette :class:`Middleware` that sets OWASP security headers.

    Headers applied to every HTTP response:

    * ``X-Content-Type-Options: nosniff``
    * ``X-Frame-Options: DENY``
    * ``Referrer-Policy: strict-origin-when-cross-origin``

    Headers applied only when ``settings.is_production`` is ``True``:

    * ``Strict-Transport-Security: max-age=31536000; includeSubDomains``
    * ``Content-Security-Policy: default-src 'self'; script-src 'self'``

    The composition root passes the returned middleware to ``FastAPI(middleware=[...])``.
    """
    return Middleware(_SecurityHeadersMiddleware, settings=settings)

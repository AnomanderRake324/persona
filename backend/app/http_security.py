import json
import logging
from collections import deque
from time import perf_counter

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from .config import Settings

log = logging.getLogger("persona.http")
MAX_BODY = 65536
READ_METHODS = {"GET", "HEAD", "OPTIONS"}


class HttpSecurity:
    def __init__(self, app: ASGIApp, settings: Settings) -> None:
        self.app, self.settings = app, settings

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        method = scope["method"]
        headers = {key.lower(): value for key, value in scope["headers"]}
        started = perf_counter()

        async def secure_send(message: Message) -> None:
            if message["type"] == "http.response.start":
                values = list(message.get("headers", []))
                values.extend(
                    [
                        (b"cache-control", b"no-store"),
                        (b"x-content-type-options", b"nosniff"),
                        (b"referrer-policy", b"no-referrer"),
                        (b"x-frame-options", b"DENY"),
                    ]
                )
                if self.settings.secure_cookie:
                    values.append((b"strict-transport-security", b"max-age=31536000"))
                message["headers"] = values
                log.info(
                    json.dumps(
                        {
                            "event": "http_request",
                            "method": method,
                            "status": message["status"],
                            "ms": round((perf_counter() - started) * 1000, 2),
                        }
                    )
                )
            await send(message)

        async def reject(status: int, detail: str) -> None:
            await secure_send(
                {
                    "type": "http.response.start",
                    "status": status,
                    "headers": [(b"content-type", b"application/json")],
                }
            )
            await secure_send({"type": "http.response.body", "body": json.dumps({"detail": detail}).encode()})

        if method not in READ_METHODS:
            if headers.get(b"origin") != self.settings.origin.encode("ascii"):
                await reject(403, "Origin rejected")
                return
            messages: deque[Message] = deque()
            size = 0
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    return
                size += len(message.get("body", b""))
                if size > MAX_BODY or len(messages) >= 1024:
                    await reject(413, "Request body too large")
                    return
                messages.append(message)
                if not message.get("more_body"):
                    break

            async def replay() -> Message:
                return messages.popleft() if messages else await receive()

            await self.app(scope, replay, secure_send)
        else:
            await self.app(scope, receive, secure_send)

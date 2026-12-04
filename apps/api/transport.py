"""Bound HTTP bodies before multipart parsing, including chunked uploads."""

from starlette.responses import JSONResponse


class BodyLimit:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in {"POST", "PATCH", "PUT", "DELETE"}:
            return await self.app(scope, receive, send)
        path = scope["path"]
        limit = (
            21 * 1024**2
            if path.endswith("/voice")
            else 6 * 1024**2
            if path.endswith(("/resumes", "/jobs/upload"))
            else 512 * 1024
        )
        length = dict(scope["headers"]).get(b"content-length", b"0")
        size = 0
        chunks = []
        if length.isdigit() and int(length) <= limit:
            while True:
                event = await receive()
                if event["type"] == "http.disconnect":
                    return
                size += len(event.get("body", b""))
                if size > limit:
                    break
                chunks.append(event.get("body", b""))
                if not event.get("more_body"):
                    body = b"".join(chunks)
                    chunks.clear()

                    async def replay():
                        nonlocal body
                        if body is not None:
                            value, body = body, None
                            return {"type": "http.request", "body": value, "more_body": False}
                        return await receive()

                    return await self.app(scope, replay, send)
        return await JSONResponse({"detail": "Request exceeds the allowed size."}, 413)(
            scope, receive, send
        )

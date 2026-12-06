"""Headers for the audio files the Voice step plays (v3-05). Gradio's file route (`/gradio_api/file=<path>`) already answers Range requests with 206 + Content-Range, the right audio MIME type, ETag and Last-Modified
(VERIFIED on gradio 6.32, see notes/research/voice_2026.md), but sends no Cache-Control and no Accept-Ranges on a 206. The page always asks with `?v=<mtime>`, so a changed clip is a new URL and a short private cache is safe.
This middleware only rewrites response headers (nothing is read, nothing waits), so it cannot block the event loop; it never touches any other path."""

CACHE = b"private, max-age=3600"


class CacheHeaders:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "") if scope.get("type") == "http" else ""
        if scope.get("method") != "GET" or not path.startswith("/gradio_api/file=") or not path.lower().endswith((".wav", ".mp3")) or b"v=" not in scope.get("query_string", b""):
            return await self.app(scope, receive, send)

        async def wrapped(msg):
            if msg["type"] == "http.response.start" and msg["status"] in (200, 206):
                have = {k.lower() for k, _ in msg.get("headers", [])}
                extra = []
                if b"cache-control" not in have:
                    extra.append((b"cache-control", CACHE))
                if b"accept-ranges" not in have:
                    extra.append((b"accept-ranges", b"bytes"))
                msg = {**msg, "headers": list(msg.get("headers", [])) + extra}
            await send(msg)
        await self.app(scope, receive, wrapped)

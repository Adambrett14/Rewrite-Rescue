"""Loopback development server. Run with Python 3.12 and Pydantic installed."""

from pathlib import Path
from wsgiref.simple_server import make_server

from api.rescue import app

PUBLIC = Path(__file__).parent / "public"
TYPES = {
    ".html": "text/html; charset=utf-8",
    ".mjs": "text/javascript",
    ".svg": "image/svg+xml",
    ".css": "text/css",
    ".woff2": "font/woff2",
    ".png": "image/png",
}


def serve(env, respond):
    path = env["PATH_INFO"]
    if env["HTTP_HOST"] not in ("127.0.0.1:4393", "localhost:4393"):
        respond("403 Forbidden", [])
        return [b""]
    if path == "/api/rescue":
        env["rescue.local"] = True
        return app(env, respond)
    name = "index.html" if path == "/" else path[1:]
    asset = (PUBLIC / name).resolve()
    if asset.parent != PUBLIC.resolve() or not asset.is_file() or asset.suffix not in TYPES:
        respond("404 Not Found", [])
        return [b""]
    respond("200 OK", [
        ("Content-Type", TYPES[asset.suffix]),
        ("Cache-Control", "no-store"),
        ("Content-Security-Policy", "default-src 'self'; object-src 'none'; base-uri 'none'"),
    ])
    return [asset.read_bytes()]


if __name__ == "__main__":
    with make_server("127.0.0.1", 4393, serve) as server:
        print("Rewrite Rescue at http://127.0.0.1:4393")
        server.serve_forever()

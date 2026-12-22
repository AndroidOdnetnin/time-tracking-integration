"""Serve the compiled demo on one loopback port. All records live in memory."""
import argparse
import re
import secrets
import socket
from pathlib import Path
from threading import Lock
from typing import Annotated, Literal

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError
import uvicorn

from demo import Demo, ReviewConflict

HOST = "127.0.0.1"
DIST = Path(__file__).resolve().parent / "frontend" / "dist"


class Command(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    action: Literal["preview", "reset"]


class MapEntry(Command):
    action: Literal["map"]
    item: int
    version: int


class Reviewed(Command):
    action: Literal["apply", "edit"]
    review: Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")]


def create_app(port: int, directory: Path = DIST) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    authority = f"{HOST}:{port}"
    day = Demo()
    lock = Lock()
    key = secrets.token_urlsafe(32)
    html = (directory / "index.html").read_text(encoding="utf-8")
    if html.count("__DEMO_KEY__") != 1:
        raise ValueError("Rebuild the demo interface.")
    home = html.replace("__DEMO_KEY__", key)
    # Only serve the compiled scripts and styles referenced by this build.
    assets = {}
    for name in re.findall(r'"/assets/([A-Za-z0-9_-]+\.(?:js|css))"', html):
        path = (directory / "assets" / name).resolve()
        if not path.is_relative_to(directory.resolve()):
            raise ValueError("Unexpected asset location.")
        media = "text/css" if name.endswith(".css") else "text/javascript"
        assets[name] = (path.read_bytes(), media)

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        headers = request.headers
        if headers.getlist("host") != [authority]:
            return Response(status_code=403)
        if request.method == "POST":
            sent = headers.get("x-demo-key", "").encode()
            if (headers.getlist("origin") != [f"http://{authority}"]
                    or not secrets.compare_digest(sent, key.encode())):
                return Response(status_code=403)
            if headers.get("content-type", "").split(";")[0].strip() != "application/json":
                return Response(status_code=415)
            length = headers.get("content-length", "")
            if not re.fullmatch("[0-9]{1,4}", length) or int(length) > 1024:
                return Response(status_code=413)
        result = await call_next(request)
        result.headers["Cache-Control"] = "no-store"
        result.headers["Referrer-Policy"] = "no-referrer"
        result.headers["X-Content-Type-Options"] = "nosniff"
        result.headers["Content-Security-Policy"] = (
            "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
            "img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
        )
        return result

    @app.get("/")
    def index():
        return HTMLResponse(home)

    @app.get("/assets/{name}")
    def asset(name: str):
        if name not in assets:
            return Response(status_code=404)
        body, media = assets[name]
        return Response(body, media_type=media)

    @app.post("/api/day")
    async def command(request: Request):
        try:
            payload = await request.json()
            if not isinstance(payload, dict):
                raise ValueError
            action = payload.get("action")
            model = MapEntry if action == "map" else Reviewed if action in ("apply", "edit") else Command
            cmd = model.model_validate(payload)
            with lock:
                if isinstance(cmd, MapEntry):
                    return day.map_entry(cmd.item, cmd.version)
                if isinstance(cmd, Reviewed):
                    if cmd.action == "edit":
                        day.outside_edit(cmd.review)
                        return {"edited": True}
                    return day.apply(cmd.review)
                if cmd.action == "reset":
                    day.reset()
                return day.preview()
        except ReviewConflict as error:
            return JSONResponse({"error": str(error)}, status_code=409)
        except (ValueError, ValidationError, RecursionError):
            return JSONResponse({"error": "Invalid demo request."}, status_code=400)

    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=0, help="Default: choose a free local port")
    args = parser.parse_args()
    if not (DIST / "index.html").is_file():
        parser.error("Run npm --prefix frontend ci --ignore-scripts and npm --prefix frontend run build first.")
    with socket.socket() as sock:
        sock.bind((HOST, args.port))
        port = sock.getsockname()[1]
        config = uvicorn.Config(create_app(port), proxy_headers=False, access_log=False,
                                server_header=False, ws="none", log_level="warning")
        print(f"Open http://{HOST}:{port}/ in your browser. Stop with Ctrl+C.", flush=True)
        uvicorn.Server(config).run(sockets=[sock])


if __name__ == "__main__":
    main()

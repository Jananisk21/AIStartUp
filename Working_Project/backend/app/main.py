from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import models  # noqa: F401  (registers the tables)
from .config import CORS_ORIGINS, FRONTEND_DIST
from .db import Base, engine
from .routers import analyses, auth, misc
from .services.dataset import store


@asynccontextmanager
async def lifespan(_):
    Base.metadata.create_all(engine)
    store()  # load data and fit or read the text models before the first request
    yield


app = FastAPI(title="AI Startup Intelligence API", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])
for r in (auth.router, analyses.router, misc.router):
    app.include_router(r)


@app.exception_handler(RequestValidationError)
async def invalid(_: Request, exc: RequestValidationError):
    e = exc.errors()[0]
    field = str(e["loc"][-1]).replace("_", " ")
    return JSONResponse({"detail": f"{field.capitalize()}: {e['msg'].removeprefix('Value error, ')}"}, status_code=422)


if FRONTEND_DIST.exists():  # one-command mode: the API also serves the built website
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            return JSONResponse({"detail": "Not found"}, status_code=404)
        f = (FRONTEND_DIST / path).resolve()
        if path and f.is_file() and f.is_relative_to(FRONTEND_DIST.resolve()):
            return FileResponse(f)
        return FileResponse(FRONTEND_DIST / "index.html")

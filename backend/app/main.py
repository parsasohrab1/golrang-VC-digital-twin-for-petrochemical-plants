"""REASON HTTP API and, when the console is built, the operator UI."""

from __future__ import annotations

from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from app.campaign import build_and_save
from app.config import static_dir
from app.queries import condition, console, grades, meta, quality, scenario, twin, validation
from app.security import authenticate, issue, verify

bearer = HTTPBearer(auto_error=False)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    build_and_save(rebuild=False)
    yield


app = FastAPI(
    title="REASON",
    version="1.0.0",
    description=(
        "Petropalatos decision layer for a polypropylene line. "
        "TRL 5 prototype validated in a relevant simulated environment."
    ),
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class LoginIn(BaseModel):
    username: str
    password: str


class ScenarioIn(BaseModel):
    as_of: str | None = None
    hydrogen_ppm: float = Field(ge=15, le=1200)
    temperature_c: float = Field(ge=67, le=74)
    donor_ratio: float = Field(ge=0.8, le=1.2)


def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
    if credentials is None:
        raise HTTPException(status_code=401, detail="ورود لازم است")
    user = verify(credentials.credentials)
    if user is None:
        raise HTTPException(status_code=401, detail="نشست نامعتبر است")
    return user


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "product": "REASON", "trl": 5}


@app.post("/api/login")
def login(body: LoginIn) -> dict:
    user = authenticate(body.username, body.password)
    if user is None:
        raise HTTPException(status_code=401, detail="نام کاربری یا رمز نادرست است")
    return {"token": issue(user), "user": user}


@app.get("/api/meta")
def read_meta() -> dict:
    return meta()


@app.get("/api/console")
def read_console(
    as_of: str | None = None,
    hours: int = Query(default=48, ge=0, le=400),
    _user: dict = Depends(current_user),
) -> dict:
    return console(as_of, hours)


@app.get("/api/twin")
def read_twin(as_of: str | None = None, _user: dict = Depends(current_user)) -> dict:
    return twin(as_of)


@app.get("/api/quality")
def read_quality(
    as_of: str | None = None,
    hours: int = Query(default=48, ge=0, le=400),
    _user: dict = Depends(current_user),
) -> dict:
    return quality(as_of, hours)


@app.get("/api/grades")
def read_grades(as_of: str | None = None, _user: dict = Depends(current_user)) -> dict:
    return grades(as_of)


@app.get("/api/condition")
def read_condition(
    as_of: str | None = None,
    hours: int = Query(default=168, ge=0, le=400),
    _user: dict = Depends(current_user),
) -> dict:
    return condition(as_of, hours)


@app.get("/api/validation")
def read_validation(_user: dict = Depends(current_user)) -> dict:
    return validation()


@app.post("/api/scenarios")
def read_scenario(body: ScenarioIn, _user: dict = Depends(current_user)) -> dict:
    return scenario(body.as_of, body.hydrogen_ppm, body.temperature_c, body.donor_ratio)


def _mount_ui() -> None:
    folder = static_dir()
    if folder is None:
        return
    index = folder / "index.html"
    if not index.exists():
        return

    @app.get("/", include_in_schema=False)
    def ui_root() -> FileResponse:
        return FileResponse(index)

    @app.get("/{path:path}", include_in_schema=False)
    def ui_spa(path: str) -> FileResponse:
        if path.startswith("api"):
            raise HTTPException(status_code=404)
        root = folder.resolve()
        candidate = (folder / path).resolve()
        if root not in candidate.parents and candidate != root:
            raise HTTPException(status_code=404)
        if candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(index)


_mount_ui()


def main() -> None:
    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=False)


if __name__ == "__main__":
    main()

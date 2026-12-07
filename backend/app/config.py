"""Runtime paths. Environment variables override defaults so tests stay isolated."""

from __future__ import annotations

import os
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
BACKEND_DIR = APP_DIR.parent
REPO_DIR = BACKEND_DIR.parent


def data_dir() -> Path:
    path = Path(os.environ.get("REASON_DATA", BACKEND_DIR / "data"))
    path.mkdir(parents=True, exist_ok=True)
    return path


def db_path() -> Path:
    override = os.environ.get("REASON_DB")
    if override:
        path = Path(override)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path
    return data_dir() / "reason.db"


def model_path() -> Path:
    override = os.environ.get("REASON_MODEL")
    if override:
        path = Path(override)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path
    return data_dir() / "softsensor.joblib"


def secret() -> str:
    return os.environ.get("REASON_SECRET", "reason-trl5-demo-not-for-production")


def static_dir() -> Path | None:
    override = os.environ.get("REASON_STATIC")
    if override:
        path = Path(override)
        return path if path.exists() else None
    candidate = REPO_DIR / "frontend" / "dist"
    return candidate if candidate.exists() else None

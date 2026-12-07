"""Isolate tests from the developer's campaign database."""

from __future__ import annotations

import os
from pathlib import Path

root = Path(__file__).resolve().parent / "_workdir"
root.mkdir(exist_ok=True)
for child in root.glob("*"):
    if child.is_file():
        child.unlink()

os.environ["REASON_DATA"] = str(root)
os.environ["REASON_DB"] = str(root / "reason.db")
os.environ["REASON_MODEL"] = str(root / "model.joblib")
os.environ["REASON_SECRET"] = "test-secret"

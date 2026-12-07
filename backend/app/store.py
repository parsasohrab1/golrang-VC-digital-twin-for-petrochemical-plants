"""SQLite persistence and the in-memory campaign used by the API."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field

from app.config import db_path


@dataclass
class Store:
    samples: list[dict] = field(default_factory=list)
    labs: list[dict] = field(default_factory=list)
    transitions: list[dict] = field(default_factory=list)
    events: list[dict] = field(default_factory=list)
    report: dict = field(default_factory=dict)


STORE = Store()


def connect() -> sqlite3.Connection:
    connection = sqlite3.connect(db_path())
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    with connect() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS documents (
                name TEXT PRIMARY KEY,
                payload TEXT NOT NULL
            );
            """
        )


def save_campaign(samples, labs, transitions, events, report) -> None:
    init_db()
    payload = {
        "samples": samples,
        "labs": labs,
        "transitions": transitions,
        "events": events,
        "report": report,
    }
    with connect() as connection:
        connection.execute(
            "INSERT INTO documents (name, payload) VALUES ('campaign', ?) "
            "ON CONFLICT(name) DO UPDATE SET payload = excluded.payload",
            (json.dumps(payload),),
        )
    load()


def load() -> bool:
    init_db()
    with connect() as connection:
        row = connection.execute("SELECT payload FROM documents WHERE name = 'campaign'").fetchone()
    if row is None:
        return False
    payload = json.loads(row["payload"])
    STORE.samples = payload["samples"]
    STORE.labs = payload["labs"]
    STORE.transitions = payload["transitions"]
    STORE.events = payload["events"]
    STORE.report = payload["report"]
    return True


def empty() -> bool:
    init_db()
    with connect() as connection:
        row = connection.execute("SELECT 1 FROM documents WHERE name = 'campaign'").fetchone()
    return row is None

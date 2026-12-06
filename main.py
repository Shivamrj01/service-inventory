import json
import sqlite3
from contextlib import contextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

DB_PATH = "inventory.db"

Environment = Literal["dev", "staging", "prod"]
Status = Literal["active", "degraded", "deprecated", "retired"]


class ServiceIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    owner: str = Field(min_length=1, max_length=100)
    environment: Environment = "dev"
    status: Status = "active"
    url: str | None = None
    repo: str | None = None
    description: str = ""
    tags: list[str] = []


class Service(ServiceIn):
    id: int


@contextmanager
def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with db() as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS services (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                owner TEXT NOT NULL,
                environment TEXT NOT NULL,
                status TEXT NOT NULL,
                url TEXT,
                repo TEXT,
                description TEXT NOT NULL DEFAULT '',
                tags TEXT NOT NULL DEFAULT '[]',
                UNIQUE (name, environment)
            )"""
        )


def row_to_service(row: sqlite3.Row) -> Service:
    d = dict(row)
    d["tags"] = json.loads(d["tags"])
    return Service(**d)


app = FastAPI(title="Service Inventory", version="0.1.0")
init_db()


@app.get("/api/services", response_model=list[Service])
def list_services(
    q: str | None = Query(None, description="Search name, owner, description, tags"),
    environment: Environment | None = None,
    status: Status | None = None,
):
    sql, args = "SELECT * FROM services WHERE 1=1", []
    if environment:
        sql += " AND environment = ?"
        args.append(environment)
    if status:
        sql += " AND status = ?"
        args.append(status)
    if q:
        sql += " AND (name LIKE ? OR owner LIKE ? OR description LIKE ? OR tags LIKE ?)"
        args += [f"%{q}%"] * 4
    sql += " ORDER BY name COLLATE NOCASE"
    with db() as conn:
        return [row_to_service(r) for r in conn.execute(sql, args)]


@app.get("/api/services/{service_id}", response_model=Service)
def get_service(service_id: int):
    with db() as conn:
        row = conn.execute("SELECT * FROM services WHERE id = ?", (service_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Service not found")
    return row_to_service(row)


@app.post("/api/services", response_model=Service, status_code=201)
def create_service(body: ServiceIn):
    try:
        with db() as conn:
            cur = conn.execute(
                """INSERT INTO services (name, owner, environment, status, url, repo, description, tags)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (body.name, body.owner, body.environment, body.status, body.url,
                 body.repo, body.description, json.dumps(body.tags)),
            )
            new_id = cur.lastrowid
    except sqlite3.IntegrityError:
        raise HTTPException(409, f"'{body.name}' already exists in {body.environment}")
    return get_service(new_id)


@app.put("/api/services/{service_id}", response_model=Service)
def update_service(service_id: int, body: ServiceIn):
    try:
        with db() as conn:
            cur = conn.execute(
                """UPDATE services SET name=?, owner=?, environment=?, status=?, url=?,
                   repo=?, description=?, tags=? WHERE id=?""",
                (body.name, body.owner, body.environment, body.status, body.url,
                 body.repo, body.description, json.dumps(body.tags), service_id),
            )
            if cur.rowcount == 0:
                raise HTTPException(404, "Service not found")
    except sqlite3.IntegrityError:
        raise HTTPException(409, f"'{body.name}' already exists in {body.environment}")
    return get_service(service_id)


@app.delete("/api/services/{service_id}", status_code=204)
def delete_service(service_id: int):
    with db() as conn:
        cur = conn.execute("DELETE FROM services WHERE id = ?", (service_id,))
    if cur.rowcount == 0:
        raise HTTPException(404, "Service not found")


@app.get("/", include_in_schema=False)
def ui():
    return FileResponse("static/index.html")


app.mount("/static", StaticFiles(directory="static"), name="static")

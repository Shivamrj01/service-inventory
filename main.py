import sqlite3
from contextlib import contextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

DB_PATH = "inventory.db"


class ProductIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    quantity: int = Field(ge=0)
    price: float = Field(ge=0, allow_inf_nan=False)


class Product(ProductIn):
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
            """CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL COLLATE NOCASE UNIQUE,
                quantity INTEGER NOT NULL CHECK (quantity >= 0),
                price REAL NOT NULL CHECK (price >= 0)
            )"""
        )


app = FastAPI(title="Product Inventory", version="0.1.0")
init_db()


@app.get("/api/products", response_model=list[Product])
def list_products(q: str | None = Query(None, description="Search product names")):
    sql, args = "SELECT * FROM products", []
    if q:
        sql += " WHERE name LIKE ?"
        args.append(f"%{q}%")
    sql += " ORDER BY name COLLATE NOCASE"
    with db() as conn:
        return [dict(row) for row in conn.execute(sql, args)]


@app.get("/api/products/{product_id}", response_model=Product)
def get_product(product_id: int):
    with db() as conn:
        row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Product not found")
    return dict(row)


@app.post("/api/products", response_model=Product, status_code=201)
def create_product(body: ProductIn):
    name = body.name.strip()
    if not name:
        raise HTTPException(422, "Product name cannot be blank")
    try:
        with db() as conn:
            cur = conn.execute(
                "INSERT INTO products (name, quantity, price) VALUES (?, ?, ?)",
                (name, body.quantity, body.price),
            )
            new_id = cur.lastrowid
    except sqlite3.IntegrityError:
        raise HTTPException(409, f"'{name}' already exists")
    return get_product(new_id)


@app.put("/api/products/{product_id}", response_model=Product)
def update_product(product_id: int, body: ProductIn):
    name = body.name.strip()
    if not name:
        raise HTTPException(422, "Product name cannot be blank")
    try:
        with db() as conn:
            cur = conn.execute(
                "UPDATE products SET name=?, quantity=?, price=? WHERE id=?",
                (name, body.quantity, body.price, product_id),
            )
            if cur.rowcount == 0:
                raise HTTPException(404, "Product not found")
    except sqlite3.IntegrityError:
        raise HTTPException(409, f"'{name}' already exists")
    return get_product(product_id)


@app.delete("/api/products/{product_id}", status_code=204)
def delete_product(product_id: int):
    with db() as conn:
        cur = conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
    if cur.rowcount == 0:
        raise HTTPException(404, "Product not found")


@app.get("/", include_in_schema=False)
def ui():
    return FileResponse(Path(__file__).with_name("index.html"))

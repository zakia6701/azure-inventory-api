"""Inventory API: a small REST service for tracking products in stock."""

import sqlite3
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Response, status

from app.config import API_TITLE, API_VERSION
from app.database import connection, init_db
from app.models import ProductIn, ProductOut, ProductUpdate


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create the schema once, when the app starts, not on every import."""
    init_db()
    yield


app = FastAPI(
    title=API_TITLE,
    version=API_VERSION,
    description="Track products in inventory: unique SKUs, stock counts, prices.",
    lifespan=lifespan,
)


@app.get("/", tags=["health"])
def read_root():
    return {"message": "Inventory API is running", "version": API_VERSION}


@app.get("/health", tags=["health"])
def health_check():
    """Liveness probe. The deploy workflow polls this before calling a release good."""
    return {"status": "healthy", "version": API_VERSION}


@app.get("/products", response_model=list[ProductOut], tags=["products"])
def list_products():
    with connection() as conn:
        rows = conn.execute("SELECT * FROM products ORDER BY id").fetchall()
    return [dict(row) for row in rows]


@app.get("/products/{product_id}", response_model=ProductOut, tags=["products"])
def get_product(product_id: int):
    with connection() as conn:
        row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return dict(row)


@app.post(
    "/products",
    response_model=ProductOut,
    status_code=status.HTTP_201_CREATED,
    tags=["products"],
)
def create_product(product: ProductIn):
    with connection() as conn:
        try:
            cursor = conn.execute(
                "INSERT INTO products (name, sku, price, quantity) VALUES (?, ?, ?, ?)",
                (product.name, product.sku, product.price, product.quantity),
            )
            conn.commit()
        except sqlite3.IntegrityError as exc:
            # The UNIQUE constraint on sku is the database enforcing the rule,
            # not the application trusting itself to check first.
            raise HTTPException(status_code=409, detail="SKU already exists") from exc
        product_id = cursor.lastrowid
    return {"id": product_id, **product.model_dump()}


@app.patch("/products/{product_id}", response_model=ProductOut, tags=["products"])
def update_product(product_id: int, changes: ProductUpdate):
    """Partial update. Only the fields present in the body are written."""
    fields = changes.model_dump(exclude_unset=True)
    if not fields:
        raise HTTPException(status_code=422, detail="No fields to update")

    assignments = ", ".join(f"{column} = ?" for column in fields)
    values = [*fields.values(), product_id]

    with connection() as conn:
        try:
            cursor = conn.execute(f"UPDATE products SET {assignments} WHERE id = ?", values)
            conn.commit()
        except sqlite3.IntegrityError as exc:
            raise HTTPException(status_code=409, detail="SKU already exists") from exc

        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Product not found")

        row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    return dict(row)


@app.delete(
    "/products/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["products"],
)
def delete_product(product_id: int):
    with connection() as conn:
        cursor = conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
        conn.commit()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Product not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)

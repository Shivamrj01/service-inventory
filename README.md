# Product Inventory

A FastAPI and SQLite app for managing products, quantities, and unit prices.

    pip install -r requirements.txt
    fastapi dev main.py

- Inventory UI: http://127.0.0.1:8000/
- API docs: http://127.0.0.1:8000/docs

The UI supports adding, editing, searching, and deleting products and summarizes total units and inventory value. Prices are entered in USD.

Endpoints:

- `GET /api/products?q=` - list products, optionally filtered by name
- `POST /api/products` - add a product
- `GET /api/products/{id}` - retrieve a product
- `PUT /api/products/{id}` - update a product
- `DELETE /api/products/{id}` - delete a product

Product fields are `name`, `quantity` (a non-negative integer), and `price` (a non-negative USD unit price). Product names must be unique.

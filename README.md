# Service Inventory

FastAPI backend (SQLite) with a single-page UI.

    pip install -r requirements.txt
    fastapi dev main.py

- UI:       http://127.0.0.1:8000/
- API docs: http://127.0.0.1:8000/docs

Endpoints: GET/POST `/api/services`, GET/PUT/DELETE `/api/services/{id}`.
GET supports `?q=`, `?environment=`, `?status=`.

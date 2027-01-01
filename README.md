# electronic-signature-platform-mvp
Core of a web-based e-signature MVP (SOW 000123). Not production ready.

## Run
    pip install -r requirements.txt
    DEV_MODE=1 python app.py      # http://127.0.0.1:5000
    python -m pytest -q
Production also needs DATABASE_URL, REDIS_URL, DATA_KEY and PUBLIC_BASE_URL.

## Architecture
Flask -> PostgreSQL (SQLite for local development), Redis for rate limits, encrypted PDFs on disk. Schema: `models.py`, migrations: `migrations/`.

## Status
See docs/REQUIREMENTS_TRACEABILITY.md. Not production ready.

## REST API
Create a key on the dashboard, send `Authorization: Bearer <key>`.
- `GET /api/v1/documents?page=1`, `POST` same path (multipart `title`, `pdf`)
- `GET /api/v1/documents/<id>`
- `POST /api/v1/documents/<id>/send` with `{"mode":"parallel","recipients":[{"name":"A","email":"a@x.com"}]}`
- `POST /api/v1/documents/<id>/cancel`

Docker and CI have not been run. Production settings: docs/DEPLOYMENT_GUIDE.md.

Signature boxes can be placed by page and coordinates after sending. Visual signatures only, not cryptographic.

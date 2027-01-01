# electronic-signature-platform-mvp
Core of a web-based e-signature MVP (SOW 000123). Not production ready.

## Run
    pip install -r requirements.txt
    DEV_MODE=1 python app.py      # http://127.0.0.1:5000
    python -m pytest -q
Outside DEV_MODE set SECRET_KEY and serve over HTTPS, e.g. `gunicorn 'app:create_app()'` (install gunicorn).

## Architecture
Flask (`app.py`) -> SQLite (`instance/db.sqlite`) and PDF files in `instance/`; UI in `templates/page.html`.
Tables: orgs, users, docs, recipients, audit.

## Status
Implemented and tested: owner and viewer roles, member add and remove, admin overview (set ADMIN_IDS to user ids), two pre-built text templates, cancel, expiry, partially signed state, decline, drawn signatures, login, registration, PDF upload check, sequential and parallel typed signing, single-use links,
certificate, organization isolation, CSRF rejection, audit chain check.
Implemented, not tested: organization rename, reminders (new link), reactivating an expired document.
Mocked: email delivery (the owner copies the link from the screen; for sequential signing, presses "New link" for the next signer).
Not implemented: Aadhaar eSign (needs an authorized provider), SMS OTP, radio fields, signature field detection, OpenAPI, webhooks,
billing/trial, automatic reminders, multiple organizations per user, PostgreSQL, migrations, Docker Compose, full docs set.

## Security limits
Rate limiting is in memory, per process. No email verification. The audit HMAC chain detects edits but not removal of the latest entries.
Drawn and typed signatures are not Aadhaar eSign or certificate-based digital signatures.

## REST API
Create a key on the dashboard, send `Authorization: Bearer <key>`.
- `GET /api/v1/documents?page=1`, `POST` same path (multipart `title`, `pdf`)
- `GET /api/v1/documents/<id>`
- `POST /api/v1/documents/<id>/send` with `{"mode":"parallel","recipients":[{"name":"A","email":"a@x.com"}]}`
- `POST /api/v1/documents/<id>/cancel`

Dockerfile and CI workflow are included but have not been run. Set `SECRET_KEY` and `PUBLIC_BASE_URL` (https), mount `/app/instance`, use HTTPS.

Signature boxes can be placed by page and coordinates after sending. Visual signatures only, not cryptographic.

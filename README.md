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
Not implemented: Aadhaar eSign (needs an authorized provider), SMS OTP, AcroForm field filling, REST API, OpenAPI, webhooks,
billing/trial, automatic reminders, multiple organizations per user, rate limiting, PostgreSQL, migrations, Docker, CI, full docs set.

## Security limits
No rate limiting or email verification. The audit HMAC chain detects edits but not removal of the latest entries.
Drawn and typed signatures are not Aadhaar eSign or certificate-based digital signatures.

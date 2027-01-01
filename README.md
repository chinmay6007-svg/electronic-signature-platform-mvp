# SignDesk — Electronic Signature Platform MVP

SignDesk V7 is a Flask-based electronic-signature MVP supporting document upload, recipient signing workflows, PDF form filling, audit logging and completion certificates.

**Status:** Implemented MVP for repository-based technical review. Full production deployment and independent security certification remain outstanding.

## Features

- Admin, owner and viewer accounts; link-based recipients.
- Sequential and parallel recipient signing.
- Typed and drawn signatures.
- Coordinate-based signature placement.
- Document templates and PDF form filling.
- Document decline, cancellation and expiry.
- Completion certificates and audit logging.
- REST API subset.
- AES-256-GCM encryption for newly stored PDF objects.
- PostgreSQL, Redis and Cloudflare R2 production integrations.

## Added features and demos

- Roles: admin (members and documents), owner (documents), viewer (read only), recipient (signing link only).
- Trial and usage limits (`TRIAL_DAYS`, `TRIAL_DOC_LIMIT`, `PAID_DOC_LIMIT`) and dashboard usage figures.
- Automatic reminders: run `flask --app app:create_app send-reminders` from a scheduler such as cron (Docker Compose includes a `scheduler` service). Needs `PUBLIC_BASE_URL` and SMTP.
- Demo only (`DEV_MODE=1 DEMO_MODE=1`): OTP printed to the server log, mock eSign and mock checkout. No SMS, Aadhaar eSign or payment takes place.
- An older local SQLite database must be moved aside before running this version.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, Flask |
| Frontend | Jinja2, HTML, CSS, JavaScript |
| Database | PostgreSQL; SQLite for local development |
| Migrations | Alembic |
| Database access | SQLAlchemy |
| Rate limiting | Redis |
| Object storage | Cloudflare R2 |
| Object encryption | AES-256-GCM |
| Audit integrity | HMAC-SHA256 hash chain |
| Application server | Gunicorn |
| Containers | Docker, Docker Compose |
| CI | GitHub Actions |
| Testing | pytest |

## Project Structure

- `app.py` — Flask application and routes.
- `models.py` — database models.
- `migrations/` — Alembic migrations.
- `templates/` — HTML templates.
- `static/` — frontend assets.
- `test_app.py` — application tests.
- `tests_integration.py` — integration tests.
- `docs/` — engineering and architecture documentation.
- `Dockerfile` — container build.
- `docker-compose.yml` — application, PostgreSQL and Redis configuration.

## Local Development

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the application with `DEV_MODE=1 python app.py`.

Open `http://127.0.0.1:5000` in your browser.

Run automated tests with `python -m pytest -q`.

## Production Configuration

Production requires `SECRET_KEY`, `PUBLIC_BASE_URL`, `DATABASE_URL`, `REDIS_URL`, `DATA_KEY`, `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` and `R2_BUCKET`.

Use `.env.example` as a reference. Never commit `.env` or expose production credentials.

See `docs/DEPLOYMENT_GUIDE.md` for deployment instructions.

## REST API

Authenticate using `Authorization: Bearer <key>`.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/documents?page=1` | List documents |
| POST | `/api/v1/documents` | Upload a PDF |
| GET | `/api/v1/documents/<id>` | Retrieve document details |
| POST | `/api/v1/documents/<id>/send` | Send for signing |
| POST | `/api/v1/documents/<id>/cancel` | Cancel a document |

The upload endpoint accepts multipart fields `title` and `pdf`.

## Testing and CI

Latest recorded verification:
- 26 local pytest tests passed.
- GitHub Actions SQLite test suite passed.
- GitHub Actions PostgreSQL 16 test suite passed.
- Docker image build passed in GitHub Actions.
- Application compilation checks passed.

Docker is not installed in the Termux environment. The image build was verified in CI; a complete production deployment has not been verified.

## Engineering Documentation

See the `docs/` directory:

- `SYSTEM_ARCHITECTURE.md`
- `ARCHITECTURE_DIAGRAMS.md`
- `DATABASE_DESIGN.md`
- `SECURITY_DESIGN.md`
- `API_DOCUMENTATION.md`
- `DEPLOYMENT_GUIDE.md`
- `TESTING_STRATEGY.md`
- `REQUIREMENTS_TRACEABILITY.md`
- `PROJECT_STATUS.md`
- `FINAL_ENGINEERING_REPORT.md`

## Known Limitations

- Signing links are emailed when `SMTP_HOST`, `SMTP_USER` and `SMTP_PASSWORD` are set (optional: `SMTP_PORT`, `SMTP_FROM`); owners also see links on screen.
- Full recipient account management is not implemented.
- Real SMS OTP and Aadhaar eSign provider integration are not implemented.
- A billing provider and real payments are not implemented.
- Automatic PDF signature-field detection is not implemented.
- Full production deployment, disaster recovery and independent penetration testing remain outstanding.

Visual signatures are not equivalent to certificate-backed cryptographic digital signatures.

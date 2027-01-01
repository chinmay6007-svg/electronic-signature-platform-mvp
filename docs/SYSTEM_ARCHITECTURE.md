# System Architecture — V7

## 1. Overview

SignDesk is a Flask-based electronic-signature platform MVP. It supports document upload, recipient workflows, PDF signing, document status management, audit logging and certificate generation.

The application uses a modular infrastructure architecture while retaining a single Flask application codebase.

## 2. Application Components

- Flask: Web application, authentication, document workflows and REST API.
- Jinja2: Server-rendered user interface.
- PostgreSQL: Production relational database.
- SQLite: Local development database.
- SQLAlchemy: Database engine and schema models.
- Alembic: PostgreSQL schema migrations.
- Redis: Shared rate-limiting infrastructure.
- Cloudflare R2: Object storage for encrypted PDFs and audit checkpoints.
- AES-256-GCM: Encryption of stored PDF objects.
- Gunicorn: WSGI application server.
- Docker: Container packaging and deployment.

## 3. Database Design

The database contains seven principal tables:

1. orgs
2. users
3. api_keys
4. docs
5. recipients
6. placements
7. audit

Database models are defined in models.py. PostgreSQL schema creation and upgrades are managed through Alembic migrations.

## 4. Document Storage

Uploaded, signed and certificate PDF objects are encrypted with AES-256-GCM; production requires the DATA_KEY.

Production configuration requires Cloudflare R2 credentials. Local development can use filesystem storage.

The encryption key must be backed up separately. Losing the key can make encrypted documents unrecoverable.

## 5. Audit Architecture

Document events are recorded in a database audit table.

Each event contains a previous hash and an HMAC-SHA256 integrity hash. PostgreSQL advisory locks serialize document audit updates across workers.

When R2 is configured, the latest audit count and hash are stored as an external checkpoint. Local development uses an anchor file instead.

Database updates and external checkpoint writes are not atomic. Checkpoint mismatches fail closed and require investigation and recovery.

## 6. Request and Signing Flow

1. A user authenticates with the application.
2. The document owner uploads a PDF.
3. The application stores the document and records its metadata.
4. The owner configures recipients and signing order.
5. Recipients access their signing links.
6. Signatures and document events are recorded.
7. The application generates the completed PDF and certificate when the workflow completes.

## 7. Deployment Architecture

The project includes a Dockerfile and Docker Compose configuration.

Compose defines:
- Flask/Gunicorn web service.
- PostgreSQL 16.
- Redis 7.

Production additionally requires HTTPS, secure environment variables, Cloudflare R2 configuration, backups and monitoring.

## 8. Scope and Limitations

This is an MVP, not a certified production electronic-signature service.

Email delivery, SMS OTP, Aadhaar eSign integration, webhooks, billing and independent penetration testing are not currently implemented or verified.

Cryptographic PDF signature-field signing is not implemented; visual signatures are used.

Live deployment and external R2 integration must be verified separately.

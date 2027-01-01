# Deployment Guide — SignDesk V7

## 1. Deployment Architecture

The production deployment uses Docker Compose with:

- Flask application served by Gunicorn.
- PostgreSQL 16 for persistent relational data.
- Redis 7 for application support and rate limiting.
- Cloudflare R2 for encrypted document and audit-checkpoint storage.
- AES-256-GCM encryption for stored PDF objects.
- Alembic for database schema migrations.

The web container listens on port 8000 and is bound to localhost by Docker Compose. An HTTPS reverse proxy should handle public traffic.

## 2. Prerequisites

- Docker Engine and Docker Compose plugin.
- A Cloudflare R2 account and bucket.
- A domain name with HTTPS configured through a reverse proxy.
- A secure backup location.

Docker is built in the GitHub Actions CI workflow. A successful CI build does not by itself verify a complete production deployment.

## 3. Environment Configuration

Copy the example environment file:

`cp .env.example .env`

Configure the following variables in `.env`:

| Variable | Purpose |
|---|---|
| SECRET_KEY | Flask application secret |
| PUBLIC_BASE_URL | Public HTTPS application URL |
| TRUST_PROXY | Enable only behind a trusted reverse proxy |
| ADMIN_IDS | Configured administrator identifiers |
| DATA_KEY | Base64-encoded 32-byte encryption key |
| POSTGRES_PASSWORD | PostgreSQL password |
| R2_ACCOUNT_ID | Cloudflare account identifier |
| R2_ACCESS_KEY_ID | R2 access key identifier |
| R2_SECRET_ACCESS_KEY | R2 secret access key |
| R2_BUCKET | R2 bucket name |

Generate a DATA_KEY using:

`python -c "import os,base64;print(base64.b64encode(os.urandom(32)).decode())"`

Use a strong SECRET_KEY of at least 32 characters.

Keep `.env` private. Never commit it to GitHub or include its secrets in documentation.

The Compose configuration supplies DATABASE_URL and REDIS_URL to the web service.

## 4. Start the Application

From the project directory, run:

`docker compose up -d --build`

The web container waits for healthy PostgreSQL and Redis services. It runs:

`alembic upgrade head`

before starting Gunicorn.

Check service status:

`docker compose ps`

Inspect application logs:

`docker compose logs -f web`

## 5. HTTPS and Reverse Proxy

The Compose web port is bound to `127.0.0.1:8000`.

Configure a trusted HTTPS reverse proxy to forward requests to this local address.

Set PUBLIC_BASE_URL to the public HTTPS URL.

Set TRUST_PROXY=1 only when requests arrive through a correctly configured trusted reverse proxy.

Do not expose the application directly to the public internet without HTTPS and appropriate proxy configuration.

## 6. Health Checks

Application endpoints:

- `/health` — liveness check.
- `/ready` — database and configured Redis readiness check.

The readiness endpoint returns HTTP 503 when its dependency checks fail.

Docker Compose also defines health checks for PostgreSQL and Redis.

## 7. Database Migrations

PostgreSQL schema changes are managed with Alembic.

The Compose startup command runs `alembic upgrade head` before starting Gunicorn.

For a manual migration:

`docker compose exec web alembic upgrade head`

Review migration changes and take a database backup before production upgrades.

## 8. Backup Requirements

Back up all components required to recover the application:

1. PostgreSQL database.
2. Cloudflare R2 document objects and audit checkpoints.
3. The DATA_KEY and required deployment configuration.
4. Any additional application data stored in the persistent data volume.

Example PostgreSQL backup:

`docker compose exec -T db pg_dump -U sd -Fc sd > sd.dump`

Protect the backup and encryption key separately. Without the correct DATA_KEY, encrypted objects cannot be decrypted.

R2 backups or replication must be configured and verified separately.

## 9. Recovery

A recovery procedure should:

1. Restore PostgreSQL into the intended database.
2. Restore the corresponding R2 objects and audit checkpoints.
3. Restore the original DATA_KEY and required configuration.
4. Start the Compose services.
5. Check `/health` and `/ready`.
6. Verify document retrieval, decryption and audit integrity.

A successful recovery has not been independently demonstrated by the project checks described here.

## 10. SQLite Development Mode

For local development, install dependencies:

`pip install -r requirements.txt`

Run the application in development mode:

`DEV_MODE=1 python app.py`

SQLite and local filesystem storage are intended for development, not the documented production Compose architecture.

## 11. Operational Limitations

- Production deployment requires valid PostgreSQL, Redis and R2 configuration.
- DNS, HTTPS proxy setup and cloud credentials must be supplied by the operator.
- CI verifies the Docker image build, not a complete live deployment.
- Backup restoration and disaster recovery require separate testing.
- Keep encryption keys and database credentials outside source control.

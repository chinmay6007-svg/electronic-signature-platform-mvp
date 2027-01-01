# Deployment Guide

Local: `pip install -r requirements.txt`, `DEV_MODE=1 python app.py`.
Production: set SECRET_KEY, serve over HTTPS, `gunicorn -w 1 'app:create_app()'`. Docker: `docker build -t esign .` then run with SECRET_KEY and a volume on /app/instance (not yet tested).
Backup: stop the app and copy `instance/` and the anchor file together. Restore by copying them back with the same SECRET_KEY. Restore has not been rehearsed. Monitor `/health`.

## Docker Compose (SQLite, single container)
Copy `.env.example` to `.env`, fill it, then `docker compose up -d --build`. Put an HTTPS reverse proxy in front, for example Caddy: `sign.example.com { reverse_proxy 127.0.0.1:8000 }`. Set TRUST_PROXY=1 only behind that proxy.
PDFs and the database persist in the `data` volume. Backup: `docker compose stop`, `docker compose cp web:/app/instance ./backup`, `docker compose start`.

## Environment variables
SECRET_KEY, DATA_KEY (`python -c "import os,base64;print(base64.b64encode(os.urandom(32)).decode())"`), PUBLIC_BASE_URL, REDIS_URL (set by Compose), TRUST_PROXY, ADMIN_IDS, AUDIT_ANCHOR. DEV_MODE=1 is for local use only.

## V7: PostgreSQL and Redis (replaces the SQLite Compose notes above)
Set SECRET_KEY, DATA_KEY, PUBLIC_BASE_URL and POSTGRES_PASSWORD (URL-safe characters) in `.env`, then `docker compose up -d --build`. Migrations run at start.
Upgrade from SQLite: stop the app, `alembic upgrade head`, then `DATABASE_URL=... python migrate_sqlite.py instance/db.sqlite`. Stored file paths are absolute, so keep the instance folder at the same path.
Backup: `docker compose exec db pg_dump -U sd -Fc sd > sd.dump`, plus a copy of the data volume and DATA_KEY. Restore: `pg_restore -U sd -d <empty database> sd.dump`.

# Deployment Guide

Local: `pip install -r requirements.txt`, `DEV_MODE=1 python app.py`.
Production: set SECRET_KEY, serve over HTTPS, `gunicorn -w 1 'app:create_app()'`. Docker: `docker build -t esign .` then run with SECRET_KEY and a volume on /app/instance (not yet tested).
Backup: stop the app and copy `instance/` and the anchor file together. Restore by copying them back with the same SECRET_KEY. Restore has not been rehearsed. Monitor `/health`.

## Docker Compose (SQLite, single container)
Copy `.env.example` to `.env`, fill it, then `docker compose up -d --build`. Put an HTTPS reverse proxy in front, for example Caddy: `sign.example.com { reverse_proxy 127.0.0.1:8000 }`. Set TRUST_PROXY=1 only behind that proxy.
PDFs and the database persist in the `data` volume. Backup: `docker compose stop`, `docker compose cp web:/app/instance ./backup`, `docker compose start`.

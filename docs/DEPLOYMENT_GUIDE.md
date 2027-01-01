# Deployment Guide

Local: `pip install -r requirements.txt`, `DEV_MODE=1 python app.py`.
Production: set SECRET_KEY, serve over HTTPS, `gunicorn -w 1 'app:create_app()'`. Docker: `docker build -t esign .` then run with SECRET_KEY and a volume on /app/instance (not yet tested).
Backup: stop the app and copy `instance/` and the anchor file together. Restore by copying them back with the same SECRET_KEY. Restore has not been rehearsed. Monitor `/health`.

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py models.py mailer.py alembic.ini migrate_sqlite.py ./
COPY migrations migrations
COPY templates templates
COPY static static
RUN useradd -m app && mkdir instance && chown app instance
USER app
EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request as u;u.urlopen('http://127.0.0.1:8000/health')"
CMD ["gunicorn","-w","1","--threads","4","--graceful-timeout","30","-b","0.0.0.0:8000","app:create_app()"]

# System Architecture

Single Flask application (`app.py`) with one Jinja template, SQLite, and PDF files on local disk (`instance/`). pypdf reads and fills PDFs; reportlab generates templates, signature pages and certificates. Browser users authenticate by session; API clients by bearer key. No external integrations are connected. It is a monolith; SQLite, local files and in-memory rate limits restrict it to one server process.

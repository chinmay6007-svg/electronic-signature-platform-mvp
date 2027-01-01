# Testing Strategy

`python -m pytest -q`, isolated temporary directories. Covers signing flows, roles, isolation, API, rate limit, form filling, audit truncation. Not covered: browsers other than Chromium, load, PostgreSQL, Docker, real integrations.
UAT: owner creates and sends, recipient signs, owner downloads signed PDF and certificate.

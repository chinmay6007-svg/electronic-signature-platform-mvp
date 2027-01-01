# Traceability (V7)
| Requirement | Status |
|---|---|
| PostgreSQL, SQLAlchemy models, Alembic baseline, foreign keys, indexes, constraints | Implemented and verified (14 tests on PostgreSQL 16; queries are SQL text, not ORM) |
| Existing data migration (SQLite to PostgreSQL) | Implemented and verified on a small V6 database; file paths and unencrypted files are not converted |
| Redis required in production, shared rate limit, /ready | Implemented and verified (Redis server, 4 workers) |
| Multi-worker signing (PostgreSQL advisory locks) | Implemented and verified (8 concurrent signers, 3 runs) |
| Database backup and restore | Verified for the database only |
| Docker Compose, Dockerfile, CI | Implemented but not verified |
| Encryption of new PDFs | Implemented and verified by test |
| Key rotation, old-file encryption, field encryption, external audit checkpoints | Not implemented |
| Celery, scheduled reminders | Not implemented |
| Recipient accounts, invitations, suspension, email verification, password reset, full admin | Not implemented |
| Coordinate signature placement | Implemented and verified; signature field detection and rotated pages not implemented |
| Email, SMS OTP, webhooks, OpenAPI, payments, subscriptions, analytics | Not implemented |
| Aadhaar eSign | Not implemented; real use also needs provider approval and credentials |
| Independent penetration test | Blocked: needs an external assessor |

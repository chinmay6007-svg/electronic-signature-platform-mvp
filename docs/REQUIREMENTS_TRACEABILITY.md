# Requirements Traceability — SignDesk V7

This document records implementation status and the scope of verification for the current V7 repository.

| Requirement | Status and verification |
|---|---|
| PostgreSQL, SQLAlchemy models, Alembic baseline, foreign keys, indexes and constraints | Implemented. PostgreSQL 16 tests run in GitHub Actions. Application queries use SQL text in several areas. |
| SQLite to PostgreSQL migration | Implemented and verified on a small V6 database. Existing file paths and unencrypted files are not automatically converted. |
| Redis, shared rate limiting and readiness | Implemented. Production Redis configuration requires environment verification. |
| Multi-worker signing coordination | PostgreSQL advisory locks implemented. Recorded verification: 8 concurrent signers across 3 runs. |
| Database backup and restore | Database only; this does not verify complete R2 object or encryption-key recovery. |
| Dockerfile and GitHub Actions CI | CI verifies compilation, SQLite tests, PostgreSQL tests and Docker image build. |
| Docker Compose production stack | Configuration implemented; full production deployment not independently verified. |
| Encryption of new PDFs | AES-256-GCM implemented and covered by automated tests. |
| Cloudflare R2 storage | Integration implemented; live production credentials, access policies and recovery require verification. |
| External audit checkpoints | R2 checkpoint support implemented. Database and checkpoint writes are separate, non-atomic operations. Integrity mismatches fail closed. |
| Key rotation, automatic encryption of old files and field-level encryption | Not implemented as automated capabilities. |
| Scheduled reminders | CLI and Compose scheduler; needs SMTP, not verified live. |
| Recipient accounts, invitations, suspension, email verification, password reset and full administration | Not implemented as a complete account-management feature set. |
| Coordinate-based signature placement | Implemented. Automatic field detection and rotated-page handling are not implemented. |
| Webhooks | Implemented: endpoint management, encrypted secrets, event queueing, HMAC-SHA256 signatures, HTTPS delivery, retry handling and delivery leases. Automated tests cover management, queueing, private-IP rejection and successful delivery. Queue insertion is not atomic with audit logging; delivery is at-least-once. |
| OpenAPI specification | Implemented in `docs/openapi.yaml`; API coverage remains a REST API subset. |
| Email and SMS OTP delivery | Not implemented with verified production providers. |
| Aadhaar eSign | Not implemented; requires an approved provider and credentials for real use. |
| Payments, subscriptions and analytics | Not implemented as complete features. |
| Independent penetration testing | Not completed; requires an external security assessor. |

## Verification Notes

- GitHub Actions verifies SQLite, PostgreSQL and Docker image builds.
- A successful image build does not prove a live deployment.
- Automated tests do not replace production acceptance testing or independent security assessment.
- R2 integration, key management, backup restoration and disaster recovery require production-environment testing.

## Status Definitions

- **Implemented:** corresponding code or configuration exists.
- **Verified:** a test or recorded check covers the stated scope.
- **Not implemented:** the capability is not available as a completed feature.
- **Not completed:** external validation or deployment remains outstanding.

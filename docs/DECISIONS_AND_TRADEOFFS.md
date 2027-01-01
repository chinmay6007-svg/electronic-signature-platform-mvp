# Engineering Decisions and Trade-offs — V7

## 1. Flask Application

**Decision:** Use Flask as the backend framework.

**Reason:** Flask provides a lightweight application structure suitable for the MVP and supports integration with the required infrastructure.

**Trade-off:** The application remains a single Flask codebase rather than a distributed microservice architecture.

## 2. Database Architecture

**Decision:** Use SQLAlchemy with SQLite for local development and PostgreSQL for production.

**Reason:** SQLite simplifies local setup, while PostgreSQL provides stronger production database capabilities and multi-worker coordination.

**Trade-off:** Production schema changes require Alembic migrations. SQLite and PostgreSQL behavior can differ.

## 3. Redis

**Decision:** Use Redis for rate-limiting support and production readiness checks.

**Reason:** Redis provides shared infrastructure for application workers.

**Trade-off:** Production requires a separately configured Redis service.

## 4. Object Storage and Encryption

**Decision:** Use Cloudflare R2 for production object storage and AES-256-GCM encryption for newly stored PDF objects.

**Reason:** Encryption protects stored PDF object contents, while R2 provides external object storage.

**Trade-off:** Production requires valid R2 credentials and secure management of the encryption key. Existing objects are not automatically encrypted by this implementation.

## 5. Audit Integrity

**Decision:** Use an HMAC-SHA256 hash chain with PostgreSQL advisory locks and external checkpoint support.

**Reason:** This helps detect changes or inconsistencies in the audit history and coordinates concurrent operations.

**Trade-off:** Database and checkpoint writes are separate operations, not an atomic transaction. A mismatch causes verification to fail closed. Recovery procedures require further operational validation.

## 6. Signing Workflow

**Decision:** Support sequential and parallel recipient signing through signing links.

**Reason:** This provides practical recipient workflows without requiring every recipient to maintain a full account.

**Trade-off:** Email delivery is mocked. Signing links are displayed for manual sharing.

## 7. Signature Placement

**Decision:** Support coordinate-based signature placement and typed or drawn signatures.

**Reason:** Explicit placement allows recipients to sign at configured document locations.

**Trade-off:** Automatic detection of PDF signature fields and advanced rotated-page placement are not implemented. Visual signatures are not certificate-backed cryptographic digital signatures.

## 8. Deployment

**Decision:** Provide Docker and Docker Compose configuration for the application and supporting services.

**Reason:** Containerization gives a consistent deployment structure.

**Trade-off:** CI verifies the Docker image build, but a complete live production deployment has not been verified.

## 9. Testing

**Decision:** Use pytest and GitHub Actions for automated verification.

**Reason:** Automated tests cover important application behavior and database configurations.

**Trade-off:** Passing automated tests does not establish production readiness, load capacity, browser compatibility or independent security certification.

## 10. Scope

The project prioritizes core electronic-signature MVP functionality. Full recipient account administration, email and SMS delivery, Aadhaar eSign integration, webhooks, billing and scheduled background jobs remain outside the implemented scope.

# Assumptions and Dependencies — V7

## 1. Project Assumptions

- The application supports organization-scoped document workflows.
- Users operate within an organization and have assigned roles.
- Recipients can sign through links without requiring full recipient accounts.
- Typed signatures use the supported text input and font rendering.
- Signature placement uses configured document coordinates.
- PDF files are expected to be readable and supported by the PDF processing library.

## 2. Runtime Dependencies

- Python 3.
- Flask for application routing and request handling.
- SQLAlchemy for database access.
- Alembic for PostgreSQL schema migrations.
- pypdf and ReportLab for PDF processing and generation.
- Gunicorn for production application serving.
- pytest for automated testing.

## 3. Infrastructure Dependencies

Production configuration requires:

- PostgreSQL database.
- Redis service.
- Cloudflare R2 account, bucket and access credentials.
- A securely generated 32-byte AES-GCM data key.
- Flask secret key.
- HTTPS-enabled public application URL.
- Docker and Docker Compose for the documented container deployment.

SQLite and local filesystem storage are available for development.

## 4. External Services and Future Integrations

The following are not currently implemented as complete integrations:

- SMTP or transactional email delivery.
- SMS gateway and OTP delivery.
- Aadhaar eSign provider onboarding and integration.
- Payment processing.
- External webhook consumers.
- Scheduled background job infrastructure.

These services would require provider credentials, configuration, integration work and appropriate testing.

## 5. Operational Assumptions

- Production secrets are supplied through secure environment configuration.
- The AES-GCM encryption key is backed up securely and access is restricted.
- PostgreSQL and R2 data are included in backup and recovery procedures.
- Production deployment uses HTTPS and a correctly configured reverse proxy.
- Database migrations are applied before application workers start.

## 6. Known Constraints

- Full production deployment has not been verified.
- Live R2 integration and disaster recovery require operational validation.
- Email delivery is mocked; signing links are displayed for manual sharing.
- Existing stored files are not automatically encrypted by the new-object encryption implementation.
- Independent penetration testing and security certification have not been completed.

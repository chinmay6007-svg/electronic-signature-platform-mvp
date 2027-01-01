# Security Design — V7

## 1. Overview

SignDesk uses multiple application-level security controls to protect user accounts, documents, signing workflows and audit records.

## 2. Authentication and Authorization

- Passwords are stored as password hashes, not plaintext.
- CSRF protection is used for web form submissions.
- Organization-scoped queries help separate customer data.
- Owner and viewer roles control application permissions.
- API keys are stored as hashes.
- Signing tokens are hashed and designed for single-use access.

## 3. Document Security

- PDF uploads are subject to a 5 MB size limit.
- Document storage supports local filesystem storage during development.
- Production configuration requires Cloudflare R2.
- Stored PDF objects use AES-256-GCM encryption.
- Encryption uses a random nonce and the object filename as associated data.
- Production requires a 32-byte DATA_KEY.

## 4. Audit Integrity

- Document events are stored in the audit database table.
- HMAC-SHA256 hashes link audit events into an integrity chain.
- PostgreSQL advisory locks serialize audit updates across workers.
- R2 stores external audit checkpoints in production.
- Local development uses an anchor file.
- Checkpoint mismatches cause integrity verification to fail closed.

Database audit writes and external checkpoint writes are separate operations, not an atomic transaction. A failure between these operations can cause a checkpoint mismatch and requires investigation and recovery.

External checkpoints should not be assumed to be immutable or independently tamper-proof.

## 5. Application and Infrastructure Security

- Redis supports shared rate-limiting infrastructure.
- Production configuration requires HTTPS.
- Secure session-cookie settings are configured.
- Security response headers and Content Security Policy are applied.
- Docker runs the application as a non-root user.

## 6. Key Management

- DATA_KEY must be stored securely outside source control.
- Encryption keys must be backed up separately.
- Losing the encryption key can make stored documents unrecoverable.
- Key rotation and recovery procedures require operational planning.

## 7. Known Limitations

- Email verification and SMS OTP are not implemented.
- Aadhaar eSign integration is not implemented.
- Independent penetration testing has not been verified.
- Previously stored unencrypted files are not automatically encrypted by the new storage implementation.
- Database contents, including signature images, are not encrypted by the PDF object encryption layer.
- Audit checkpoints and database updates are not atomic.
- Live production deployment and external R2 security configuration require separate verification.

## 8. Security Scope

SignDesk is an MVP and has not been independently certified as a production electronic-signature service. Production use requires security review, monitoring, backups and documented incident-recovery procedures.

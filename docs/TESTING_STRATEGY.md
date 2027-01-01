# Testing Strategy — SignDesk V7

## 1. Overview

SignDesk uses automated application tests and GitHub Actions continuous integration to verify important application behavior.

The test suite uses pytest.

## 2. Local Test Execution

Install project dependencies:

`pip install -r requirements.txt`

Run the test suite:

`python -m pytest -q`

The tests use isolated temporary directories where applicable.

## 3. Automated Test Coverage

The automated test suite covers:

- Document creation and signing workflows.
- User roles and access controls.
- Organization-level data isolation.
- REST API behavior.
- Rate limiting.
- Document form filling.
- Audit log integrity and truncation detection.

## 4. Continuous Integration

GitHub Actions runs the following checks:

1. Installs Python dependencies.
2. Compiles application and test modules.
3. Runs pytest using SQLite.
4. Runs pytest using PostgreSQL.
5. Builds the Docker image.

The CI workflow uses PostgreSQL 16.

The latest recorded CI run passed both database test suites and the Docker image build.

A successful Docker build does not establish that a complete production deployment works.

## 5. Database Testing

SQLite tests verify the local development database configuration.

PostgreSQL tests verify application behavior against the production database engine.

Alembic migrations are used to manage the PostgreSQL schema.

## 6. Manual Acceptance Testing

The following user acceptance workflow should be checked manually:

1. An owner creates a document.
2. The owner uploads a PDF.
3. The owner adds recipients and sends the document.
4. A recipient opens the signing link and signs.
5. The owner downloads the signed PDF.
6. The owner downloads the completion certificate.
7. The document status and audit records are reviewed.

This workflow is an acceptance-testing checklist, not a claim that every step has been independently verified in production.

## 7. Areas Requiring Additional Testing

The following areas are not established by the current automated CI checks:

- Browser compatibility beyond the tested environment.
- Performance and load testing.
- Full production deployment.
- Live Cloudflare R2 integration and recovery.
- External email or SMS integrations.
- Disaster recovery and backup restoration.
- Independent penetration testing.

## 8. Test Quality and Limitations

Automated tests and CI reduce regression risk but do not guarantee the absence of defects.

Production credentials, infrastructure, external services and deployment configuration require separate verification.

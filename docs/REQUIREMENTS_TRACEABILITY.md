| Requirement area | Status | Evidence |
|---|---|---|
| Sequential and parallel signing | Done | test_sequential, test_parallel |
| Typed and drawn signatures | Done | test_decline_partial_drawn |
| Coordinate placement | Partial | test_placement |
| Encryption of stored PDFs | Partial (see SECURITY_DESIGN) | test_encrypted_storage |
| Strict CSP | Done | Chromium run, 0 violations |
| Redis rate limiting | Tested with fakeredis only | test_shared_rate_limit |
| Roles | Partial (no recipient accounts) | test_roles_and_admin |
| REST API | Partial | test_api |
| Audit | Partial (local anchor) | test_audit_truncation |
| PostgreSQL, Celery, email, SMS, reminders, eSign, webhooks, OpenAPI, billing, analytics | Not done | none |

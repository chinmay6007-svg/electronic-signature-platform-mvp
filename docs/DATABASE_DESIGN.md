# Database Design — V7

## 1. Overview

SignDesk uses SQLAlchemy models to define its relational database structure.

- Production database: PostgreSQL.
- Local development database: SQLite.
- Schema migrations: Alembic.
- Model definitions: `models.py`.
- Total principal tables: Seven.

## 2. Database Tables

| Table | Purpose |
|---|---|
| orgs | Stores organization records. |
| users | Stores user email, password hash, organization and role. |
| api_keys | Stores organization API key hashes, prefixes and revocation status. |
| docs | Stores document metadata, storage path, hash, mode and status. |
| recipients | Stores document recipients, signing tokens and signature data. |
| placements | Stores signature placement coordinates for recipients. |
| audit | Stores document events and audit-chain integrity information. |

## 3. Relationships

```mermaid
erDiagram
    orgs ||--o{ users : contains
    orgs ||--o{ api_keys : owns
    orgs ||--o{ docs : owns
    docs ||--o{ recipients : has
    recipients ||--o| placements : has
    docs ||--o{ audit : records
    orgs ||--o{ audit : records
## 4. Primary and Foreign Keys

- Every principal table uses an integer primary key, except `placements`.
- `placements.recipient_id` is both its primary key and a foreign key to `recipients.id`.
- Most foreign keys use `ON DELETE RESTRICT`.
- The placement-to-recipient relationship uses `ON DELETE CASCADE`.
- Foreign-key columns are indexed where defined by the model helper.

## 5. Important Constraints

- User email addresses are unique and required.
- API key hashes are unique and required.
- User roles are restricted to `owner` and `viewer`.
- Document status is restricted to `draft`, `pending`, `partially_signed`, `completed`, `declined`, `expired` and `cancelled`.
- Organization names are required.
- API keys and document records require an organization.

## 6. Audit Data

The audit table stores organization and document references, actor, event, timestamp, document hash, previous hash and current integrity hash.

The application uses HMAC-SHA256 to verify audit-chain integrity.

## 7. Migration Strategy

Alembic manages PostgreSQL schema creation and upgrades.

SQLite is used for local development and testing. Existing SQLite databases from earlier versions should be migrated or recreated using the appropriate procedure.

## 8. Design Considerations

- Organization IDs support organization-scoped data ownership.
- API key hashes are stored instead of plaintext API keys.
- Recipient signing tokens are indexed.
- Signature placement data is stored separately from recipient records.
- Foreign-key restrictions help prevent accidental deletion of referenced records.

## 9. Limitations

- SQLAlchemy ORM relationships are not defined; application queries use SQL.
- Application-level authorization must enforce organization boundaries.
- Production operations require database backups and migration procedures.

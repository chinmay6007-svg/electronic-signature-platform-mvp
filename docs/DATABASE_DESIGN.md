# Database Design
PostgreSQL in production, SQLite for local development. Defined in `models.py`; Alembic owns the PostgreSQL schema.
```mermaid
erDiagram
 orgs ||--o{ users : has
 orgs ||--o{ docs : owns
 orgs ||--o{ api_keys : has
 docs ||--o{ recipients : has
 recipients ||--o| placements : has
 docs ||--o{ audit : records
```
Deletes are restricted, except placements, which cascade. Unique: user email, API key hash. Check constraints: user role, document status.
Removed members have a null org_id. SQLite databases created by earlier versions should be migrated, not reused.

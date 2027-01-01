# Database Design

SQLite, schema created at startup. No migrations, declared foreign keys or secondary indexes yet.
```mermaid
erDiagram
 orgs ||--o{ users : has
 orgs ||--o{ docs : owns
 orgs ||--o{ api_keys : has
 docs ||--o{ recipients : has
 docs ||--o{ audit : records
```
Columns are defined in `SCHEMA` in `app.py`. No retention policy: data is kept until removed manually.

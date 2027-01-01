# Architecture Diagrams — V7

## 1. High-Level System Architecture

```mermaid
flowchart TB
    U[User / Recipient] --> APP[Flask Application]
    APP --> UI[Jinja2 Interface]
    APP --> API[REST API]
    APP --> DB[(PostgreSQL)]
    APP --> REDIS[(Redis)]
    APP --> ENC[AES-256-GCM Encryption]
    ENC --> R2[(Cloudflare R2)]
    APP --> AUDIT[Audit Integrity Layer]
    AUDIT --> DB
    AUDIT --> R2

```

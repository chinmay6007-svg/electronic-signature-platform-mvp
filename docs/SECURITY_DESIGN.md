# Security Design

Controls: hashed passwords, CSRF tokens, organization-scoped queries, owner/viewer checks, hashed single-use signing tokens and API keys, 5 MB PDF limit.
Audit: HMAC chain plus an append-only anchor file, which detects edits and truncation. Someone who can alter both database and anchor file can still roll both back; put AUDIT_ANCHOR on separately protected storage. Documents with no anchor entry are only chain-checked.
Gaps: no email verification or OTP, in-memory rate limit, files not encrypted at rest, no penetration test.

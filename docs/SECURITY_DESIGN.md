# Security Design

Controls: hashed passwords, CSRF tokens, organization-scoped queries, owner/viewer checks, hashed single-use signing tokens and API keys, 5 MB PDF limit.
Audit: HMAC chain plus an append-only anchor file, which detects edits and truncation. Someone who can alter both database and anchor file can still roll both back; put AUDIT_ANCHOR on separately protected storage. Documents with no anchor entry are only chain-checked.
Gaps: no email verification or OTP, rate limit is per process unless REDIS_URL is set, no penetration test.

## Encryption at rest
With DATA_KEY set, new PDFs (original, signed, certificate) use AES-256-GCM with a random nonce and the filename as associated data. Not covered: database contents including signature images, files written earlier, and key rotation. Losing DATA_KEY loses the documents; back it up separately.
Scripts and styles are static files; the CSP allows no inline code.

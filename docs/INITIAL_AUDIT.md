# Initial audit
Baseline: 10 tests passed.

Found and fixed: signing links built from the request Host header; no host validation or security headers; weak production secrets accepted; concurrent signing could complete a document twice; container ran as root; README said form filling was missing.

Found and open: no migrations, foreign keys or indexes; schema created at startup; no account suspension or invitations; rate limit is per process; no email verification; signing lock works for one process only.

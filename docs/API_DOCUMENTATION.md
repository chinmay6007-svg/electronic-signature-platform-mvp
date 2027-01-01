# Api Documentation

Auth: `Authorization: Bearer sk_...` (create or revoke on the dashboard). Errors: `{"error": "..."}` with 400, 401, 404, 409 or 429.

| Method | Path | Body |
|---|---|---|
| GET | /api/v1/documents?page=1 | |
| POST | /api/v1/documents | multipart: title, pdf |
| GET | /api/v1/documents/{id} | |
| POST | /api/v1/documents/{id}/send | {"mode":"parallel","recipients":[{"name":"A","email":"a@x.com"}]} |
| POST | /api/v1/documents/{id}/cancel | |

Example response: `{"data":{"id":1,"title":"A","status":"draft","mode":"sequential","sha":"..."}}`
No OpenAPI file or webhooks yet.

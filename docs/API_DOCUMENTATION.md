# API Documentation — SignDesk V7

## 1. Overview

SignDesk provides REST API endpoints for uploading, listing, retrieving, sending, and cancelling electronic-signature documents.

Base path: `/api/v1`

Authentication: Bearer API key.

Example:
`Authorization: Bearer sk_...`

Errors are returned as JSON with an error message.

## 2. Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/documents?page=1` | List documents |
| POST | `/api/v1/documents` | Upload a PDF document |
| GET | `/api/v1/documents/{id}` | Retrieve document details |
| POST | `/api/v1/documents/{id}/send` | Send document for signing |
| POST | `/api/v1/documents/{id}/cancel` | Cancel a document |

## 3. List Documents

**GET** `/api/v1/documents?page=1`

Returns documents belonging to the authenticated organization.

- Page numbers start at 1.
- Each page contains up to 20 documents.

Example response:

`{"data":[...],"page":1}`

## 4. Upload a Document

**POST** `/api/v1/documents`

Content type: `multipart/form-data`

| Field | Description |
|---|---|
| title | Required; maximum 100 characters |
| pdf | Required readable, unencrypted PDF file |

The PDF must contain at least one page.

New documents use sequential signing mode. Successful uploads return HTTP 201.

## 5. Retrieve Document Details

**GET** `/api/v1/documents/{id}`

Returns document information and recipients, including names, email addresses, statuses, and signing positions.

The document must belong to the authenticated organization.

## 6. Send a Document for Signing

**POST** `/api/v1/documents/{id}/send`

Content type: `application/json`

Example request:

`{"mode":"sequential","recipients":[{"name":"A","email":"a@example.com"},{"name":"B","email":"b@example.com"}]}`

Supported modes:

- `sequential`: recipients sign in order.
- `parallel`: recipients can sign independently.

Requirements:

- The document must be in draft status.
- Between 1 and 20 recipients are required.
- Each recipient must have a non-empty name and an email containing `@`.

Successful responses contain signing links.

## 7. Cancel a Document

**POST** `/api/v1/documents/{id}/cancel`

Documents can be cancelled when their status is `draft`, `pending`, `partially_signed`, or `expired`.

Cancellation invalidates recipient signing tokens.

Example response:

`{"data":{"id":1,"status":"cancelled"}}`

A document that cannot be cancelled returns HTTP 409.

## 8. Error Handling

Common HTTP error codes:

| Code | Meaning |
|---|---|
| 400 | Invalid request or PDF |
| 401 | Authentication required or invalid |
| 404 | Document not found |
| 409 | Invalid document state or conflict |
| 429 | Rate limit exceeded |
| 503 | Readiness check unavailable |

## 9. Health and Readiness

These endpoints are outside the `/api/v1` prefix.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Liveness check |
| GET | `/ready` | Database and configured Redis readiness check |

The readiness endpoint returns HTTP 503 when its dependency checks fail.

## 10. Current Scope

- No OpenAPI specification is currently included.
- Webhooks are not implemented.
- Email and SMS delivery integrations are not included in the verified API scope.

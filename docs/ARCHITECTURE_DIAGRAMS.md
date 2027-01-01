# Architecture Diagrams

```mermaid
flowchart LR
 Browser-->Flask
 APIClient-->Flask
 Flask-->SQLite
 Flask-->Files[PDF files]
 Flask-->Anchor[anchors.log]
```
```mermaid
sequenceDiagram
 Owner->>App: create request
 App-->>Owner: signing link
 Owner->>Recipient: shares link manually
 Recipient->>App: open, then sign or decline
 App->>App: audit; certificate when all signed
```
API flow: client -> bearer key check -> organization-scoped query -> JSON.
Webhooks and Aadhaar eSign: not implemented, so there is no flow to draw.

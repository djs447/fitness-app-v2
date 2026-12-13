---
description: Security practices for the SPA
paths:
  - "frontend/**"
---

## Security

- The SPA stores no auth tokens: no tokens in localStorage, sessionStorage or JavaScript memory. Auth is Django's session cookie on one origin (ADR-0001).
- Send cookies with every request, and send the `X-CSRFToken` header on every unsafe method (POST, PUT, PATCH, DELETE).
- Hiding a control is a convenience only. The server decides access (NFR-SEC-005); never rely on the frontend to protect data.
- Render user-written text (Comments, descriptions, bios, titles) as text, never as HTML. Do not use `dangerouslySetInnerHTML` on user content.

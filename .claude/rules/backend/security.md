---
description: Prevent exposing any secrets and unsafe handling of output
---

# Security and Output

- Never expose any secret values that come from a `.env` file, any tokens, API keys, public/private keys, credentials, etc.
- When outputting the results of a command, remove any data that is sensitive and keep only the important and relevant lines
- Never take any shortcuts that are insecure and would bypass security controls
- Never commit any secrets, tokens, keys, etc.
## Project rules

- Every API endpoint enforces authentication and the Visibility and Block rules on the server, never only in the frontend (NFR-SEC-005)
- Original .FIT files are stored outside any publicly served path and returned only through an authenticated view that checks ownership (NFR-SEC-006)

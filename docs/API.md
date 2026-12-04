# Versioned REST API

The OpenAPI contract is available at /api/openapi.json and interactive documentation at /api/docs. Public clients can read instruments and health. Data routes require the session cookie. Browser mutations use the configured same-origin Origin header. Send the same header on local CLI mutations and retain the session cookie.

| Method | Route under /api/v1 | Behavior |
| --- | --- | --- |
| GET | /health | Database connectivity and available instrument count |
| GET | /instruments, /instruments/{name}/{version} | Registry and ordered public item wording |
| POST | /session | Create or reuse a browser guest session |
| POST | /account, /session/login | Create or authenticate a username/password account |
| GET, DELETE | /profile | Account/features, or erase the private workspace |
| DELETE | /session | Revoke the authenticated account session |
| POST, GET | /assessments | Create with UUID idempotency key, or list up to 50 owned items |
| GET, DELETE | /assessments/{id} | Read private assessment state, or delete it |
| PUT | /assessments/{id}/answers | Save unique rated items using the current revision |
| POST | /assessments/{id}/finalize | Require all items and return an immutable result |
| GET | /assessments/{id}/result, /export, /pdf | Retrieve snapshot or download private exports |
| GET, POST, DELETE | /assessments/{id}/ai | Read, request with consent, or delete a local narrative |
| POST | /assessments/{id}/research, /research/withdraw | Opt-in contribution or withdrawal code deletion |

An identical answer replay succeeds even if the revision advanced. A conflicting revision returns HTTP 409, prompting a reload. Finalize is idempotent and returns the originally stored snapshot. The normalized score has a 0–100 scale range. A response contains explicit nulls for unavailable standardized scores, measurement uncertainty, and population percentiles. PDF exports are in English.

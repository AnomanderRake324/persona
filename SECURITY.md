# Security and privacy
PERSONA is for self-reflection and research review. The default Compose topology exposes the web application only on loopback.

| Threat | Implemented controls and residual exposure |
| --- | --- |
| Session theft and fixation | Random 256-bit tokens, hash-only database storage, HttpOnly, SameSite Strict and rotation on account authentication. Remote HTTPS settings enforce Secure and a host-prefixed cookie. Session lifetime is 30 days. |
| Login abuse | Argon2id, constant-work checks for unknown users, per-source login limits. Per-worker limits require distributed enforcement at ingress for public workloads. Password recovery and MFA are absent. |
| Cross-user access | Owner predicate on every assessment lookup, including export, historical AI, contributions and deletion. Backend integration tests use independent clients. |
| CSRF and CORS | Exact Origin is required for mutations. No cross-origin API access is advertised. Browser clients use a same-origin reverse proxy. |
| SQL injection and state races | SQLAlchemy parameters, row locks on PostgreSQL, revision checks, bounded SQLite write serialization and constraints. A migration protects finalized result fields. |
| XSS | React renders item text and AI narrative as text. CSP denies third-party script connections and framing. Production HTML uses a fresh script nonce, denies framing and restricts outbound connections to the application origin. |
| External traffic and prompt injection | DeepSeek is consent-gated with official HTTPS only, no redirects, no free text, fixed intent templates, bounded output, schema and evidence validation. Persistent per-owner and global spending reservations bound authorized requests. Residual provider text quality requires review. |
| Abuse and resource exhaustion | Streaming request size cap, bounded pagination, constrained writes, pool and timeouts, and bounded in-process counters. Configure request deadlines, body read limits and shared rate limits at ingress. |
| Sensitive data | HTTP responses prohibit caching. The event logger records method, status and duration. Start Uvicorn with access logs disabled. Use encrypted database volumes and backups with operational access controls. |
| Retention and deletion | User deletion cascades to sessions, responses and AI reports. Run the retention CLI according to policy. Separate research withdrawal works by private code. Set infrastructure backups to expire and replay deletions after restore. |
| Dependencies and secrets | Locked dependencies, CI audit and secret scan, environment-only credentials. The machine-readable audit and SBOM files are in security/reports. Use a secret manager for deployment. |

Use HTTPS for any remote origin. Enable encrypted storage for PostgreSQL and restricted network access. Use TLS verification for a remote database connection. Configure a dedicated migrator role and a least-privileged runtime role. PostgreSQL passwords with URL-reserved characters require percent-encoding in DATABASE_URL or a separately configured URL.

See docs/DEPLOYMENT-V02.md for readiness, edge controls and backup recovery. See docs/RELEASE-GATES.md for outstanding production verification.

Report suspected security problems privately to the operator of your deployment. Include relevant versions and observable behavior. Omit private responses, credentials and session values.

## Private vulnerability reports

Use [GitHub private vulnerability reporting](https://github.com/Smrbruh/persona/security/advisories/new) for repository vulnerabilities. Include the affected release or commit, reproducible steps using synthetic data, and the observed impact. For operational incidents in a deployment you use, contact its operator privately.

# Release verification
Date 2026-12-04. Local Windows x64 workstation, Intel N100, Node 24 and Python 3.11.9. PostgreSQL 18 was exercised in an isolated local cluster. SQLite was exercised through API and browser runs. The application was built and served locally. GitHub Actions is configured for the repository, and the local checks listed here were run on this workstation.

## Automated tests
- Pytest passed 34 tests with PostgreSQL enabled. This included migrations, cross-user isolation, account and guest sessions, optimistic revisions, exports, API shape, adversarial input rejection, quality and reliability reference checks, Hypothesis invariants, AI mocks, research withdrawal and the GRM/CAT research checks.
- Vitest passed two tests covering locale completeness and progress calculation. TypeScript strict checking, ESLint, Ruff lint and formatting, mypy, and the Next.js production build passed.
- Playwright passed six Chromium tests across desktop and Pixel 7 emulation. The desktop assessment test answered all 120 items through browser controls. The mobile test seeded intermediate answers through the same API and exercised save, resume, finalization, and offline recovery. Both ran PDF/JSON downloads, theme and language changes, keyboard focus, and an account lifecycle. Targeted axe checks found zero WCAG 2.0/2.1 A/AA violations on the sampled home and detailed report views.
- Both pages of the downloaded English PDF layout were rendered and visually checked with synthetic answers.
- The standalone Next.js bundle served the landing page, CSS, and proxied FastAPI health route with HTTP 200. Compose configuration validation passed. Docker Desktop was stopped and container execution remains unverified. The Docker Desktop startup probe was blocked by host execution policy.

## Performance
The backend benchmark used a local, in-process FastAPI TestClient and disposable PostgreSQL database. Database times include application overhead. Browser timings came from the production build on loopback with five fresh Chromium contexts per viewport and no throttling.

| Measurement | Observed |
| --- | ---: |
| Deterministic IPIP-NEO-120 scoring p50 / p95, 80 samples | 0.290 / 0.332 ms |
| PostgreSQL-backed result read p50 / p95, 80 requests | 15.133 / 16.869 ms |
| PostgreSQL-backed history read p50 / p95, 80 requests | 15.652 / 18.253 ms |
| Result/history read SQL statements | 2 SELECTs each |
| Concurrent 120-item lifecycle throughput, 4 workers and 15 completed lifecycles | 9.799/s |
| Concurrent lifecycle p50 / p95 | 333.454 / 529.289 ms |
| Peak traced Python allocations for five sequential lifecycles | 567,484 bytes |
| Desktop/mobile median largest contentful paint | 188 / 168 ms |
| Desktop/mobile median instrument list visible | 594 / 502 ms |

See the raw records in research/results. The Python allocation figure covers traced allocations during the measured section. Whole-process memory and across-network production latency would require separate measurement. No real DeepSeek request or spending occurred. Mock usage and configured cost calculation passed.

## Security checks
npm audit, pip-audit over the locked Python groups, and Gitleaks reported no findings in their respective checks. The security review covers authorization, sessions, CSRF, output encoding, provider egress, data deletion and resource bounds. Before public operation, verify TLS and encrypted storage in the deployment, a least-privilege database role, shared rate limits, retention and backup deletion. The current Next.js CSP allows inline scripts. See SECURITY.md.

## Synthetic research
Seed 718 and an independent normal latent-trait generator produced data for 1,600 synthetic recovery cases. The eight-item GRM fit converged in 22 iterations with zero failed item optimizer steps. Discrimination RMSE was 0.1422 and threshold RMSE was 0.0767.

For 150 synthetic CAT cases, average test length was 30.37 items and every case covered all 30 facets. Precision stopped 149 cases and the 60-item cap stopped one. Latent RMSE was 0.3840 for CAT, 0.4475 for length-matched fixed sequences, and 0.2426 for the full 120-item fixed sequence. This reflects the chosen simulation and pool. These values do not establish empirical CAT accuracy.

## Archival research
A fixed range from Johnson's original IPIP-NEO-120 data yielded 7,843 complete physical records and 6,123 adult records after the documented age filter. Of these, 4,312 were complete across the four exactly mapped domains. The analysis excluded Openness because of a wording variant. Cohort alpha was 0.898 for Conscientiousness, 0.892 for Extraversion, 0.849 for Agreeableness and 0.901 for Neuroticism. A separate Conscientiousness GRM fit on 5,428 domain-complete adult records converged in 46 iterations with zero failed item optimizer steps. The selected archive prefix is a convenience subset. The product has no empirical norms, individual error bounds, production IRT or adaptive mode. See [the author data record](https://osf.io/wxvth/) and [the supplementary archive](https://doi.org/10.23668/psycharchives.2448).

## Release scope
The fixed-form workflow is ready for local review. Operational deployment evidence, a live provider test, native-speaker item adaptation, and confirmatory validity and adaptive validation remain open.

# PERSONA v0.2 verification
Baseline is the local repository at c569cd1. The fixed-form bank, assessment record and scoring API remain the starting point for this upgrade.

## P16 independent review
- Original manifests are checked byte-for-byte. The archival import verifies the authored workbook and codebook hashes and retains the unmatched position.
- Reviewed key reversal, domain and facet range normalization, and missing-data rejection. The existing scoring properties and both form sizes are exercised by the Python suite and browser flow.
- Reviewed alpha, congeneric omega, item-rest correlation and Spearman–Brown assumptions. These are cohort estimators.
- Reviewed the cumulative logistic thresholds, category differencing, score derivative, expected Fisher information and standard-normal posterior. A finite-difference test exercises item information independently.
- CAT restoration now rejects non-finite trace entries and distinguishes reaching precision on the last possible item from exhausting the length limit.
- Reviewed object ownership, optimistic revisions, immutable finalized results, session rotation, request origin validation, research withdrawal and the optional provider boundary. Provider redirects and environment proxies remain disabled.

See PROGRESS.md for runs and remaining release gates.

## Archival and simulation results

All five scoped GRMs converged on their calibration partitions. Complete held-out response diagnostics, thresholds, information and convergence are stored by domain. The original operational assessment still uses all 120 or 300 published items.

| Domain | Exact-mapped items | Held-out coefficient alpha |
| --- | ---: | ---: |
| Openness sensitivity | 23 | 0.817 |
| Conscientiousness | 24 | 0.899 |
| Extraversion | 24 | 0.890 |
| Agreeableness | 24 | 0.858 |
| Neuroticism | 24 | 0.897 |

Maximum unadjusted held-out Q3 correlations ranged from approximately 0.56 to 0.81 across domains. High local dependence warrants follow-up. The original Johnson archive and author workbook are cited in [the research methods](RESEARCH-V02.md). Further comparison used 119 common items from a separate form administration. Case-level data stay outside the repository.

| Strategy | Synthetic RMSE | Synthetic mean length | Archival replay RMSE | Archival replay mean length |
| --- | ---: | ---: | ---: | ---: |
| Full fixed | 0.245 | 120.00 | 0.000 by definition | 119.00 |
| Random | 0.410 | 40.00 | 0.382 | 40.00 |
| Stratified | 0.399 | 40.00 | 0.367 | 40.00 |
| Optimized fixed | 0.334 | 40.00 | 0.272 | 40.00 |
| Fisher information CAT | 0.385 | 30.05 | 0.306 | 33.04 |
| Expected posterior information CAT | 0.382 | 30.05 | 0.304 | 33.11 |
| Existing PERSONA CAT | 0.381 | 30.04 | 0.305 | 33.09 |

There were 20 primary seeds with 12 paired cases per seed for each provenance. Synthetic RMSE uses generating traits. Archival RMSE measures agreement with a full-bank EAP that shares items with the shorter methods. The three archival CAT strategies reached the precision target in 237 of 240 replays and reached maximum length three times each. Coverage, MAE, bias, content, individual item exposure and test-length counts are in the [adaptive artifacts](../research/results/v02).

The independent-facet, five independent factor, and correlated-domain approximations had held-out negative log likelihoods of 42.584, 39.144 and 38.783 per record. All used observed facet averages. The five-component GMM had held-out mean log likelihood -4.599 versus -4.655 for the continuous comparator. Median bootstrap ARI was 0.627 and 61.0% of primary held-out rows were ambiguous. On the second archival administration, GMM agreement with a local fit was ARI 0.335. The application keeps profiles unclassified.

## Security run

- The npm audit reported zero advisories. The Python audit reported zero vulnerabilities across 82 dependencies inspected. Reports and SBOMs are in [security/reports](../security/reports).
- PostgreSQL integration ran against an isolated PostgreSQL 18 cluster. An encrypted-storage procedure is documented. A local custom-format dump and restoration into a new isolated database reproduced schema revision 0005 and all seven public tables. The local recovery smoke used synthetic test data.
- Compose syntax validation passed. Docker Desktop's Linux engine was unavailable on the host. Runtime container verification and image vulnerability scans remain pending.
- Provider integration was exercised with mocks. No live DeepSeek traffic, spending or response data transfer occurred. External retention and cross-worker ingress limits still require a deployment review.

## Final local verification

The final test run passed 47 pytest, two Vitest and 12 Playwright tests. The four full-form desktop and mobile cases verified the 120-item and 300-item workflows, JSON and PDF export, all 17 avatar choices, unchanged result payloads and artwork-free question pages. Desktop answered every item through the rendered controls. Mobile seeded intermediate answers through the same API and exercised actual completion, exports and recovery. Targeted axe checks found zero violations against the selected WCAG 2.0 and 2.1 A and AA rule set in the sampled screens. ESLint, Ruff, mypy, the Next.js production build and Compose syntax passed. Pytest emitted a Starlette TestClient dependency deprecation warning.

The 17 final 2D portrait and standing pairs were visually reviewed along with the live landing graphic, the private report selector and downloaded share card. The public and report pages passed width checks on desktop, tablet and mobile. All nine pages of the three sample PDFs were rendered and visually inspected. The PDF text verification passed in English, Russian and Kazakh. All 120 asset manifest entries were checked against the bytes in a Git archive.

The retired character generation path and the earlier GLB runtime assets were removed. The 34 compact WebP figures and portraits total 865,584 bytes. The 55,164-byte landing composition loads independently of the selected report portrait, which ranges from 12,776 to 17,464 bytes. File-level records appear in the asset manifest and the separate evidence package.

## Browser and PDF measurements

The table compares the recorded v0.1.0 baseline and the final v0.2 local run. Values are medians of five fresh Chromium contexts against production builds on loopback.

| Measurement | v0.1.0 | v0.2.0 |
| --- | ---: | ---: |
| Desktop largest contentful paint | 188 ms | 196 ms |
| Tablet largest contentful paint | — | 180 ms |
| Mobile largest contentful paint | 168 ms | 200 ms |
| Desktop instrument list visible | 594 ms | 624 ms |
| Tablet instrument list visible | — | 482 ms |
| Mobile instrument list visible | 502 ms | 644 ms |

Final median CLS was 0 at all three widths. Landing-page JavaScript resource transfer was 289,637 bytes. The sampled profile preview interaction event durations were 56, 32 and 48 ms at desktop, tablet and mobile. Field INP requires a separate observation. Sample PDF elapsed times were 411 ms (first English request), 168 ms (Russian) and 169 ms (Kazakh) under the local run. The PDF outputs were 145,118, 152,666 and 153,203 bytes respectively.

The software license inventory covers 535 npm and 82 Python package records, using declared package metadata. The asset licenses are documented separately in assets/LICENSES.md.

## PostgreSQL baseline and current run

The backend workload uses a disposable PostgreSQL database and the in-process FastAPI client. The result and history samples contain 80 requests each. The lifecycle workload contains 15 completed synthetic assessments with four workers.

| Measurement | Recorded v0.1.0 | Local v0.1.0 replay | Final v0.2.0 |
| --- | ---: | ---: | ---: |
| Score-120 latency p50 | 0.290 ms | 0.274 ms | 0.238 ms |
| Score-120 latency p95 | 0.332 ms | 0.335 ms | 0.522 ms |
| Result fetch p95 | 16.869 ms | 33.281 ms | 19.629 ms |
| History fetch p95 | 18.253 ms | 25.847 ms | 19.027 ms |
| Lifecycles per second | 9.799 | 9.093 | 7.418 |
| Lifecycle p95 | 529.289 ms | 514.820 ms | 619.779 ms |
| Peak traced Python allocations | 567,484 bytes | 558,469 bytes | 578,230 bytes |

Result and history each used two SELECT statements per request at both versions. v0.2 adds an owner-scoped DELETE to clear persisted AI spending reservations during profile deletion. Local throughput decreased in the final run. These single-host observations include variation from workstation and database conditions. See the raw records in research/results and research/results/v02.

Gitleaks reported zero findings on local Git history. No live DeepSeek latency or costs were measured. Docker daemon execution and image scanning remain open.

## Repository handoff verification

The presentation branch preserves the engineering history at `9cb3f61` and GitHub’s original README commit. The handoff preserves fixed-form scoring, instruments, and calibration artifacts from the engineering baseline. CI quotes the PostgreSQL health command as one Docker option and checks TCP readiness. The experimental Fisher selector specifies the only axis of its one-dimensional grid to satisfy the Python 3.13 type check and preserve item selection.

- A fresh local run passed 46 pytest cases, with the PostgreSQL integration case skipped because no test database was configured for this run. Ruff, formatting, mypy, ESLint, TypeScript checking, the production build, two Vitest tests, 12 Chromium Playwright tests, and Compose syntax passed. Earlier PostgreSQL integration and restore results are documented above.
- The original banks, provisional overlays and 120 existing asset manifest entries were verified. Chromium captured the publication gallery on a disposable SQLite database with synthetic answers and AI disabled. All three pages of the generated English PDF were rendered and inspected. Its expected report and facet headings were present in extracted text.
- Local Markdown links and image references, light and dark README previews, screen widths, and the Citation File Format schema were checked. The research charts were regenerated from the tracked aggregate results.
- Gitleaks 8.30.1 reported no findings on the baseline Git history. The publication review also checked paths for case-level data, private reports, databases, local environment files, logs, build outputs, and temporary tunnels. The tests and Compose use documented developer fixtures. The publication archive was generated from Git-tracked source.

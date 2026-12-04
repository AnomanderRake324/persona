<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/github/brand/banner-dark.webp">
  <source media="(prefers-color-scheme: light)" srcset="assets/github/brand/banner-light.webp">
  <img alt="PERSONA. Personality, beyond categories. Open-source psychometrics and experimental personality research." src="assets/github/brand/banner-light.webp" width="1440" height="520">
</picture>

# PERSONA

[![v0.2.0 research milestone](assets/github/brand/milestone-badge.svg)](docs/RELEASE-NOTES-V0.2.0.md) [![Apache-2.0](assets/github/brand/license-badge.svg)](LICENSE) · [Verification record](docs/VERIFICATION-V02.md)

PERSONA is open-source software for private Big Five self-assessment and experimental psychometrics. It administers the IPIP-NEO fixed forms, explains scores across domains and facets, and keeps experimental models in a separate Research Lab. The fixed-form workflow runs locally without an external AI service.

**Two fixed forms (120 or 300 items) · Five domains · Thirty facets · Three interface languages**

## In the application

<picture>
  <img src="assets/github/product/landing.webp" alt="PERSONA landing page with three original editorial characters" width="1440">
</picture>

The gallery uses browser captures from a local production build and a synthetic demonstration profile. [View the full product sheet and individual screens](assets/github/README.md).

[![Personality results showing a five-domain radar and possible-range scores for a synthetic profile](assets/github/product/results.webp)](assets/github/product/results.webp)

- **Assess and review.** Complete the IPIP-NEO-120 or IPIP-NEO-300. Versioned item banks and language overlays keep questionnaire wording and scoring reproducible. The interface is available in English, Russian, and Kazakh. Russian and Kazakh questionnaire adaptations are provisional.
- **Explore and export.** Review domain and facet scores, keyed-response distributions, and versioned cross-trait observations. Export PDF or JSON and choose original editorial artwork independently of the scores.
- **Discuss with optional AI.** DeepSeek can provide report-scoped interpretation after explicit consent when configured. The deterministic report is available with AI disabled.
- **Open the Research Lab.** Inspect item provenance, graded-response curves, synthetic adaptive replays, and recorded benchmark comparisons.

## Measurement

PERSONA reverses negatively keyed answers, sums the keyed responses, and converts each scale to **POMP** (percentage of maximum possible), using 100 × (raw − minimum) ÷ (maximum − minimum). POMP describes position on the possible response scale. Population percentiles require normative data. [Scoring methodology](docs/METHODOLOGY.md) · [Instrument registry](docs/INSTRUMENTS.md)

![Five Big Five domains with six nested facets each, shown as five axes](assets/github/diagrams/five-domains.svg)

## Architecture

![Next.js connects to FastAPI and deterministic scoring. The assessment store uses SQLite or PostgreSQL. Research Lab reads offline research artifacts.](assets/github/diagrams/architecture.svg)

Next.js and FastAPI communicate through a same-origin API. SQLite is the local default and PostgreSQL is supported through the same assessment migrations. Optional research intake uses separate storage. [Architecture](docs/ARCHITECTURE.md) · [API](docs/API.md)

## Research

![Two panels comparing assessment length and RMSE for synthetic simulation and held-out archival replay](assets/github/research/length-error.svg)

The adaptive benchmark compared seven strategies over 20 paired seeds per provenance. PERSONA CAT averaged **30.04 items at 0.381 RMSE** in simulation and **33.09 items at 0.305 RMSE** in archival replay. The optimized 40-item fixed form recorded 0.334 and 0.272 RMSE, respectively. The two panels use different references. Synthetic error is measured against generating traits. Archival error measures agreement with a full-bank estimate that shares items with the shorter tests.

The archival fits cover four 24-item domains and a 23-item Openness sensitivity model. Exploratory covariance and profile analyses are documented alongside the adaptive work. [Research figures, methods, and aggregate sources](docs/RESEARCH-PRESENTATION.md) · [Verification](docs/VERIFICATION-V02.md)

## Quick start

Install Python 3.11–3.14, uv, and Node.js 24 with npm. Run these commands in two terminals from the repository root.

**API**

```sh
cd backend
uv sync --locked --python 3.11
uv run alembic upgrade head
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log --log-config ../infrastructure/logging.json
```

**Web**

```sh
cd apps/web
npm ci
npm run dev -- --hostname localhost
```

Open [localhost:3000](http://localhost:3000) for the application or [localhost:3000/lab](http://localhost:3000/lab) for the Research Lab. See [local setup and verification](docs/LOCAL-SETUP.md) for Docker Compose, PostgreSQL and development checks.

## Documentation

| Area | Guide |
| --- | --- |
| Using PERSONA | [User guide](docs/USER_GUIDE.md) · [Translation review](docs/TRANSLATION-REVIEW-V02.md) · [AI configuration and consent](docs/AI-V02.md) |
| Reproducing the work | [Reproducibility](docs/REPRODUCIBILITY-V02.md) · [Research protocol](docs/RESEARCH_PROTOCOL.md) · [Aggregate outputs](research/results/README.md) |
| Release and operations | [v0.2.0 release notes](docs/RELEASE-NOTES-V0.2.0.md) · [Release gates](docs/RELEASE-GATES.md) · [Security](SECURITY.md) · [Deployment and recovery](docs/DEPLOYMENT-V02.md) |

## Scientific limitations

PERSONA is intended for self-reflection and research review. Clinical, diagnostic, and employment uses are outside scope. Scores are descriptive, the draft translations need independent review, and the archival models require independent validation. Production adaptive assessment is disabled. Live DeepSeek behavior and public deployment remain open verification gates. [Scientific methodology](docs/METHODOLOGY.md) · [Release gates](docs/RELEASE-GATES.md)

## Research collaboration

The current engineering milestone is complete. Further scientific development is open to collaboration with psychologists and psychometric researchers.

Open questions include translation adjudication and cognitive interviewing, measurement invariance and differential item functioning, independent replication, and prospective comparison of adaptive and fixed-form measurements. See [Contributing](CONTRIBUTING.md) to propose a collaboration or submit a reproducible finding.

## Citation, attribution, and license

Cite PERSONA v0.2.0 using [CITATION.cff](CITATION.cff). The project is authored by [Smrbruh](https://github.com/Smrbruh). Original software and artwork are covered by [Apache-2.0](LICENSE). The original IPIP items and scoring keys are public-domain materials. See [instrument and archive attribution](docs/ATTRIBUTION.md) and [asset licenses](assets/LICENSES.md).

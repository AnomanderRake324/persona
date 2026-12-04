# Architecture

```mermaid
flowchart LR
  Browser[Next.js App Router] -->|same-origin /api/v1| API[FastAPI]
  API --> DB[(PostgreSQL or local SQLite)]
  API --> Scorer[Deterministic IPIP scorer]
  Banks[Hashed public-domain item banks] --> Scorer
  Overlays[Versioned draft language overlays] --> API
  Art[Original 2D vectors and WebP] --> Browser
  Art --> PDF
  Aggregates[Versioned research aggregates] --> Lab[Research Lab]
  Lab --> Browser
  Scorer --> Report[Immutable result snapshot]
  Report --> DB
  Report --> PDF[ReportLab PDF and JSON export]
  API -. consent .-> Provider[DeepSeek HTTPS API]
  API -. separate consent .-> Research[(Separate research storage)]
  Cohorts[Reviewed cohort data] --> Toolkit[Offline GRM, CAT and validation]
  Simulator[Seeded synthetic parameters] --> Toolkit
```

The browser never needs a provider credential. Same-origin rewrites route versioned API calls to FastAPI. The API pins an instrument version and item-bank digest when creating an assessment. PostgreSQL row locks and a revision counter guard writes. SQLite serializes writes for local review. The finalized snapshot persists the scoring and response-quality rule versions. The export includes keyed instrument metadata through the pinned score digest and the original provided answers. Account transfer may change ownership without modifying scientific fields.

Research collection uses a separate migration target and database connection. The pinned production instrument banks and private assessments have no dependency on research models or experimental calibration artifacts.

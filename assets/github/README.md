# PERSONA repository artwork

[![Eight screens from the PERSONA application and report export](product/showcase.webp)](product/showcase.webp)

## Product gallery

| View | Capture |
| --- | --- |
| Landing page | [Landing screen with original editorial illustrations](product/landing.webp) |
| Assessment workspace | [IPIP-NEO-120 and IPIP-NEO-300 selection](product/workspace.webp) |
| Questionnaire | [First item of the original English IPIP-NEO-120](product/questionnaire.webp) |
| Personality results | [Five-domain radar and possible-range scores](product/results.webp) |
| Detailed facet analysis | [Openness facet detail](product/facets.webp) |
| Research Lab | [Archival graded-response curves](product/research-lab.webp) |
| Mobile interface | [Landing page, dark theme, Pixel 7 viewport](product/mobile.webp) |
| PDF report | [First page of the synthetic report rendered from the application export](product/pdf-preview.webp) |

Playwright captured the application locally in Chromium from the v0.2.0 implementation. The backend used a fresh disposable SQLite database with AI interpretation and research intake disabled. The screenshots use a guest session and a deterministic synthetic IPIP-NEO-120 fixture. The PDF panel is a raster preview of the generated document. Cropping, scaling, and compression preserve the captured UI. The Research Lab image displays aggregate archival model parameters.

## Identity and provenance

- [Light banner](brand/banner-light.webp) · [Dark banner](brand/banner-dark.webp) · [GitHub social preview](brand/social-preview.png)
- [Logomark](brand/logomark.svg) · [Wordmark](brand/wordmark.svg)
- [Selected character showcase](brand/character-showcase.webp)
- [Architecture](diagrams/architecture.svg) · [Big Five structure](diagrams/five-domains.svg) · [Research design](diagrams/research-method.svg)

The banners, diagrams, and mark are original PERSONA presentation artwork. The geometric radar in the banners and structure diagram is illustrative. Character compositions use the original [PERSONA character vectors](../character-vectors) and corresponding [WebP derivatives](../../apps/web/public/assets/characters/full-body). The presentation assets and application artwork follow the [asset licenses](../LICENSES.md). See the [source record](../SOURCES.md).

The scientific figures use the archived [aggregate results](../../research/results/v02) and do not embed participant records. See the [research presentation](../../docs/RESEARCH-PRESENTATION.md) for captions, reference definitions, and limitations. Regenerate the vector figures with `python assets/github/research/render.py` from the repository root in an environment with Matplotlib and NumPy.

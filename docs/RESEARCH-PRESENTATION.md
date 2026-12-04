# Experimental psychometrics

Fixed-form assessments use the published IPIP keys and deterministic POMP scoring. Experimental outputs are available for research review in the Research Lab and in the aggregate artifacts linked below.

![Research design with seeded simulation and separate archival calibration feeding held-out replay; both paths report aggregate results](../assets/github/diagrams/research-method.svg)

## Graded-response model

![Five estimated response-category curves for one archival Conscientiousness item](../assets/github/research/item-curves.svg)

The figure uses the fitted parameters for `neo120-C1-01` in the archival Conscientiousness fit. The five curves show the probability of each keyed response category as a function of the latent trait, using the graded-response model. The model assumes a standard-normal latent scale. The archival data are a convenience sample. Four domains used 24 exact-mapped items each. Openness used a 23-item sensitivity fit after excluding a wording discrepancy. The recorded maximum unadjusted held-out Q3 correlations ranged from about 0.56 to 0.81, indicating residual dependence worth investigating. [Calibration parameters](../research/results/v02/grm-C.json) · [Methods](RESEARCH-V02.md) · [Diagnostics](VERIFICATION-V02.md#archival-and-simulation-results)

## Adaptive and fixed-form comparisons

![Recorded mean administered items against RMSE for seven fixed and adaptive strategies, with separate synthetic and held-out archival panels](../assets/github/research/length-error.svg)

Both benchmarks used 20 paired primary seeds and 12 cases per seed. In simulation, RMSE uses the generating latent traits. In archival replay, RMSE measures agreement with a full-bank expected-a-posteriori (EAP) estimate. The reference has measurement error and shares items with the shorter methods. The archival full-form strategy is the reference and has zero error by construction. Repeated seeds can reuse held-out archival response vectors. These are computational comparisons, and inference to a target population requires separate study data. [Synthetic results](../research/results/v02/adaptive-synthetic.json) · [Archival results](../research/results/v02/adaptive-empirical.json) · [Strategy table](VERIFICATION-V02.md#archival-and-simulation-results)

The optimized 40-item fixed form had lower observed mean RMSE than the adaptive strategies in both benchmarks. The adaptive strategies administered fewer items on average. A prospective comparison would need an independently validated bank, an appropriate population, and a suitable outcome or independent reference.

![Benchmark RMSE by strategy, with separate panels for the generating-trait and archival EAP references](../assets/github/research/benchmarks.svg)

## Open scientific questions

- **Operational calibration.** Examine residual dependence, resolve the Openness wording discrepancy, and replicate the calibrated models independently before using them for scoring.
- **Translation.** Adjudicate the draft wording, conduct cognitive interviews, and evaluate invariance and differential item functioning before comparing language variants.
- **Personality profiles.** The covariance models use observed facet averages. The exploratory profile fits showed substantial ambiguity and limited agreement across administrations. The application reports continuous scores.
- **Decision use.** The platform ships without population norms or clinical, diagnostic, or employment-assessment validity evidence. [Release gates](RELEASE-GATES.md) · [Reproducibility](REPRODUCIBILITY-V02.md)

# Archival development and replay plan
The Johnson archival prefix used in v0.1.0 is the frozen source. Partition the physical adult rows by a seeded permutation before complete-case filtering. Preserve separate calibration, validation and held-out evaluation partitions. Use at most the preregistered number of calibration records per domain to keep the development workload bounded. Choose comparison lengths, cluster candidates and decision criteria using training and validation. Retain only aggregate outputs and parameter files.

The deployed English bank and the author's archival workbook differ at Openness position 58. Preserve both records and exclude the item from calibration. The exact-mapped 23-item Openness sensitivity model has its own scope and cannot stand in for the delivered 24-item Openness scale. These archival data are convenience responses.

For each domain, evaluate reference likelihood under a Laplace-smoothed independent category model and the GRM marginal likelihood, unadjusted Yen Q3 residual correlations, category and threshold ordering, alpha, conditional standard errors, and posterior variance reliability under the model. Evaluate the same locked parameters on the validation and held-out partitions. Missing values are handled by domain complete cases. Full-profile replay and profile analyses use a common complete-case intersection. Epoch and solver convergence criteria are defined in the frozen configuration.

Adaptive comparisons pair methods on the same response vectors. Synthetic runs measure error and interval coverage against generating latent values. Empirical replay measures agreement with the full short-form posterior point estimate. Its interval inclusion is a reference agreement statistic. The full reference shares items with shorter measures and has measurement error. Keep CAT unavailable in assessment routes.

Hierarchical modeling compares covariance structures on keyed facet means and records held-out Gaussian likelihood. This approximation does not estimate ordinal multidimensional item parameters. Profile discovery tests two through six components, includes a continuous one-component comparator and reports agreement and bootstrap variability. A differential likelihood advantage has no automatic category meaning.

- [Author’s archival file and codebook](https://osf.io/wxvth/)
- [Author’s instrument workbook and printable forms](https://osf.io/ycvdk/)
- [Published IPIP-NEO-120 key](https://www.ipip.ori.org/30FacetNEO-PI-RItems.htm)
- [Samejima, graded response estimation](https://doi.org/10.1007/BF03372160)

## Effects and limits
A fitted domain gains useful population-level information under its model, even when residual dependence remains. Q3 indicates pairs that warrant follow-up. Gaussian facet models have an interpretable factor structure and comparable evaluation sets, with non-ordinal approximations and no derived facet IRT values. For archival replay, repeated seeds can reuse a held-out participant response vector. Seed bootstrap intervals describe sensitivity across computational replays. They do not supply sampling confidence intervals for a target population.

## Second archival administration
The preregistered profile models were also evaluated descriptively on a separate 300-item administration using only the 119 items with exact verified keys and wording across both forms. The 300-item codebook specifies responses were already keyed. The method computed the profile projection and component counts on the primary calibration and validation partitions, then evaluated on 861 complete rows held out of local refitting. The cross-administration five-component GMM had mean log likelihood -4.686 versus -4.729 for a continuous Gaussian. Agreement with the locally refitted GMM was ARI 0.335, and 62.7% of cases were ambiguous at maximum membership probability below 0.75. Participant-level disjointness cannot be established from the prefix used. No case records were retained in the release.

- [Johnson author data and codebooks](https://osf.io/wxvth/)
- [Author instrument workbook](https://osf.io/ycvdk/)

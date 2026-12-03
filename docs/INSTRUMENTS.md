# Instrument registry
| Framework | Decision | Evidence and scope |
| --- | --- | --- |
| Big Five | Included | IPIP-NEO domain and facet scores stand on the selected form and version. |
| IPIP-NEO-120 | Included | Johnson's 2014 scoring key. Four items per facet. |
| IPIP-NEO-300 | Included | Goldberg IPIP facet scoring key. Ten items per facet. |
| HEXACO | Deferred | The original [HEXACO-PI-R terms](https://hexaco.org/hexaco-inventory) and the public-domain [early IPIP representation](https://www.ipip.ori.org/newHEXACO_PI_key.htm) refer to distinct instruments. Evaluate the intended form, coverage, published scoring keys and use permissions before registering it. |
| Personality typology | Deferred | Reports can summarize continuous scores on request. An instrument asserting categories would need its own source, licensing and validation. |
| Values and vocational interests | Deferred | The [IPIP catalogue](https://www.ipip.ori.org/newMultipleconstructs.htm) lists the public-domain ORVIS interest scales. Vocational interests and personal values require distinct constructs and documentation. |

The API selects an immutable bank by instrument ID and semantic version and persists its content hash. New versions coexist in the manifest. An independently scored framework requires a schema, scorer, coverage validation and display mapping specific to that framework before registration. PERSONA has no conversion to official commercial inventories.

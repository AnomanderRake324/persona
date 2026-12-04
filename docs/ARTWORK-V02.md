# Original 2D character library

The library contains 16 editorial concepts and one neutral default. The standing figures use distinct garment cuts, sleeves and footwear, anchored hand poses, and individualized props. Portraits use the same face and costume with a dedicated crop that removes side props. Flat tone changes and a translucent contact shadow give the full bodies depth. The art source consists of hand-authored paths and reusable 2D components. The roster has no measurement or interpretive role.

| Shipped artwork | Count | Resolution | Byte size |
| --- | ---: | --- | ---: |
| Transparent WebP portraits | 17 | 520 × 520 | 252,230 total |
| Transparent WebP full bodies | 17 | 760 × 1,040 | 613,354 total |
| Composite landing art | 1 | 850 × 460 | 55,164 |
| Source SVG illustrations | 34 | Scalable | Per-file values in the manifest |

The combined runtime portrait and full-body library is 865,584 bytes. Individual portraits range from 12,776 to 17,464 bytes and full bodies from 30,614 to 42,198 bytes. Landing and report surfaces request only the images in use. The share card uses the selected full body at its native aspect ratio. Character art remains absent from the questionnaire.

The public landing composition uses the Architect, Investigator and Creator. Both private report views start with Neutral and support a fresh choice from all 17. The optional PDF embeds the selected portrait. The share card is generated locally on demand and includes domain scores only when the user selects that option. Avatar selection has no score or result persistence effect.

The render source, runtime registry and per-file attribution are linked in [asset provenance](../assets/SOURCES.md), [asset manifest](../assets/manifest.json) and [reproduction instructions](REPRODUCIBILITY-V02.md).

The visual review covered the entire final contact sheet. Differences in garment cut, stance, hair and props were checked at contact-sheet scale. Unintended accessories seen at the border of draft portraits were removed. The selected character was reviewed on the live report, in a downloaded share card, and in the covers of English, Russian and Kazakh PDF samples. The displayed report stayed within the viewport on desktop, tablet and mobile. Decoding the transparent exports and comparing them with staging also confirmed byte-exact alpha channels across all 34 derivatives.

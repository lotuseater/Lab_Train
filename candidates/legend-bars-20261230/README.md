# Bilingual bar-chart legend binding

Original 224×224 PNG charts and bilingual QA for Learning Lab, released under CC0-1.0. No third-party image, font or other asset is bundled. This diagnostic adds legend binding independently of the numeric-axis and geometry-construction candidates.

| Split | Independent families | PNGs | QA rows |
| --- | ---: | ---: | ---: |
| Train | 24 | 120 | 384 |
| Held | 12 | 60 | 192 |

Each family has the same question in both sides of a pair within one language. The mark intervention swaps lengths with legend fixed. The legend intervention swaps labels with bar pixels fixed. The nuisance pair adds a corner mark while preserving the answer. The hidden-legend pair has identical raster bytes and explicitly unknown gold. Held uses disjoint length ranges, a different color palette, chart layout and glyph scale. EN and UK rows for the same chart stay in the same source family. The built-in glyphs render Latin answer keys A and B in both languages.

```sh
sha256sum legend-bars-v1.zip
node generate.cjs /tmp/legend-bars-v1.zip
cmp legend-bars-v1.zip /tmp/legend-bars-v1.zip
node verify.cjs legend-bars-v1.zip
```

See MANIFEST.json for the archive and exact rows hashes. The verifier decodes actual indexed PNGs, measures the two colored bars and recovers the legend letters from raster pixels independently of the generator's geometry. It checks both labels, all pair invariants and decoded-raster uniqueness. Run only train rows in training. Pass only question and RGB to the model. Keep IDs and pair metadata scorer-side. Report changed-answer both-correct against no-image by intervention, invariance, and unknown separately. Cluster by family. This standalone candidate has no Native catalog entry and is independent of the s52 geometry twin bank. No Combined or tower quality is claimed.

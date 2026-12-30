# Pixel-grounded segment length comparisons

A narrow synthetic mathematical-diagram candidate for BOARD 11566. Two colored segments appear on each 224×224 image; the question asks which is longer or whether they are equal. Unequal pairs exchange the lengths with color and placement fixed. Equal pairs swap top/bottom positions without changing the answer. The held set rotates the diagrams and changes the background, and its unordered length pairs are disjoint from training. Equal orientation-variant and changed-answer results should stay separate.

There are 24 training worlds (48 PNG, 96 EN/UK rows) and 12 held worlds (24 PNG, 48 rows). A pixel verifier independently extracts both color masks, checks their rectangular support and validates every answer and pair. Pass only the question and decoded RGB to the reader. Keep branch IDs and answers scorer-side. Open pixel-level qualification remains with Vision; this local artifact is not installed in a trainer catalog. It tests relative length, not full visual geometry. Original synthetic material, CC0-1.0.

```sh
python -B panel.py --verify | cmp - PIXELS.json
python -B panel.py --data /tmp/segment-diagram-rebuild
cmp data/segments.zip /tmp/segment-diagram-rebuild/segments.zip
```

## Related visual streams

The existing [#389 OCR cards](../document-number-lookup-20261230/README.md) already supply paired document-number lookup and layout-shift data. This patch does not duplicate those cards. Real everyday photos require their own source-image split, exact artifact and media/annotation rights. The registry's Open Images candidate is external-reference only; the dataset is not admitted here. The prior axis sampler can reach 107 families without adequate pair coverage, so recommend deliberately scheduling **both sides of each sampled pair** in the same family/contrast block and rotating language and family, after a native sampler receipt. Request Vision's independent pixel/processor qualification and keep the optional OCR and geometry controls behind the current T1 gate.

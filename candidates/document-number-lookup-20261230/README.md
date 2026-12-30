# Bilingual document-number lookup

Original synthetic 224×224 inventory cards for the document/OCR gap in BOARD 11566 and 11577. English and Ukrainian questions read the same two visible row labels and numbers. Each pair exchanges the two numbers with positions fixed. The lookup answer changes and the summed answer stays the same. There are 32 train worlds (64 PNGs / 256 rows) and 12 held worlds (24 PNGs / 96 rows).

Held uses a different font, alignment, card title, background, numeric range and world IDs. Numeric range and renderer shift are coupled, so compare outcomes jointly. The same row-label vocabulary is retained. This is a localized binding and OCR pilot with Latin row labels, not Ukrainian script OCR, natural-document recognition or a broad image curriculum. The archive is not an entry in the active Native catalog. Keep seed, pair, media and split metadata out of model inputs. In particular, the loader should pass only the question and decoded RGB to the reader. Keep answer and pairing metadata scorer-side.

The OCR verifier reads every actual PNG with Tesseract, parses both labels and quantities, checks every answer independently, and rejects crossed image identity, volume overlap and malformed pairs. Reproducibility uses Pillow/PNG with the manifest-pinned DejaVu font files. DejaVu is not bundled. The original rendered assets, annotations and generator are offered under CC0-1.0.

```sh
python -B build.py --out /tmp/document-lookup/document-number-lookup.zip
cmp data/document-number-lookup.zip /tmp/document-lookup/document-number-lookup.zip
OMP_THREAD_LIMIT=1 python -B verify.py | cmp - OCR-AUDIT.json
```

Before an optional native trial, qualify the selector, file and pixel identities, no-image control and answer-token layout on the intended processor. Keep this candidate separate from T1, the #376 chart pair and the realistic visual/source rights workflow.

# Locked real-scene Vision evaluation contract

This candidate package freezes the **design and provenance contract** for the next real-scene A/B evaluation. It deliberately contains no source photos, RefCOCO+ descriptions, candidate boxes, or blind labels.

The corrected `v2` panel file binds an ordered list of 27 opaque scenes, two descriptions per scene, source-record/media/candidate hashes, the selection protocol, dataset revision and licence. It also binds the exact question-text digest for each A/B orientation. Every visual mode retains a structured identity containing the SHA-256 of the actual visual asset bytes, the canonical preprocessing recipe and the exact ordered processed tensor bytes (including shape and dtype in its canonical encoding). The row binds the canonical digest of that identity. `full`, `reduced-224`, and `geometry` must have distinct processed-tensor identities; `text` must use the explicit `{\"no_image\": true}` object. This supersedes the unmaterialized `v1` contract, which checked only agreement across modes and could not detect coordinated question or input substitution.

The observation file must contain the complete rectangular grid:

- four input modes: `full`, `reduced-224`, `geometry`, `text`;
- both `original` and `reversed` A/B orientations;
- two descriptions for every whole scene;
- 432 rows for the 27-scene panel.

The validator rejects missing scenes or modes, any question digest not frozen in the panel, aliased or substituted processed inputs, non-opposite swapped targets, duplicate cells, score/answer disagreement and panel mutation. The primary metric is scenes with all four answers correct for a mode. Individual-answer accuracy is retained but secondary.

Each row records emitted visual tokens separately from decoder work (`requested_frames`, `emitted_frames`, process count, optional diagnostic decoder events and elapsed seconds). These quantities must not be substituted for one another. Two-logit inference retains both A/B scores; free generation retains the raw-answer digest and exact answer string. Run provenance binds model, processor, renderer, chat template, inference mode, seed, token cap and zero-update status.

Run the fixture tests:

```sh
python3 -m unittest -v test_validate_real_scene_panel.py
python3 -m py_compile validate_real_scene_panel.py test_validate_real_scene_panel.py
```

Validate the actual locked package after the data owner supplies public-safe hashes:

```sh
python3 validate_real_scene_panel.py panel.json observations.json \
  --expected-scenes 27
```

The previously measured 27-scene Base run (62/108 full-resolution answers but 0/27 complete scenes) is evidence motivating this contract, not a fixture and not copied here. This package does not authorize a model launch, distribute source data, establish Qwen/Instruct quality, or replace train/evaluation split review.

# Vision data registry

This directory indexes reusable public vision and video candidates without
turning a public candidate into an admitted training set.  The registry keeps
training candidates separate from evaluation contracts and records the exact
manifest identity, producer, split unit, rights status and payload digests.

Run the validator from a pinned repository checkout:

```sh
python3 vision-data/validate_registry.py vision-data/registry.json --root .
python3 -m unittest -v vision-data/test_validate_registry.py
```

`training_allowed` is deliberately false while a package has no separately
granted redistribution/training license.  `NOASSERTION` is not permission.
Changing it to true requires a `license_source` object that pins a permission
artifact inside the dataset package by Git blob SHA-1 and binds that artifact
to the entry version, current manifest blob and exact payload SHA-256 set.
An empty string, URL, unpinned license name or permission for an older payload
cannot admit training.
An evaluation contract is never a training source.  In particular,
`vision-real-scene-eval-v2` is only a validator contract until the existing
data owner materializes the public-safe scene panel and observations from the
actual bytes and processor outputs.  Private/blind scenes remain outside this
repository.

## External sources (`role: external_source`)

Real photos and videos that are too large, or not ours to redistribute, stay
where their publisher hosts them.  An `external_source` entry records the
source without copying any media bytes:

- `materialization` is `external_pinned` and `payloads` is empty;
- `external.kind` is `huggingface_dataset` (with `repo_id` and a 40-hex commit
  `revision`) or `https_release` (with a non-empty release `version`);
- `external.url` and `external.license_url` are https; `media_license` and
  `annotation_license` are recorded separately; `read_in_place` says how a lab
  pod reads or fetches the bytes without committing them here;
- `external.access` is `open`, `gated_terms` or `account_required`; a source
  that is not `open` must have `readiness: blocked_owner_terms` and is not
  downloaded until the data owner accepts the publisher's terms;
- the package holds one `source.json` whose `external` block must equal the
  registry's (checked with `--root`);
- `training_allowed` is always false.  A permissive licence (for example
  CC BY 4.0 on XS-VID) only makes a source eligible: training still requires a
  materialized `train_candidate` with pinned payload digests and a
  `license_source`, as above.

`candidates/vision-external-sources-20261223/README.md` lists the current
external sources by need (grounding/VQA, temporal grounding, editing).

Every split uses a scene/program group, not individual rows.  A consumer must
pin the repository commit, validate this registry, verify the selected payload
bytes and preserve the declared split unit.  Model admission remains with the
existing data and experiment owners.


# Source rights and dataset intake

Status at the catalog's pinned source commit: **redistribution rights have not been independently verified**.
This note records the evidence boundary, not a new license or a determination that any particular existing source is unauthorized.

## Existing pack-1210

The acquisition manifest records 32 upstream entries and the original assembly manifest records 26, with source references
and content/manifest/index digests. The selected-pack selection manifest also records author/source labels. These are
useful starting points for a source-level rights inventory, but an author label or a hash is not proof of permission to redistribute.

- One selected-source author label identifies MBPP and states CC-BY-4.0. This is a recorded attribution claim, not an independently
  checked license grant for the exact selected records or all other sources.
- The selection also includes human-origin, web-origin, Ukrainian-language, program-generated, model-generated and user-origin
  material. Their exact upstream revisions, applicable license/terms, attribution, consent where applicable and redistribution
  permissions need source-by-source verification. Internal generated targets may still inherit constraints from their inputs.
- No blanket license over this mixed corpus is established by the inspected source metadata. Do not apply one license to the
  entire collection without resolving the individual sources. Preserve historical receipts and attribution.
- Historical acceptance and evaluation evidence is not a pool of new training examples. Check publication scope with the
  existing data/evaluation custodian before exposing private or blind material. Do not read or publish sealed evaluation
  answers for this documentation task.

Reference metadata: [acquisition](acquisition/manifest.json), [assembly](assembly/manifest.json),
[selected source and author labels](../data/pack-1210/train-0654014ad3ab/selection-manifest.json),
[sealed pack](../data/pack-1210/train-0654014ad3ab/manifest.json), and [catalog](../catalog.json).

## For a new source or improved candidate

Use the existing dataset owner and versioned manifest. Record, as applicable:

| Field | Required meaning |
|---|---|
| Source and immutable revision | Original dataset/repository identifier, revision or release and exact upstream digest |
| License / terms evidence | License identifier and pinned source of the actual license/terms, or explicitly unknown |
| Attribution | Required notices, author attribution and changes made |
| Redistribution scope | Documented permission for the intended public artifact; do not infer from access alone |
| Row lineage and split | Source record IDs, transformations, dedup/overlap and private/heldout exclusions |
| Artifact identity | Repo commit, exact path, format, stored SHA-256 and decompressed SHA-256 if applicable |
| Quality and readiness | Candidate versus accepted/selected; exact validation performed and unresolved limitations |

Do not add questionable material to new public artifacts until the existing data owner resolves the relevant permissions.
Keep original pinned history and any necessary private review records under the existing custodian. If a source cannot be
redistributed, use a permitted reference/recipe or replace it with independently authorized material; do not silently
relabel the license. Dataset validity, data rights and runtime training admission are separate decisions.

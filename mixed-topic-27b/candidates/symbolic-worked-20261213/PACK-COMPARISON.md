# Worked-target packed delta (read-only)

This is a candidate comparison helper, not an admission decision or a packer. The existing Exp owner retains rendering, packing, approval and native verification. The historical pack stays untouched. No protected pack was downloaded for the fixture tests.

After Exp produces a separately identified selected stream and candidate ft-format pack, run locally in the authorized environment:

```sh
python audit_pack_delta.py --before-selected /path/to/historical-selected.jsonl \
  --after-selected /path/to/candidate-selected.jsonl \
  --after-selected-sha256 "$CANDIDATE_SELECTED_SHA256" \
  --before-pack /path/to/historical-ft-pack \
  --after-pack /path/to/candidate-ft-pack
```

Use the independently verified candidate selected-stream digest, not a digest copied from an untrusted manifest. The historical selected stream and ft-format manifest are pinned, as are both candidate JSONL blobs. The historical census is 102,021 records, of which exactly 816 are candidates, with 6,425 original supervised tokens. The helper checks exact selected-row replacement and author census, identical tokenizer and packing settings checked by the script, unchanged packed token/mask bytes for the other 101,205 records, unchanged non-target context and changed target bytes for each replacement. It checks actual index and mask accounting, reporting aggregate and family/language before/after token and target-token counts. Repacking into different sequence positions is allowed. It does not independently render responses with the tokenizer, check attention/segment isolation, verify pack SHA256SUMS, measure schedule exposure, or authorize a training run. Any exception is a failed comparison requiring investigation; never weaken the checks just to obtain a pass.

Run public synthetic tests with:

```sh
python -m unittest -v test_audit_pack_delta
```

Local result: 10/10 passed, including binary token/mask mutations, unrelated row changes, missing IDs, author allowlist change, and tokenizer mismatch. Real-pack comparison remains unrun; the new supervised-token count is unknown. Preserve the exact historical pack and the separately identified candidate pack.

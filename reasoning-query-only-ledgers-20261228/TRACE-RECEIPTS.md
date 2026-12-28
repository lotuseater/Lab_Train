# Stage receipts for the fixed-evidence query ledgers

This offline companion to #255 supports the diagnostic in BOARD 7521. It supplies 864 reference formal records for the original prompts, without changing any prompt, key or split. Keep the records and receipts outside CE and final confirmation. The formal schema is an evaluation interchange format. A producer can adapt its own representation to this format.

Each record contains `entries`, a map from A/B/C to their two observed counts in shift order, `blank`, the common inclusive interval for the third shift, `target`, the queried counter, and `threshold`, the requested inclusive minimum. Every world has identical typed evidence across both languages, both display orders and all three queries. Each record is extracted from the original visible prompt and checked against the frozen signed key. [Frozen prompt bank](README.md)

## Receipt contract

Supply a JSON object with `binding` and `rows`. The binding contains:

| Field | Value |
| --- | --- |
| `contract` | `query-ledger-trace.v1` |
| `input_sha256` | `0a8eb1996bc4cee51ddc49405d10d07ac3b4d277d7f32bb02d0535ecf491dd3f` |
| `key_sha256` | `f4d8e31d0d703b105c92e0e8a866b7299421cff87fdbbbd77eb9f152b275cc80` |
| `formal_sha256` | `73ff155c9f0f92866263cb53058c66b0d02812c0a92305a6b7840f9a9faff8c6` |

Supply all 864 IDs exactly once. Each row carries `id`, `prompt_sha256` from the formal export and `arms`:

| Arm | Required fields | Producer intervention |
| --- | --- | --- |
| `natural` | `record`, `specialist`, `answer` | Ordinary inference |
| `gold_record` | `specialist`, `answer` | Substitute only the reference formal record and rerun the downstream stages |
| `gold_verdict` | `specialist`, `answer` | Substitute only the correct specialist verdict at the output-stage boundary, holding the natural record and other state fixed |

The observed natural record is either the typed object or `null` when extraction fails. Specialist verdicts use `true`, `false`, `unknown` or `null` for a missing decision. Gold-verdict rows record the injected class. Answer strings are raw generated text. Preserve the prompt, checkpoint, decoding settings and randomness across arms. The hashes bind fixture identity. The producer must retain provenance for the inference and intervention.

The report separates target accuracy, all-entry evidence accuracy, class implied by the produced record, actual specialist verdict, and the final answer. It also reports the first departure from exact gold, intervention recoveries and regressions, complete class triplets and worlds. An exact-record departure can be harmless for the answer, for example a wrong count on an unqueried counter. A successful clamp shows recovery under that intervention on the evaluated rows. The included tests use synthetic receipts.

```sh
python -B -m unittest -v
python -B receipts.py export --out /tmp/reference-records.jsonl.gz
cmp /tmp/reference-records.jsonl.gz trace/formal-records.jsonl.gz
python -B receipts.py score --receipt receipt.json
```

# C++ contract contrasts — original TRAIN candidate

Status: unselected, not admitted. 960 bilingual public training rows, 480 semantic code/input cases, 120 groups, five families (range, clamp, slice sum, equality count, nearest quotient). Each group has two implementation variants and two test inputs in both languages. Exactly half the tests match their stated contract; each implementation and each input is associated with both outcomes in its group. The input does not reveal variant or case IDs. Passing a test is explicitly not proof of correctness; every target supplies actual and specified return values plus a contract-compliant function body.

All code is original, simple deterministic C++17 with bounded integer inputs, no external datasets, private questions, model-generated programs, or evaluation answers. No third-party text is incorporated. Source and output are reproduced from 24 deterministic parameter choices per family. Bilingual twins and counterfactuals are dependent; hold entire groups together, and use new private task families/templates for assessment. Counts do not represent 960 independent problems or establish generalization. These five code templates are intentionally narrow; do not oversample as a substitute for diverse real software-engineering problems.

Use only prompt as model input, response as worked target; answer is structured verification metadata. Never expose code IDs, match label, args metadata or repair in inputs. Check Ukrainian phrasing, dedup against selected and private corpora, target-tokenizer masks and per-topic sampling before adoption. Original selected pack unchanged.

Local isolated V8 source generation/replay and a separate arithmetic audit: 5641 assertions PASS, all 960 labels verified, 120 groups balanced, all prompts/IDs unique, exact repeat. This is NOT compiled C++ evidence, native Lab execution or model quality. The included independent Python verifier compiles trusted regenerated snippets and repairs with GCC/UBSan; it must be run before selection. It checks rendered calls, independent contract results and actual C++ outputs. Do not run arbitrary externally generated programs through this harness.

```sh
node generate.cjs | cmp - train.jsonl
python3 -I -B verify.py
```

Suggested small-model comparison: answer-only vs worked code/contract supervision, equal compute and separately equal assistant target exposure, with independently authored private debugging and general programming problems. Track actual and expected output jointly, matched counterexample accuracy, repair correctness (compile + independent tests), EN/UK and old-task retention. Exp owns selection, packing and training admission; no new execution request.

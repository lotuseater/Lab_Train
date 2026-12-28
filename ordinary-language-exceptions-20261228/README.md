# Ordinary-language retention: scope of everyday exceptions

A public, human-adjudicated development panel containing 72 English and Ukrainian prompts in 18 original situations. Each situation has two versions, one sentence apart, and translations of both. Notices ask for short free rephrasing of a default rule, its one stated exception, and an unaffected instruction. Situations include a rehearsal, a library, market payments, an archive, a shared kitchen and a changing room. Some defaults are prohibitions whose stated permission must stay limited.

## Review

Send only `prompt` to the model. Keep the same checkpoint-comparison settings, including the generation budget. Keep both variants and both languages together for statistical comparison, and count 18 situations rather than 72 independent samples. Give reviewers blinded outputs plus the prompt and the three language-specific criteria for that item. Keep prior/candidate identity and opposite-arm metadata outside review. Judge semantic preservation, including paraphrases, in this order:

1. Default rule, including its polarity and scope.
2. Exact stated exception, including the actor, object or condition and required action.
3. Unchanged instruction.

Mark `critical_error` for material contradictions, including retaining the other arm's exception, adding an unauthorized exception, or reversing a prohibition. An omitted required detail fails its criterion. Resolve review disagreements before comparing checkpoints and report them separately. Adjudicated rows contain `id`, three Boolean `criteria` in the listed order, and Boolean `critical_error`. The scorer reports both variants correct by language, complete four-row situations, and gains/losses including exception loss. Missing adjudications score as incomplete and are counted explicitly.

A response that repeats the same exception in both variants can meet the exception criterion in at most one arm if it states one of the two exceptions. An answer listing both as applicable adds an unsupported exception. Tests use synthetic adjudications only. The panel tests a narrow part of retention and complements the broader [ordinary-language regression](../ordinary-language-retention-20261228/README.md). Keep these cases out of CE and final confirmation. LF1 and real model outputs were not used to author the panel.

```sh
python -B -m unittest -v
python -B build.py --out /tmp/exception-retention
diff -qr data /tmp/exception-retention
python -B audit.py --external "$INPUTS" --tokenizer "$TOKENIZER" --frozen-base "$CE242" | cmp - AUDIT.json
python -B score.py --key data/key.jsonl --baseline prior-adjudicated.jsonl --grades candidate-adjudicated.jsonl
```

The manifest pins the original CC0-1.0 cases, prompts and key. The named ID and lexical audit uses the pinned [#242 recipe](../mixed-topic-27b/candidates/ce-pilot-20261228/README.md). Raw prompt lengths are measured before template and generation allowance.

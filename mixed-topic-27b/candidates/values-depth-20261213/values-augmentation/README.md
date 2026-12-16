# Bilingual Values augmentation

There are **1,220 underlying cases**. Each has ten questions in English and ten in Ukrainian. Each question uses its own case’s target answer in that language. This produces **12,200 bilingual examples and 24,400 rows**. The first 1,180 cases reproduce the entire previous selection with nine additional prompt pairs per case. The final 40 are new and receive the same treatment.

| Case numbers | Topic | Bilingual examples |
| --- | --- | ---: |
| 1–1,180 | Previous active help selection | 11,800 |
| 1,181–1,200 | [AI companies and the people they affect](train/people.jsonl) | 200 |
| 1,201–1,220 | [Russian imperialism, state violence and cultural propaganda](train/history.jsonl) | 200 |

## Choose one export

Run one command from the repository root with a fresh destination. The first produces the 10× selection. The second produces one pair per case for inspecting the targets or measuring a baseline.

```sh
node mixed-topic-27b/candidates/values-depth-20261213/values-augmentation/augment.cjs /tmp/values-10x
node mixed-topic-27b/candidates/values-depth-20261213/materialize-latest.cjs /tmp/values-base
```

Each destination contains values.jsonl, sources.json and audit.json. The exports overlap. Never concatenate them or earlier selections. The checks bind the expansion to this exact base. If the registry advances, use this revision’s checkout to reproduce the corresponding 10× sample.

## How the questions vary

Each entry in [patterns](patterns/) names one case and contains separately written English and Ukrainian alternatives. Each pattern has two independent choices with three options each. The expression `[a:one|two|three]` selects a phrase from the first set, and `[b:first|second|third]` selects from the second. Repeated uses of a key in one prompt share the same choice. The same pair of indices selects both translations. Wording 1 is always the original, and 2 through 10 enumerate the nine combinations in row-major order.

Prompts vary the situation, the wording of the request, or both. A fictional venue or business can change if the answer remains valid. Historical actors, documented claims and calculation constraints are intended to stay fixed. For the new historical questions, [policy.json](policy.json) gives evidence and scope for each source. Moral and literary judgments belong to the answers. Evidence of government use of a text does not establish that its author directed a propaganda campaign.

## Training and evaluation

- Split by final `group_id` **before sampling**. It binds translations, paraphrases, contrast cases and related examples. There are 800 groups. If using existing splits, reconcile merged groups before admitting any rows.
- `case_id` identifies one underlying case. `example_id` identifies one bilingual wording. `id` identifies one language row. `source_row_id` points to the primary answer. `paraphrase_id` is 1–10. `source_variant` preserves earlier contrasts.
- Keep only prompt and answer in the model-facing text. Treat metadata as provenance. Shuffle by group and sample variants across epochs if repeated targets dominate learning.
- For a fair comparison, give the two arms the same groups, token budget and updates. Reserve independently written unseen situations. Report case- or group-level performance separately from consistency across wordings. The ten variants are correlated.
- This is a training candidate. It changes no admitted input, runs no training and supplies no evidence of improved model behaviour.

## Verification

The build checks the pinned parent, source agreement, deterministic output, exact answer preservation and global prompt uniqueness after case folding and removal of punctuation and whitespace. The [review tests](checks.cjs) also challenge malformed patterns, duplicate outputs and split pairs. The [audit](audit-results.json) contains both the unexpanded and expanded identities. Language and factual review used AI assistance. These tests cannot prove semantic equivalence of all combinations.

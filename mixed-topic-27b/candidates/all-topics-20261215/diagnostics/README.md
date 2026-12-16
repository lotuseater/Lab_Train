# Public diagnostic questions for the 27B run

The original diagnostic split has six Ukrainian and eight spatial reasoning questions. This supplement adds 50 Ukrainian tasks and 48 spatial reasoning tasks, bringing the available counts to 56 and 56. These are **evaluation only**. The training pack, weights, 1,472 original diagnostics and job identity stay unchanged.

The questions, sample answers and scoring criteria are original synthetic material prepared with Codex for this selection. The answer is one acceptable solution. Use the rubric to assess other valid responses. The spatial questions use text descriptions, including diagrams represented in text. They do not test visual perception.

## Prepare the prompts

From this directory, point the script at the [reproduced selection](../README.md#reproduce).

```bash
python3 -IB test_spatial.py
python3 -IB prepare.py /tmp/edu27-new-selection > /tmp/edu27-diagnostic-input.jsonl
```

The first script recomputes the spatial results for all 12 families and checks the reviewed file digest. It checks the underlying computations, leaving the wording for human review. The second script checks the exact training and diagnostic files against [selection.json](../selection.json), checks both new question files and rejects prompt matches after Unicode normalization, case folding and removal of punctuation, symbols and whitespace. A clean check still allows conceptual similarities. Send only the prompt to the model and use the ID to join responses. Keep the public reference answers and rubrics out of the model context.

## Compare two checkpoints

1. Collect one answer per ID from the original Qwen3.8-27B and one from the reloaded candidate. Use the same chat template, generation settings, context and answer limit. Keep a record of both model identities and any truncated or missing replies.
2. Hide model identity, randomize left and right per pair, and grade each answer independently against its rubric. Count a pass only if all required conditions hold. Count missing answers as failures and report them separately. Resolve ambiguous cases with a second reviewer, keeping the original marks.
3. Report passes and the paired changes from fail to pass and pass to fail. Show each subject separately, with a language breakdown for spatial questions. Separate the new results from the original diagnostics. Report counts for related families so that many small variations cannot hide a weakness.
4. Keep this supplement out of training. The examples are public and related families are correlated. Use separate, private, previously unseen items for any promotion decision.

# Eight-distractor held control for visual-history imagination

The existing compact #568 held panel has three frames in every row. This
**evaluation-only** extension preserves all 780 selected rows, source worlds,
questions and answers, and inserts eight distinct clean photographs from
other held worlds between the two marked frames and the final photograph.
It tests longer cue retention and noncommutative imagined transformations
with the same required answer. Keep the original gap-zero held results as
matched controls. Never put these rows, distractors, keys, or IDs into training.

There are 65 source worlds and 390 opposing-answer pairs (780 rows). This
is **not 65 new independent worlds** or a new statistically independent panel:
the gap-zero and gap-eight variants share the same target worlds, and all
distractor photographs come from the same already-held pool. Report paired
differences by target world, not 1,560 independent draws. The deterministic
cyclic schedule over sorted world IDs gives each world eight different other
held clean photos, and every world is a distractor exactly eight times.
All 12 cells in a world receive the same distractors in identical order;
the first two marked frames, last frame, question and answer are unchanged.

## Materialization
Resolve each row ID against the exact compact-parent #568 held input/key
records. Given its original three frames `f0,f1,f2`, use
`f0,f1,d0,...,d7,f2`. Keep frame_pack=held, preserve the question verbatim
and store the gold separately. Use the existing pinned #521 frame resolver
for each frame ID; only the ordered 11 actual images and question are visible
to the model. The selection JSONL and manifest are transport metadata, not
model inputs. Do not modify the existing #568 train or short held files.
Native integration and actual GPU fit remain separate work.

## CPU verification
The C++23 generator uses the exact pinned source files (required hashes in
MANIFEST.json). Decompress inputs, keys, train inputs and held frame table
first, and build with standard nlohmann JSON headers:

```sh
g++ -std=c++23 -O2 -Wall -Wextra -Werror gap8.cpp -o gap8
./gap8 held-inputs.jsonl held-key.jsonl held-diagnostic-selection.jsonl held-frames.jsonl train-inputs.jsonl gap8-selection.jsonl
```

Two runs were byte identical. An independent audit verified all 780 eleven-frame
sequences, 390 opposing pairs with identical question and distractors/final
frame, distinct marked cue ordering, exact source answers, no train-frame
overlap, and clean distinct other-world distractors. This verifies dataset
structure only, not pixel rendering, token limits, or trained Qwen performance.

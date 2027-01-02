# Balanced compact visual-history imagination curriculum

This is a selection, not a second training bank or a new evaluation set. The
only source is the exact Lab_Train #567 parent: 8,208 training rows and 3,120
held diagnostic rows. It retains one complete physical contrast group per
world: two cue histories, each rendered in English/Ukrainian and all three
operation sequences (mirror then rotate, rotate then mirror, undo last
rotation). All 231 train and 65 held source worlds remain represented.

Train: 2,772 rows in 231 blocks of 12. 228 worlds have foreground/absence
contrasts; the three remaining pilot worlds distinguish two genuine foreground
targets. 1,404 positive and 1,368 absence rows. Held diagnostic: 780 rows in 65
blocks of 12, 390 positive/390 absence. No held rows in train. This is not a
new independent held set and must not be used as such.

Selection is deterministic: prefer the available foreground/absence contrast,
then stable hash of the group, not model outcomes. For every selected pair,
same final frame and question, different cue history and different answer;
EN and UK have matching actual frame histories and answer bytes. C++23
GCC14.2 -Wall -Wextra -Werror built and selected all source worlds; a second
run was byte-identical. An independent Python audit resolved each selected ID,
verified all 12 cells and pairs per world, uniqueness, exact keyed answers
and counts. Only ID selections are published; native loader must resolve
them against exact pinned parent inputs and keys, keep gold separate, and
preserve world blocks.

## Suggested initial practical dose

At two picture examples per optimizer update, one full selected world takes
six updates with one picture per microbatch. A 2,000-update feature phase can
cover the selected 2,772 history/imagination examples and all 268 static
semantic training examples (#566) once, leaving 960 of 4,000 picture draws
for a second pass or other verified visual data. At one per update it needs
at least 3,040 updates for this coverage. This is planned row exposure, not
measured GPU capacity, answer token exposure or a mandatory quality gate.
Do not concatenate histories blindly into one oversized forward. Sample
pairs together when feasible; preserve their source order/identity in receipts.
Use the full #567 train pack for additional continued training.

Stage C normalizes each stream's CE by its own supervised tokens. Row/token
percentages are exposure, *not* objective weights. Keep bank/replay at their
current compatible coefficients and independently account for scene and picture
weights, auxiliary geometry, specialist loss and actual gradient norms; verify
language/reasoning on the fixed independent panel. Do not infer 30% visual
gradient contribution from 30% visual target tokens. Fit and retained checkpoint
tests are separate. No model, runtime, queue or default change.

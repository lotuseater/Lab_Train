# Ordered point recall on photographs

With Python 3.11+ and Pillow 13.0.0, run
`python3 photo-history.py /tmp/photo-history --gap 8` in this directory.
Use a new output directory each time. The generator verifies the #467
manifest and every consumed training file. Source photographs, masks,
attribution, licenses and splits are unchanged. See [credits](ATTRIBUTION.md).
Generated images add a concentric point marker and gray letterbox. Keep the
original credits with any derived frames. No downloaded or held examples
are needed to build this diagnostic.

## Contract

Read aligned inputs and targets separately. Only decoded RGB in the given
order and the final question may go to the model. Frame keys index PNGs by
RGB hash. Never pass keys, row ordinals, file paths, pairing or gold answers
to the model. Reset all state between rows. Do not add a final point.
The output mask uses the original unpadded image coordinates of #467.
Use the original source mask for evaluation, reversing the letterbox when
necessary. The first two frames show two different supplied points on one
photo. The last frame is its unmarked version. Earlier versus later wording
is balanced. Both orders appear with identical questions and suffixes,
so a deterministic suffix-only predictor cannot get both exact answers.
It may still guess a frequent answer. Score both-correct, anchor and instance
selection, IoU, boundary F1 and explicit absence separately.

This is a wiring diagnostic on 33 training photos. Its 252 pairs (504 rows,
120 absent) include translations and reused targets. Count by photo.
Gaps count intervening images, not tokens. At 64, distractors repeat.
Measure actual post-preprocessing distinguishability and retained tokens
before claiming an out-of-window test. No unseen-source claim is possible.

For matched memory evaluation keep pixels and questions fixed. Compare
the model's own state against withheld state, paired opposite-order state
and a same-state clone. Keep raw context visibility identical in all arms.
Report any history visible to direct attention. A donor swap should move
the answer toward the donor, while cloning should leave it unchanged.
Use separate source-disjoint worlds to select or qualify a model.

[CPU check](https://github.com/lotuseater/Lab_Train/actions/runs/53142134370) verified gaps 0, 8 and 64, with 114 distinct decoded RGB frames per build.

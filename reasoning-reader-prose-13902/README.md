# Train-only prose and predicate-transfer extension

This is a separate candidate after [#527](https://github.com/lotuseater/Lab_Train/pull/527) and [#6554](https://github.com/lotuseater/probabilistic-learning-lab/pull/6554). It preserves the exact 40,810-row #527 train prefix and appends the original 576 #525 training rows and 72 newly authored prose rows. The complete train stream has **41,458 rows**. The materializer retrieves the existing #525 gzip member by its pinned Git commit instead of duplicating that corpus. The checked-in gzip contains only the new prose.

## Authored data

[worlds.txt](worlds.txt) contains 24 separately authored worlds across 11 ordinary domains, half English and half Ukrainian. Each has three counterfactual versions. A single reported fact changes while the other statements and final question stay identical. One answer follows a positive derivation, one follows an explicit denial, and one remains unknown. There are 24 examples of each class. The known conclusions take two to five rule applications and include conjunctions and negative consequents. Names and short status labels are Latin-script so the current Native reader can point to both operands in Ukrainian sentences. Prompts use prose around these names and labels.

Each row has statement and question byte boundaries, a full formal record for input supervision, and a canonical true, false or unknown target for free decoding. An English or Ukrainian answer marker ends the prompt. No choices, gold records or proof-depth metadata appear in the prompt. Keep all three versions of a world together for checks. The independent Boolean valuation oracle agrees with minimum-step forward derivations. It also checks every #525 training label.

## Readback and dose

| Added member | Rows | Prompt tokens | Base answer tokens | Native hint activation |
| --- | ---: | ---: | ---: | --- |
| #525 train | 576 | 21,620 | 576 | 384 rows, including 192 plain-scope and 288 overlapping local-pointer rows |
| Authored prose | 72 | 13,522 | 72 | 0 rows |

The deployed 2B and 9B tokenizers are byte-identical. The 72 authored prompts round-trip exactly, have no token-ID collisions, and range from 138 to 250 tokens. Pinned #6548 Native B2/C readback accepts all 41,458 rows with zero skips. The Native exact executor accepts all 648 appended answers. Zero activation on the new prose leaves the reader's host features and formal/free-answer targets as the learning path. Performance on held prose has yet to be measured.

The new prose is 0.17% of rows in the full bank. The entire append is 1.56%. These are corpus fractions. Measure sampled and applied dose separately before drawing conclusions about a later run. For comparison, report complete counterfactual pairs and free prose answers on the existing independent held panels, separately from the short #525 controlled frames and from gold-record execution.

## Materialize a private copy

From the Lab_Train root:

```sh
dir=reasoning-reader-prose-13902
tmp=$(mktemp -d)
python -B "$dir/build.py" --repo . --out "$tmp/pack" \
  --private-bank "$tmp/bank" --copy-legacy-eval
diff -qr "$dir/data" "$tmp/pack"
```

The builder verifies the #527 prefix hash before appending. It checks exact world, ID, prompt and named-formal disjointness against the prior train bank and 16 pinned held files. All #518/#520/#525 held rows and the independent G3 prose remain outside the training stream. The optional evaluation copy contains only the original #397 files. See [MANIFEST.json](data/MANIFEST.json) and [QUALIFICATION.json](QUALIFICATION.json) for pins and measured readback. The shared loader audit program is in #527. This candidate has its own digest and still needs separate Native catalog admission and B2→C parent matching.

# Shared effects and explaining away

This text-only held panel covers BOARD 9919, 9930 and 10126. In each
scenario two independent binary causes lead to one shared binary
effect. The prompt states the priors, the four conditional effect rates
and whether the effect occurred. The answer gives the two reduced
probabilities for the second cause, conditional on the observed effect
and on the first cause being absent or present. A third line compares
the two probabilities. When the second probability is lower, the first
cause explains away some of the evidence for the second cause.

The 576 prompts cover 72 numerical worlds. Every world has English and
Ukrainian versions, effect present and absent, and two variants that
exchange the first cause's conditional table rows. Each of the three
directions has 192 rows, 96 per language. The table exchange preserves
the prompt word and number multiset. All 288 exchange pairs have equal
pinned chat lengths. Maxima with a 64-token reply reserve are 283 in
English and 354 in Ukrainian. A second oracle parses the displayed
tables and enumerates the results of three independent 20-ticket draws.
It agrees with rational Bayes calculations on every prompt.

Ignoring the effect and repeating the prior gets 0/576 exact rows.
Conditioning on the effect while ignoring the first cause gets 192/576
exact rows and 96/288 pairs. Both shortcuts get 0/72 complete worlds.
Predicting an equal probability for every item gets 192/576 direction
labels. A complete world requires all four variants in both languages.

The audit compares IDs against the #242 CE selection and scans
normalized full prompts and contiguous 12-word windows in the pinned
topics21 replay corpus and listed probability banks. It found zero ID,
group, exact prompt or window matches over 137,380 named rows,
118,467 with prompt text. The scan measures lexical overlap in these
sources. [Audit and exact source pins](AUDIT.json)

Feed only the held input to the model. Pass JSONL rows containing
`id` and the full literal `answer` to the scorer. Resample whole worlds
to preserve bilingual and counterfactual pairing. This release is
independent of CE and intended for the full text route. Native formal
evaluation of a shared effect awaits support for two parents.

```sh
python -B panel.py build --out /tmp/shared-effect
python -B -m unittest -v
python -B panel.py score --predictions raw-replies.jsonl
python -B audit.py --tokenizer /path/to/tokenizer.json --template /path/to/chat-template
```

[Manifest and exact held pins](data/MANIFEST.json)

## Shortcut matches and training exposure

For BOARD 10178, `shortcut_matches` gives counts by gold direction.
The fraction-pair count compares the two fractions. A full match also
requires the localized comparison word. The full-match share uses all
submitted replies, including malformed ones. Missing replies are
excluded from this denominator, and a cell without replies has a null
share. The separate incorrect-match count excludes correct replies
that happen to match the shortcut. Conditioning only on the effect
gives the gold answer on all 192 same-direction rows.

Use `--arm NAME --evidential-training seen --training-receipt RECEIPT`
for an arm with documented exposure to evidential items. Use `unseen`
with a receipt documenting its absence. The default `unknown` covers
arms without confirmed exposure information. The report carries the
supplied provenance. Comparisons require actual replies and matched
training receipts.

[Held table–prose transfer on fresh worlds](transfer/README.md)

# Shared effects in tables and prose

This held-only companion uses 36 new numerical worlds. Each one is told
in Ukrainian and English, with the effect present or absent and with
both variants of the conditional rates. Every variant has a table and
a prose rendering with identical priors, evidence, question wording,
output format and gold answers. Only the presentation of the four rates
changes. There are 576 prompts and 288 matched table–prose pairs.

Both surfaces have 96 higher, 96 lower and 96 same answers. New worlds
exclude #342 numerical signatures under binary state relabeling, even
when the prior of the already-observed cause is ignored. Direct rational
Bayes and independent ticket enumeration of the information parsed from
each prompt agree on every answer. The lexical check across 137,956
named rows, including 119,043 with prompt text, found no exact prompt or
12-word overlap. [Qualification](QUALIFICATION.json)

In a given language and surface, the two rate-swap variants preserve
the word and number multiset and chat length in all 288 cases. Prose
and table lengths differ. Maxima with the same 64-token reply reserve
are 282 versus 258 tokens in English and 412 versus 347 in Ukrainian.
The paired comparison measures presentation effects, including any
effect of the additional prose tokens.

Feed only the held input to the model. Score raw answers joined by ID.
The scorer reports paired both, table-only, prose-only and neither
outcomes by language, along with the original shortcut diagnostics
by surface. Keep all 16 items from a world together in uncertainty
estimates. Retain the original #342 assessment independently.

```sh
python -B prose_transfer.py build --out /tmp/shared-effect-transfer
python -B prose_transfer.py score --predictions raw-replies.jsonl
python -B -m unittest -v
python -B qualify_transfer.py --tokenizer /path/to/tokenizer.json --template /path/to/chat-template
```

[Manifest](MANIFEST.json)

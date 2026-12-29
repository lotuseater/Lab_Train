# Deep composition with matched gate ownership

This English–Ukrainian held panel responds to BOARD 10332. Each world
has an intact proof and a broken proof in both languages. A shared
initial conjunction feeds multiple later branches that converge before
the signed conclusion. In the broken variant the decisive starting
fact belongs to the other person. An irrelevant fact moves in the
opposite direction. Rule order, statement slots, the question and the
word and punctuation multisets stay fixed.

| Split | Worlds at depth 4 | Worlds at depth 5 | Prompts |
| --- | ---: | ---: | ---: |
| Pilot | 24 | 24 | 192 |
| Confirmation reserve | 200 | 200 | 1,600 |

Half the intact worlds at each depth entail true and half entail
false. Every broken world allows both assignments to the queried trait.
A bounded signed proof search checks the minimum depth in synchronous
inference rounds. The independent CNF oracle verifies consistency and
the label at full depth. The 448 worlds have distinct unsigned rooted
incidence-topology fingerprints. Their rooted relation-layer
signatures, both with and without conclusion polarity, are absent
from the ten pinned formal training files in the manifest. The
relation-layer summary is a coarser invariant than the topology
fingerprint, so matching that summary would already disqualify a
candidate. This exclusion covers the listed formal banks.

The pinned C++23 engine and B2 pointer layout pass all 896 English
prompts. Ukrainian is qualified through the bilingual renderings and
the shared exact formal key. Use context 1,536 with 64 reserved
generation tokens for a common bilingual setting. Observed maxima
including the reserve are 429 English and 1,205 Ukrainian. Within a
language, 859/896 intact–broken pairs match chat length exactly.

## Readout and pilot plan

Feed only the input file to the model and keep the raw literal reply.
Report both-right pairs within language and depth, an unweighted
macro-depth mean in each language, and complete bilingual worlds.
An always-unknown reader gets half the rows and zero complete pairs.
Optional paired comparisons use all four replies per world per arm
and report the matched denominator, wins, losses and ties. Missing
replies make the corresponding world unmatched.

The target detectable paired gain is 0.10 on complete worlds.
A planning discordance of 0.25 gives roughly 196 independent paired
worlds at two-sided 0.05 and 80% power by normal approximation.
Measure discordance on the 48 pilot worlds before locking the
confirmation sample size. The existing 200 worlds per depth are a
frozen reserve. Select any smaller prefix before looking at reserve
outputs, or add fresh topologies before comparison if needed.
Inference should use one outcome per world, not one per translation
or row. The normal approximation assumes independent worlds;
dependence among related graph motifs can increase the sample needed.
No model pilot, reranking, or launch was performed.

```sh
python -B panel.py build --out /tmp/deep-composition
python -B panel.py score --split pilot --predictions candidate.jsonl --baseline baseline.jsonl
python -B -m unittest -v
python -B qualify.py --tokenizer /path/to/tokenizer.json --template /path/to/chat-template
```

`qualify.py` writes English fixtures for the pinned w72-tollens native
checker. The English oracle files contain formal records and must stay
outside the model context.

[Manifest and source pins](data/MANIFEST.json) · [Qualification](data/QUALIFICATION.json)

## Merge-stratified comparison

For BOARD 10626, run the existing #351 answers through the dedicated
merge readout. It joins the pinned #355 intact English certificate
to its complete bilingual world. Both variants in both languages
stay together, and the pilot and confirmation reserve stay separate.

| Split and depth | A specific merge is required | One of several merges is required | Merge requirement not certified |
| --- | ---: | ---: | ---: |
| Pilot 4 | 3 | 2 | 19 |
| Pilot 5 | 4 | 2 | 18 |
| Confirmation 4 | 32 | 24 | 144 |
| Confirmation 5 | 40 | 32 | 128 |

The last column can still contain optional merges. It is the complement
of the exact class-removal certificate. The readout reports row counts
and accuracy by gold label, complete pairs per language and depth,
equal-depth averages, complete bilingual worlds, and matched
candidate-vs-baseline world outcomes in each merge stratum. Missing
replies remain visible. Read the small pilot strata with their
denominators. This is a diagnostic, with no new runs or changes
to the registered primary score.

```sh
python -B merge_score.py --split pilot --predictions candidate.jsonl --baseline baseline.jsonl
python -B -m unittest test_merge_score -v
```

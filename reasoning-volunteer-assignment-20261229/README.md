# Volunteer assignment with swapped permissions

This fixed held diagnostic presents a school workshop with five stations and five volunteers.
Every station needs one eligible volunteer and each volunteer can work at most one station.
The same question asks for the number of complete assignments, the set of volunteers who
can staff a specified station in at least one complete assignment, and a certificate.

The **384 prompts in 96 worlds** cross Ukrainian and English with two arms.
Each arm changes two station-to-volunteer permissions by a reciprocal swap. The question,
listing order, per-person and per-station permission counts, and multisets of words,
numbers and punctuation are fixed within a pair. Each of the three strata has 32 worlds:

| Stratum | What changes in the pair |
|---|---|
| Feasibility | A complete assignment is possible on only one side. |
| Candidates | Both sides permit a complete assignment, and the possible volunteers for the queried station differ. The total may also change. |
| Count only | Both sides permit a complete assignment, and the candidate set stays fixed while the number of assignments changes. |

Any deterministic method restricted to degree counts or to the token multiset can get
at most **64/128 complete rows and 0/64 complete pairs in each stratum**. Such a method
has the same input features across each pair, whose required counts or candidate sets
disagree. This is an upper bound for the stated features.

The builder enumerates all permutations and independently reparses the visible prompt
and uses a used-volunteer bitmask recurrence to recalculate the total and each candidate.
It also exhaustively checks whether a subset of stations has fewer eligible volunteers
in its union than its size. Such a subset certifies impossibility by Hall's theorem.

The scorer checks the entire three-line response. It accepts any permitted bijection
when feasible, or any valid Hall-deficient set when infeasible. Candidate and certificate
ordering is immaterial. It reports each field, complete rows, both arms correct and
complete bilingual worlds. Use worlds as the uncertainty unit. Score the raw completion
as emitted and record early termination and formatting separately in model runs.
The scorer measures a structured certificate produced in generation. It does not grade
unrestricted prose or require an enumeration transcript.

Send only the prompt and keep the evaluator key out of CE. The audit uses the frozen #242
overlap screen on 213,859 prior rows with zero collisions. It covers the frozen CE file, its pinned source rows and selected newer held and
training files. It checks IDs and lexical overlap under the existing pilot heuristic,
which cannot rule out semantic overlap. All 192 pairs have equal prompt lengths under the
pinned Qwen3.5-9B tokenizer and chat template with thinking disabled. All prompts fit
512 tokens with a 64-token response reserve. Maxima with reserve are 349 EN and 434 UK.
[Qualification and source hashes](QUALIFICATION.json)

The panel is original synthetic CC0 material in one civilian scenario and one prompt
register per language. It is held-only and complementary to general-language and proof
panels. It gives no model scores or training-volume estimate, and tokenizer fit was checked
only with the pinned 9B configuration. [Dataset manifest](data/MANIFEST.json)

```sh
python -B -m unittest discover -s reasoning-volunteer-assignment-20261229
python -B reasoning-volunteer-assignment-20261229/score.py \
  --key reasoning-volunteer-assignment-20261229/data/held-key.jsonl.gz \
  --predictions predictions.jsonl
```

Predictions use JSONL records with string fields `id` and `answer`. Build in a new
location with `python -B reasoning-volunteer-assignment-20261229/build.py --out DIR`.
The audit requires the pinned CE source archive, the frozen CE file, the tokenizer
and chat template. See `audit.py --help` for the arguments.

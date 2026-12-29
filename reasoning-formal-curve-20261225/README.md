# Formal-v1 told in 3, 6, 12 and 24 taught wordings a slot · 25 December 2026

The questions of `reasoning-formal-20261222` (formal-v1: logic, looking ahead with chances, counting), told again with fewer or more of lessons' own sentence templates, for a curve of how well the input glue reads held wordings against the number of wordings it learned from (Learning Lab #440; stage C p2 on the 2B reads held wordings at .76 a sentence and .23 a problem; literature note 154: the number of distinct templates matters).

| Folder | Taught templates a slot | Held templates a slot |
|---|---:|---:|
| `w3` | 3 | 6 |
| `w6` | 6 | 6 |
| `w12` | 12 | 6 |
| `w24` | 24 (all) | 6 |

Each folder holds `train` (20,000), `shown` (8), `dev`, `long` (256 each) in its taught templates, `words` (256) in the held ones, and `digits` (85): dev's counting rows with every number times 1000, in taught templates, so only the length of the numbers is new.

Two larger held sets, byte-identical in all four folders, on the 768 problems no training row holds (dev, words and long):

- `held_all` (768): told in lessons' 6 held templates a slot, so a curve reads ~800 whole problems (literature board 2698: seed noise sets the ceiling past ~800 rows; 3 seeds an arm).
- `other` (768): told in another writer's templates, `wordings-gemini-en.json` (writer `model:gemini-4-neon`, 24 a slot with rewrite axes; Lab #2411), all but six the coordinator set aside on reading (c_lose 7, 11, 12, 15, 20 name a kind of item; c_give 19 names the two by order; board 2692).

`REVIEW.md` shows every template of both files rendered with one problem's values, by slot, for a reader to check who acts, who receives, which way a rule goes, negation and the number (Hope 2702). Its polarity flags mark negative-slot templates without a negation word and positive ones with one; the seven flagged in lessons' file are double negatives or answered questions that state the record ("Pavel is far from naive", "Would you say Pavel is naive? No."). The problems, their statements, formal text and answers are formal-v1's, row for row; only `prompt`, `statement_ends` and `question_end` change, and `wording` records each sentence's slot, template and axis.

- **Nested and paired.** One seeded order per slot (seed 0): w3's templates are the first 3 of w6's, w6's of w12's, and so on. The held set is lessons' own 6 a slot, the same as formal-v1's `words` split; every folder's `words` file is byte-identical, so runs on different folders read the same held rows.
- **Wordings.** `tools/lab-jobs/kinds/glue-net/code/wordings.json` in the Lab (writer `deepseek-v4.1-flash`, the same as formal-v1); `WORDINGS.json` in each folder lists the taught and held templates with their indices.
- **Made by** the Lab's C++ `build_formal_wordings_bank` (`tools/lab-nn`, `labnn/reasoning/formal_wordings.h`):
  `build_formal_wordings_bank --bank reasoning-formal-20261222/data --wordings wordings.json --out wN --taught N --held 6 --seed 0 --digits 1000 --held-all 1 --other wordings-gemini-en.json --other-exclude 'c_lose:7,11,12,15,20;c_give:19' --review REVIEW.md` (the train, shown, dev, words, long and digits files are unchanged by the two added options).
  Every row written is checked by the Lab's exact engine (the formal text gives the recorded answer) and grounded (every name, trait and number of the formal text is in the new prompt). Licence: Lab-generated.

`sha256` of each file: `sha256sum */*.jsonl.gz`.

## `w12c`: w12 with taught forms that break the polarity cue (added 25 December, evening)

The review (Lab board 2926) read stage C's held-wording misreads by form: every taught r_if and r_fact form is free of negation words and every r_ifnot form has one, so a reader can take polarity from a single word, and the held forms where that cue points the wrong way fail (r_if 'There is no X person without Y' 2/45; r_not 'Would you say W is T? No.' 1/19; ch_base 'There are 10 cases, and in k of them...' 0/21). `w12c` is `w12` plus 30 taught templates, six for each of r_if, r_ifnot, r_fact, r_not and ch_base, in `wordings-cue-breaking-en.json` (writer `reasoning-agent`): positive statements with a negation word, negative ones without, a question answered both ways, the conclusion told first in both polarities, base chances told with the total first. None repeats a template of lessons' file or of the other writer's file (checked case-blind).

They are added outside the seeded choice (`build_formal_wordings_bank --extra`), so w12's 12 taught templates and every held set stay: `words`, `held_all`, `other` and `digits` are byte-identical to w12's, and a B2 or stage C run on `w12c` is paired with the same run on `w12`. In `train`, about a third of the sentences of those five slots use an added template (8,568 of 20,000 rows hold at least one; those rows name the writer in `wording.extra_writer`). `REVIEW-extra.md` renders every template with one problem's values.

Made by: `build_formal_wordings_bank ... --out w12c --taught 12 --held 6 --seed 0 --digits 1000 --held-all 1 --other wordings-gemini-en.json --other-exclude 'c_lose:7,11,12,15,20;c_give:19' --review REVIEW-extra.md --extra wordings-cue-breaking-en.json`. Every row checked by the exact engine and grounded, as above.

## `w12m`: w12 with minimal pairs that break the polarity cue, at a higher dose (added 25 December, night)

Literature note 166 measured w12c's train: the one-word rule "a negation word means a negative statement" still gives the polarity of .79 of its logic statements (w12: .99). `w12m` raises the dose and adds minimal pairs (Kaushik et al. 2020): `wordings-minimal-pairs-en.json` (writer `reasoning-agent`) holds w12c's 30 forms, one r_if form replaced (review, board 2951: "{trait2} holds for everyone who is {trait}." was a held form of the other writer less one word; now "{trait2} is never missing in someone {trait}."), and 14 twins, each the same frame at the opposite polarity (for example r_if "No one who is X fails to be Y." beside r_ifnot "No one who is X manages to be Y."). With `--extra-share 0.75` a sentence of r_if, r_ifnot, r_fact, r_not or ch_base uses an added form three times in four. Note 166's probe on this train: the one-word rule .651 (w12c .792), the bag-of-words slot reader .808 (w12c .884, w12 .972).

`words`, `held_all`, `other` and `digits` are byte-identical to w12's and w12c's, so runs on w12, w12c and w12m pair as a dose curve. `w12m/REVIEW-minimal-pairs.md` renders every template with one problem's values; its polarity flags on the added forms are by design.

Made by: `build_formal_wordings_bank ... --out w12m --taught 12 --held 6 --seed 0 --digits 1000 --held-all 1 --other wordings-gemini-en.json --other-exclude 'c_lose:7,11,12,15,20;c_give:19' --review REVIEW-minimal-pairs.md --extra wordings-minimal-pairs-en.json --extra-share 0.75` (Lab #2527). Every row checked by the exact engine and grounded, as above.

## `w24g`: w24 plus a second writer's templates, taught (added 26 December)

formal-v1 and `w24` teach the same 24 templates a slot (lessons' whole taught list; `w24`'s `train` is formal-v1's set told again), so "train on w24" adds no wording variety beyond formal-v1. Stage 3's long run (4000 more updates on formal-v1) gave no held-wording gain and read logic statements worse (Lab board, review), so the open question is whether variety, not dose, helps the input glue read held wordings. `w24g` keeps lessons' 24 taught templates and adds the second writer's (`wordings-gemini-en.json`, writer `model:gemini-4-neon`) as taught extras (`build_formal_wordings_bank --extra`): every taught template of a slot is as likely, so about half of a taught sentence's templates are the second writer's.

What was left out of the second writer's 24 a slot (`w24g/gemini-extra-en.json` lists each with its reason):

- the six the coordinator set aside on reading (c_lose 7, 11, 12, 15, 20; c_give 19; board 2692), as for `other`;
- nine that are, word for word, one of lessons' taught templates (the builder refuses a template given twice);
- 15 whose words are close to one of lessons' six HELD templates of the slot (token Jaccard >= .70, placeholders as tokens; for example c_give "From {who} to {other} go {n} of them." against the held "To {other} go {n} of them, from {who}."), so that `words` and `held_all` stay held.

`words` (bb07c688) and `held_all` (e333617a) are byte-identical to every other folder's, so a run on `w24g` pairs row for row with runs on `w3`...`w24`, `w12c` and with formal-v1's stage C rows read on a w-bank. `other` is not written: the second writer's templates are taught here, so they are no held set for this folder. `REVIEW.md` renders every template with one problem's values.

Made by the Lab's C++ `build_formal_wordings_bank` (main of 26 Dec): `--bank reasoning-formal-20261222/data --wordings wordings.json --extra w24g/gemini-extra-en.json --out w24g --taught 24 --held 6 --seed 0 --digits 1000 --held-all 1 --review REVIEW.md`. The same command without `--extra`, with `--other`, gives `w24` byte for byte (checked: all seven files). Rows: train 20,000, shown 8, dev, long, words 256, digits 85, held_all 768.

## A third writer, and `w24g/other`: a held set for systems taught on `w24g` (added 27 December)

`w24g` teaches both earlier writers, so it had no second held set. `wordings-gluetrain-en.json` (writer `agent:gluetrain`, the Lab's integration agent; English) holds 30 new templates for each of the 14 slots, 420 in all; none repeats a template of lessons' file or of the second writer's (compared without case and punctuation). Two files are cut from it by the rule `w24g/gemini-extra-en.json` uses (token Jaccard >= .70, placeholders as tokens):

- `gluetrain-held-en.json`: the 272 templates that are not near any taught template of `w24g` (lessons' 24 a slot and the second writer's taught ones); 6 (`q_chance`) to 27 a slot. The 148 dropped are listed in the file with the template each is near. This is the held writer of `w24g/other.jsonl.gz`.
- `gluetrain-extra-en.json`: the 399 templates that are not near one of lessons' six held templates of the slot, for a later bank that teaches a third writer (72 a slot); the 21 dropped are listed. No bank teaches them yet, and a bank that does must not be read on `w24g/other`.

`w24g/other.jsonl.gz` (768 rows, sha256 `66c564edf15f52da89efcc5cb6e01f4c75661cc46f4fbf0dcde31cba4edf61c9`): the problems of dev, words and long, none trained on, told in the 272 held-use templates. Every other file of `w24g` is byte for byte what it was (`train` 98947e14, `words` bb07c688, `held_all` e333617a): the builder was run again with `--other`, so `WORDINGS.json` gains its `other` entry and `REVIEW.md` the third writer's templates rendered by slot. Every row is checked by the Lab's exact engine and grounded, as for the other folders.

`build_formal_wordings_bank --bank reasoning-formal-20261222/data --wordings wordings.json --extra reasoning-formal-curve-20261225/w24g/gemini-extra-en.json --other reasoning-formal-curve-20261225/gluetrain-held-en.json --out w24g --taught 24 --held 6 --seed 0 --digits 1000 --held-all 1 --review REVIEW.md`

A first reading by the writer of every rendered template (`w24g/REVIEW.md`) rewrote 36 whose grammar broke at a count of 1 ("1 more come", "a 8 in 10 chance"). An independent reader (the Lab's Hope agent, board row 6099) then read all 274 held-use templates as rendered and flagged ten: two conditionals that did not bind the same person ("Show me someone patient and I will show you someone polite"), two chance rules that read as cause or as a change in time ("makes", "becomes ... as soon as"), two that called a probability "odds", three statements with "always" or "never" about one person, and a loss that need not end possession ("ruins"). All ten were rewritten the same day, before any run had read the split (second version, `other` sha256 `c0acc086...`). The same reader then read the eight rewritten held examples (board row 6161): six were faithful, two still open to another reading ("is not to be described as naive" as a ban on saying it; "leaves 3 of them behind for good" as still owning them). Both were rewritten to the reader's own wording ("Naive is an incorrect description of Pavel.", "After that, Tilda has 3 fewer of them."); the files here are the third version. The first two `other` files (`53eab83f...`, `c0acc086...`) were read by no run; the second was the Lab's pin for a short time on 27 December before any row named the split. The builder's review marks the new negation with its polarity flag because it has no negation word: that is the reader's wording, kept on purpose. The reader's coverage is one rendering of each template, not every substitution. Not done: a Ukrainian file. Small slots in the held file (`q_chance` 6, `q_logic` 11) follow from the rule: a question that must name its answer's form shares most of its words with every other.

## `w72`: w24g plus the third writer's far templates, taught (added 27 December; a candidate for the curve's next point)

The frozen-host curve had not flattened at 24 templates a slot (held wordings, statements right: .44, .48, .65, .72 at 3, 6, 12, 24), and the point at 48 (`w24g`) is queued. `w72` is the bank for the point after it: lessons' 24 a slot, the second writer's taught ones (`w24g/gemini-extra-en.json`) and the third writer's 399 that are far from lessons' held six (`gluetrain-extra-en.json`), 70 to 78 a slot. `w72/extra-en.json` is the two extra files joined in that order, no template given twice; the builder takes one `--extra`.

`words` (bb07c688) and `held_all` (e333617a) are byte-identical to every other folder's, so a run on `w72` pairs row for row with the whole curve. `train` (08b7d3d9), `dev` (21a0dc07), `long` (0b629f29), `digits` and `shown` are its own (the third version, after the rewrites above; the earlier `train` files were b597886e and 004a1011, read by no run). **No `other` yet, and `w24g/other` is not a held set for it:** the third writer is taught here. Its own held writer has to be a fourth (asked of the Lab's helper agent, board 6095).

Every row passed the exact engine and the grounding check in the builder. The third writer's templates were read by their writer and, for the 274 of the first held-use file, once by an independent reader (above); the taught-only ones among the 399 were not read independently.

`build_formal_wordings_bank --bank reasoning-formal-20261222/data --wordings wordings.json --extra reasoning-formal-curve-20261225/w72/extra-en.json --out w72 --taught 24 --held 6 --seed 0 --digits 1000 --held-all 1 --review REVIEW.md`

### A held writer for systems taught on `w72` (added 28 December)

`w72` teaches three writers, so `w24g/other` is not held for it. `gluesol-held-en.json` is a fourth writer's file (writer `agent:gluesol`, a Codex helper of the Lab; its draft is Lab pull request 3385, branch `gluesol-fourth-wordings-1227` at ad4b8082c3, git blob 7cddcfb3, the revision an independent reader re-read and accepted on Lab board 6280; whole file): 30 templates for each of the 14 slots in a deliberately formal, record-like register ("The set of {trait} individuals is contained in the set of {trait2} individuals."), written without sight of this folder's held files. By the rule used above (token Jaccard >= .70, placeholders as tokens) none of the 420 is near a taught template of `w72` (largest .67) or one of lessons' held six (largest .67). The writer revised 43 templates after an independent read (Lab board 6250). The integration agent then read all 420 once as rendered (`w72/REVIEW.md`, section `agent:gluesol`) and left three out, rewriting none: `ch_base` 10 and `ch_rule` 12 ("a ratio of {k} to ten" can be read as odds), `c_find` 3 ("1 additional units"). 417 remain.

`w72/other.jsonl.gz` (768 rows, sha256 `975ab9ecdfadb34b061dc77dcaeac131788fc885c7bbc2569f0fd680261e3bd2`): the problems of dev, words and long, none trained on, told in those 417 templates (every one used at least twice). Every other data file of `w72` is byte for byte what it was (`cmp`: train, dev, long, words, held_all, digits, shown); `WORDINGS.json` gains its `other` entry and now names `extra` by a path inside this repository, `REVIEW.md` gains the fourth writer's section. Every row passed the exact engine and the grounding check in the builder; polarity flags for this writer: none. No run has read this file.

What it measures: a system taught on 72 wordings a slot, read in a writer and a register it never saw. It is one writer, and a register chosen to be far from the taught ones, so it says nothing about ordinary prose.

`build_formal_wordings_bank --bank reasoning-formal-20261222/data --wordings wordings.json --extra reasoning-formal-curve-20261225/w72/extra-en.json --other reasoning-formal-curve-20261225/gluesol-held-en.json --out w72 --taught 24 --held 6 --seed 0 --digits 1000 --held-all 1 --review REVIEW.md`

### `w24g-o4`: the same held writer for systems taught on `w24g` (added 28 December)

The fourth writer's split depends only on the problems and the held templates: built against `w24g` it is byte for byte `w72/other.jsonl.gz` (975ab9ec). No template of the fourth writer is near a taught template of `w24g` either (its taught set is a subset of `w72`'s). `w24g-o4` therefore holds `w24g`'s own data files unchanged (`cmp`: train 98947e14, dev, long, words, held_all, digits, shown) with that split as `other`, so that a glue taught on 48 wordings a slot and one taught on 72 are read on the same 768 rows of a writer neither saw. It is a folder of its own because a bank names one `other` file, and `w24g/other` (the third writer) is already read by runs.

`build_formal_wordings_bank --bank reasoning-formal-20261222/data --wordings wordings.json --extra reasoning-formal-curve-20261225/w24g/gemini-extra-en.json --other reasoning-formal-curve-20261225/gluesol-held-en.json --out w24g-o4 --taught 24 --held 6 --seed 0 --digits 1000 --held-all 1 --review REVIEW.md`

## `w24g-f`: w24g plus frame families, taught (added 28 December; a candidate, read by no run yet)

What the 48-wordings glue still misreads on the held `words` file, read by held template from four finished frozen-host runs (Lab `docs/COMBINED-V1.md`, section 13a step 2c): of 6,964 statements 965 are wrong, and three frames hold most of them: a negative existential ("There is no {trait} person without {trait2}", wrong every time), a statement put as a question with its answer, and the "Whatever else happens, ..." line. The taught sets of `w24g` and `w72` have a question with its answer only in the question and three count slots, and a "no ..." opening almost only where it denies.

`wordings-frames-en.json` (writer `agent:gluetrain`): 60 templates for eight statement slots (`r_fact` 8, `r_not` 6, `r_if` 12, `r_ifnot` 11, `r_and` 8, `ch_base` 4, `ch_rule` 6, `c_give` 5) in four families, named in each template's `axis`: `frame-qa` (a question with its answer), `frame-neg` (double negation), `frame-nominal`, `frame-order` (the second place first). 77 were written; 17 are listed in the file as dropped by the nearness rule (token Jaccard .70 or more against a held template of lessons, of the third writer's held-use file or of the fourth writer's file), so none repeats a held template. The families were chosen after reading the failures on `words`: for a system taught on this bank `words` is a development split, and the held test is `other`.

`w24g-f/extra-en.json` is `w24g/gemini-extra-en.json` with the 60 added a slot. The bank (second version, below): `train` f2b11aa3, `dev` 95263466, `long` b2cba61c, `digits` and `shown` its own; `words` (bb07c688), `held_all` (e333617a) and `other` (975ab9ec, the fourth writer's) byte for byte those of `w24g-o4`. The builder's review sheet (`w24g-f/REVIEW.md`) flags 24 of the 60 for polarity words that do not fit the slot: that is what the double-negation and question families are; each was read by the writer as stating its record.

Second version, 28 December, after an independent read (the values agent read all 54 templates of the first version against their records, Lab board row 7877: 51 said exactly their record). No run read the first version (train 8668211f). Changed: two chance rules rewritten (a symmetric "goes along with", which lost which side is the condition, and "under the dove asleep", which is no English, are now "Given {y} {state}, the count for {x} {on} is {k} in 10." and "... in the cases with {y} {state}."); a weak denial ("Nobody would say that ...") is now "{who} is anything but {trait}."; and one cue is broken: in the first version every question of a denying slot was answered "no" and every question of a plain fact "yes", so the answer word alone gave the record. Now a plain fact is also put as a question answered "no" ("Is it false that {who} is {trait}? No.", "Would it be wrong to call {who} {trait}? No."), a denial as a question answered "yes" ("Would it be wrong to call {who} {trait}? Yes.", "Is the word {trait} wrong for {who}? Yes."), and an excluding rule as a question answered "yes" ("Does being {trait} rule out being {trait2}? Yes.", "Is it impossible to be {trait} and {trait2} at once? Yes."). "Would it be wrong to call ...?" is the same question in both slots: only its answer tells the record. Two chance templates that could be read as time or cause ("once", "makes") had been reworded before the first version.

Made by the Lab's C++ builder, which first rebuilt `w24g-o4` byte for byte:

`build_formal_wordings_bank --bank reasoning-formal-20261222/data --wordings wordings.json --extra reasoning-formal-curve-20261225/w24g-f/extra-en.json --other reasoning-formal-curve-20261225/gluesol-held-en.json --out w24g-f --taught 24 --held 6 --seed 0 --digits 1000 --held-all 1 --review REVIEW.md`

## w72m matched minimal-pair intervention

[w72m](w72m/README.md) applies the realized w12m minimal-pair dose to the same
w72 training statement positions, with the fourth-writer split kept fixed.

## Explicit person co-reference in w72

[w72-alias](w72-alias/README.md) adds local second names and role descriptions
with an exact canonical control and a matched held contrast.

## Shared name and role controls in w72 held worlds

[w72-identity-twins](w72-identity-twins/README.md) uses all 513 alias-held
source worlds to test distinct person binding and genuinely ambiguous roles.

## Historical held wording caveat

The w72 `held_all` rule “There is no {trait} person without {trait2}.”
is present verbatim as r_if template 27 in the inventory. The renderer
substitutes the two adjectives as supplied, which produces “without
wiry” for an adjective like “wiry”. Its formal record is the positive
implication. Ordinary English would read “without being wiry”. The
stranded adjective originates in the source template and the generator
renders it faithfully. Report it as its own wording stratum. Likewise,
r_if template 26, “Is someone {trait} ever {trait2}? Always.”, is a
deliberately formatted question plus answer in the source inventory and
encodes the same positive implication. Its opening “ever” can invite an
existential reading before the answer. The original author's intent
about register is unverified. [Historical measurements](https://github.com/lotuseater/probabilistic-learning-lab/pull/4983)

## w72 wording successor

[The successor](w72-successor/README.md) supplies new logic, count and
chance construction families, a broader held-transfer split, and
paired rewordings of training worlds.

## w72 chances from evidence

[The observation bank](w72-chance-evidence/README.md) adds backward
queries, forward observation controls and independent two-root controls
using the retired taught and held observation wordings.

## w72 modus tollens

[The tollens bank](w72-tollens/README.md) adds denied and affirmed
consequent twins, with a separate held control that breaks the inference
path while keeping the denial and question.

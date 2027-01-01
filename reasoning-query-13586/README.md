# Isolating the question in opposite-sign training

Companion to #475. From the Lab_Train root with Python 3.12, use two new scratch directories and the lab #6444 solve_fields executable.

    python3 -B reasoning-mix-13447/select_train.py /tmp/m100
    mkdir /tmp/query
    src="$PWD/reasoning-query-13586"
    python3 "$src/build.py" /tmp/m100/train.jsonl.gz /tmp/query/change.jsonl.gz
    python3 "$src/wording.py" /tmp/m100/train.jsonl.gz /tmp/query/word.jsonl.gz
    python3 "$src/held.py" /tmp/query
    (cd /tmp/query && sha256sum -c "$src/SHA256SUMS")
    python3 "$src/verify.py" /tmp/m100/train.jsonl.gz /tmp/query /path/to/solve_fields

Use change OR word as a replacement training bank for this experiment. Never stack them or add them to m100. Both modify exactly the same 192 of 1,024 indices. All facts, rules, order, replay indices and paired opposing rule signs are preserved. Neither arm uses held examples. These are alternatives for the reader, with no automatic changes to general training.

* change swaps the queried person on one signed view per world in both languages, alternating which view across worlds. This flips the label for the edited rows and leaves answers balanced overall. Within one world the two sign views now have the same answer, so this trades answer variation for subject variation. B2 is supervised on the records.
* word changes only wording on those indices. The trait precedes the person. All answer and formal labels are unchanged. The tested English and Ukrainian questions use different phrasing from these training questions.

fresh and reverse are evaluation only. Twelve new synthetic worlds have eight views each with two independent facts, two implications, both languages, both subjects and both signs of the first rule. The same 96 problems are rendered twice, changing only the question text and offsets. Names are disjoint from the training files. The reverse panel varies syntax as well as order. Its baseline errors motivated word, so treat the comparison as development evidence. Neither panel is an independent count of 96 worlds.

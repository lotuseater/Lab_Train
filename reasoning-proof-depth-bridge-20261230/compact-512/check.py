"""Reparse compact prompts and compare their visible facts and rules with #390."""
import gzip
import hashlib
import json
import re
from pathlib import Path

from render import PINS, inputs
from verify import CODE, FACT, QUESTION, cnf, depth, parse


def compact(text, lang):
    intro, register, *lines, question = text.splitlines()
    assert register == ("Register:" if lang == "en" else "Записи:")
    divider = lines.index("Rules:" if lang == "en" else "Правила:")
    fact_pattern = rf"({CODE}): ({CODE}(?:, {CODE})*)\."
    rule_pattern = rf"(?:With |За )?({CODE}(?:(?: and | і ){CODE})*): (not |не )?({CODE})\."
    facts = set()
    for line in lines[:divider]:
        owner, codes = re.fullmatch(fact_pattern, line).groups()
        facts.update((owner, code) for code in codes.split(", "))
    rules = []
    for line in lines[divider + 1:]:
        operands, neg, head = re.fullmatch(rule_pattern, line).groups()
        rules.append((tuple(re.findall(CODE, operands)), head, bool(neg)))
    pattern = (rf"Does ({CODE}) have ({CODE})\? Reply true, false, or unknown."
               if lang == "en" else rf"Чи має ({CODE}) код ({CODE})\? Відповідь: true, false або unknown.")
    person, query = re.fullmatch(pattern, question).groups()
    return facts, rules, person, query


def verify(source, rendered):
    pins = json.loads((rendered / "MANIFEST.json").read_bytes())
    assert pins["source_sha256"] == PINS and pins["new_worlds"] == 0
    rows = {}
    for name, digest in pins["files"].items():
        raw = (rendered / name).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == digest["sha256"]
        rows[name] = list(map(json.loads, gzip.decompress(raw).splitlines()))
        assert len(rows[name]) == digest["rows"] == len({r["id"] for r in rows[name]})
    source_rows = inputs(source)
    assert rows["held-key.jsonl.gz"] == source_rows["held-key.jsonl.gz"]
    held = {r["id"]: r for r in rows["held-key.jsonl.gz"]}
    seen = set()
    for split, name in (("train", "train.jsonl.gz"), ("held", "held-input.jsonl.gz")):
        for old, new in zip(source_rows[name], rows[name], strict=True):
            assert {k: v for k, v in old.items() if k != "prompt"} == {
                k: v for k, v in new.items() if k != "prompt"
            }
            key = old if split == "train" else held[old["id"]]
            lang = key["language"]
            facts, rules, person, query = compact(new["prompt"], lang)
            old_facts, old_rules, old_query = parse(old["prompt"], lang, split)
            original_question = re.fullmatch(QUESTION[lang], old["prompt"].splitlines()[-1]).groups()
            assert (person, query) == (original_question if lang == "en" else original_question[::-1])
            old_register = {m.groups() for line in old["prompt"].splitlines()
                            if (m := re.fullmatch(FACT[lang], line))}
            assert facts == old_register and rules == old_rules and query == old_query
            current = {trait for owner, trait in facts if owner == person}
            assert current == old_facts and new["prompt"] not in seen
            seen.add(new["prompt"])
            label, rounds = depth(current, rules, query)
            assert label == key["response"] == cnf(current, rules, query)
            assert rounds == (key["depth_cell"] if key["intact"] else None)
    return {"train": len(rows["train.jsonl.gz"]), "held": len(held), "new_worlds": 0}


if __name__ == "__main__":
    parent = Path(__file__).resolve().parent
    print(json.dumps(verify(parent.parent / "data", parent / "data")))

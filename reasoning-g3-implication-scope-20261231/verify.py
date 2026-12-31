"""Decode rendered text independently and enumerate Boolean models for each query."""
from collections import Counter, defaultdict
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import re

HOME = Path(__file__).resolve().parent
TOKEN = r"(Qov[a-z]{3})"
CONFIG = {
    "en": (r"Every indicator has exactly one of two states: (on|open) and (off|closed)\.",
           rf"In file {TOKEN}, indicator {TOKEN} is ([a-z]+)\.",
           rf"In file {TOKEN}, is indicator {TOKEN} ([a-z]+)\?",
           r"Within a file, when (.+), (.+)\.", r"Within a file, (.+) provided (.+)\.",
           rf"indicator {TOKEN} is (not )?([a-z]+)", "\nAnswer:", (("on", "off"), ("open", "closed"))),
    "uk": (r"Кожна позначка має рівно один із двох станів: (увімкнена|відкрита) або (вимкнена|закрита)\.",
           rf"У справі {TOKEN} позначка {TOKEN} ([а-яіїє]+)\.",
           rf"Чи позначка {TOKEN} у справі {TOKEN} ([а-яіїє]+)\?",
           r"У межах справи, коли (.+), (.+)\.", r"У межах справи (.+) за умови, що (.+)\.",
           rf"позначка {TOKEN} (не )?([а-яіїє]+)", "\nВідповідь:",
           (("увімкнена", "вимкнена"), ("відкрита", "закрита"))),
}


def load(path):
    return list(map(json.loads, gzip.decompress(path.read_bytes()).splitlines()))


def parse(row):
    lang = row["wording"]["language"]
    header, fact, query, front, back, atom, suffix, families = CONFIG[lang]
    prompt = row["prompt"].encode()
    heading = re.match(header, row["prompt"])
    states = heading.groups()
    family = families.index(states)
    assert len(row["statement_ends"]) == 5
    start = len(heading[0].encode())
    facts, rules, frames, statements = [], [], [], []
    for stop in row["statement_ends"]:
        assert start < stop
        sentence = prompt[start:stop].decode().strip()
        if parsed := re.fullmatch(fact, sentence):
            who, trait, state = parsed.groups()
            assert state == states[0]
            facts.append((who, trait))
            statements.append(["r_fact", {"who": who, "trait": trait}])
            frames.append(None)
        else:
            if parsed := re.fullmatch(front, sentence):
                premise, result = parsed.groups()
                reverse = 0
            else:
                result, premise = re.fullmatch(back, sentence).groups()
                reverse = 1
            antecedent, antecedent_not, premise_state = re.fullmatch(atom, premise).groups()
            consequent, explicit, state = re.fullmatch(atom, result).groups()
            assert antecedent_not is None and premise_state == states[0]
            sign = states.index(state) ^ bool(explicit)
            rules.append((antecedent, consequent, not sign))
            statements.append(["r_ifnot" if sign else "r_if", {"trait": antecedent, "trait2": consequent}])
            frames.append((sign, int(bool(explicit)), reverse))
        start = stop
    assert len(facts) == 2 and len(rules) == 3 and len({who for who, _ in facts}) == 2
    a, b, state = re.fullmatch(query, prompt[start:row["question_end"]].decode().strip()).groups()
    who, target = (a, b) if lang == "en" else (b, a)
    assert state == states[0] and prompt[row["question_end"]:].decode() == suffix
    question = ["q_logic", {"who": who, "trait": target}]
    return family, frames, facts, rules, statements, question


def models(facts, rules, who, goal):
    fields = sorted({item for a, b, _ in rules for item in (a, b)})
    found = set()
    for bits in product((False, True), repeat=len(fields)):
        assignment = dict(zip(fields, bits, strict=True))
        if all(assignment[trait] for owner, trait in facts if who == owner) and all(
                not assignment[a] or assignment[b] == expected for a, b, expected in rules):
            found.add(assignment[goal])
    return {frozenset((True,)): "true", frozenset((False,)): "false",
            frozenset((True, False)): "unknown"}[frozenset(found)]


def main():
    assignments = tuple(product((False, True), repeat=2))
    negative = {(a, b) for a, b in assignments if not a or not b}
    positive = {(a, b) for a, b in assignments if not a or b}
    assert {(b, a) for a, b in negative} == negative
    assert {(b, a) for a, b in positive} != positive
    data = HOME / "data"
    pin = json.loads((data / "MANIFEST.json").read_bytes())
    path = data / pin["file"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == pin["sha256"]
    counts, labels, groups, semantics = Counter(), Counter(), defaultdict(set), {}
    context = {}
    seen = set()
    for row in load(path):
        identifier = row["id"]
        assert identifier not in seen and row["split"] == "train"
        seen.add(identifier)
        world, variants, lang = identifier.split("/")
        sign, explicit, reverse, absent = map(int, variants)
        assert row["world_id"] == row["group_id"] == world and row["wording"]["language"] == lang
        family, frames, facts, rules, statements, question = parse(row)
        who, target = question[1].values()
        idx = next(i for i, (op, fields) in enumerate(statements) if op.startswith("r_if") and fields["trait2"] == target)
        assert frames[idx] == (sign, explicit, reverse)
        ancestor = statements[idx][1]["trait"]
        assert ((who, ancestor) not in facts) == bool(absent)
        assert row["contrast"] == dict(family=family, statement_index=idx, sign=sign,
                                       surface_not=explicit, consequence_first=reverse, unbound=absent)
        assert row["question"] == question and row["statements"] == statements
        gold = models(facts, rules, who, target)
        seq = "; ".join(f"{op}({', '.join(fields.values())})" for op, fields in [*statements, question])
        assert row["answer"] == gold and row["formal"] == f"{seq} => {gold}."
        key = world, sign, absent
        assert semantics.setdefault(key, row["formal"]) == row["formal"]
        background = [*statements[:idx], statements[idx][1], *statements[idx+1:]]
        assert context.setdefault(world, background) == background
        counts[lang, family, sign, explicit, reverse, absent] += 1
        groups[world, lang].add(variants)
        labels[lang, gold] += 1
    assert len(seen) == pin["rows"] == 4096 and len(groups) == 2 * pin["worlds"] == 256
    assert len(counts) == 64 and set(counts.values()) == {64}
    assert all(len(group) == 16 for group in groups.values())
    assert labels == {(lang, name): count for lang in CONFIG
                      for name, count in (("true", 512), ("false", 512), ("unknown", 1024))}
    return dict(rows=len(seen), worlds=pin["worlds"], crossed_cells=len(counts), per_cell=64,
                final_labels_per_language={"true": 512, "false": 512, "unknown": 1024})


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True, indent=2))

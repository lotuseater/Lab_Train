"""Parse controlled prose independently and check gold by satisfiability."""
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re

HOME = Path(__file__).resolve().parent
TAG = r"(velq[a-z]{3})"
PERSON = r"(Vexa[a-z]{3})"
RULES = {
    "en": (
        (rf"Whenever {TAG} applies, {TAG} (applies too|is excluded)\.", (0, 1, 2), "is excluded"),
        (rf"The presence of {TAG} guarantees the (presence|absence) of {TAG}\.", (0, 2, 1), "absence"),
        (rf"For every record marked {TAG}, {TAG} is (included|excluded)\.", (0, 1, 2), "excluded"),
        (rf"The {TAG} flag is (set|unset) whenever the {TAG} flag is set\.", (2, 0, 1), "unset"),
        (rf"A record (must|must not) show {TAG} if it shows {TAG}\.", (2, 1, 0), "must not"),
        (rf"Having {TAG} is (required|ruled out) for every entry that has {TAG}\.", (2, 0, 1), "ruled out"),
    ),
    "uk": (
        (rf"Щоразу, коли діє ознака {TAG}, ознака {TAG} (теж діє|виключена)\.", (0, 1, 2), "виключена"),
        (rf"Наявність ознаки {TAG} гарантує (наявність|відсутність) ознаки {TAG}\.", (0, 2, 1), "відсутність"),
        (rf"Для кожного запису з ознакою {TAG} ознаку {TAG} (додають|виключають)\.", (0, 1, 2), "виключають"),
        (rf"Позначку {TAG} (встановлюють|вимикають), щойно встановлено позначку {TAG}\.", (2, 0, 1), "вимикають"),
        (rf"Ознака {TAG} (має|не має) бути в записі, якщо там є ознака {TAG}\.", (2, 0, 1), "не має"),
        (rf"Ознака {TAG} (обов’язкова|виключена) для кожного запису з ознакою {TAG}\.", (2, 0, 1), "виключена"),
    ),
}
FACT = {"en": rf"The register lists {PERSON} with {TAG}\.",
        "uk": rf"У реєстрі запис {PERSON} містить ознаку {TAG}\."}
QUERY = {"en": rf"Does {PERSON} have {TAG}\?", "uk": rf"Чи має запис {PERSON} ознаку {TAG}\?"}


def load(path):
    return list(map(json.loads, gzip.decompress(path.read_bytes()).splitlines()))


def parse_clause(sentence, lang):
    if match := re.fullmatch(FACT[lang], sentence):
        return "r_fact", match.groups(), None
    for style, (pattern, order, negative) in enumerate(RULES[lang]):
        if match := re.fullmatch(pattern, sentence):
            a, b, polarity = (match.groups()[i] for i in order)
            return "r_ifnot" if polarity == negative else "r_if", (a, b), style
    raise ValueError(sentence)


def satisfiable(clauses):
    """Unit propagation decides Horn CNF consistency (with signed literals)."""
    units = {item[0] for item in clauses if len(item) == 1}
    while True:
        new = set(units)
        for clause in clauses:
            if units.intersection(clause):
                continue
            open_literals = {value for value in clause if -value not in units}
            if not open_literals:
                return False
            if len(open_literals) == 1:
                new.update(open_literals)
        if new == units:
            return True
        units = new


def label(facts, rules, person, goal):
    traits = sorted({t for a, b, _ in rules for t in (a, b)})
    ids = {trait: i for i, trait in enumerate(traits, 1)}
    cnf = [(-ids[a], -ids[b] if neg else ids[b]) for a, b, neg in rules]
    cnf.extend((ids[trait],) for owner, trait in facts if owner == person)
    positive = satisfiable([*cnf, (ids[goal],)])
    negative = satisfiable([*cnf, (-ids[goal],)])
    assert positive or negative
    return "unknown" if positive and negative else "true" if positive else "false"


def verify():
    data = HOME / "data"
    pin = json.loads((data / "MANIFEST.json").read_bytes())
    path = data / pin["file"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == pin["sha256"]
    rows = load(path)
    styles, labels, groups = Counter(), Counter(), defaultdict(dict)
    seen = set()
    for row in rows:
        assert row["split"] == "train" and row["id"] not in seen
        seen.add(row["id"])
        lang = row["wording"]["language"]
        text, start = row["prompt"].encode(), 0
        facts, rules, clauses = [], [], []
        for stop in row["statement_ends"]:
            assert start < stop
            slot, (a, b), style = parse_clause(text[start:stop].decode().strip(), lang)
            if slot == "r_fact":
                facts.append((a, b))
                fields = {"who": a, "trait": b}
            else:
                neg = slot == "r_ifnot"
                rules.append((a, b, neg))
                styles[lang, style, slot] += 1
                fields = {"trait": a, "trait2": b}
            clauses.append([slot, fields])
            start = stop
        assert clauses == row["statements"] and len(facts) == 2 and len(rules) == 6
        assert len({a for a, _ in facts}) == 2 and sum(neg for _, _, neg in rules) == 3
        person, goal = re.fullmatch(QUERY[lang], text[start:row["question_end"]].decode().strip()).groups()
        assert text[row["question_end"]:].decode() == ("\nAnswer:" if lang == "en" else "\nВідповідь:")
        question = ["q_logic", {"who": person, "trait": goal}]
        assert question == row["question"]
        gold = label(facts, rules, person, goal)
        seq = "; ".join(f"{slot}({', '.join(fields.values())})" for slot, fields in [*clauses, question])
        assert row["answer"] == gold and row["formal"] == f"{seq} => {gold}."
        groups[row["id"].rsplit("/", 1)[0]][lang] = row["formal"]
        labels[lang, gold] += 1
    assert all(set(pair) == {"en", "uk"} and pair["en"] == pair["uk"] for pair in groups.values())
    assert len(rows) == pin["rows"] == 3072
    assert len({row["world_id"] for row in rows}) == pin["worlds"] == 256
    assert len(styles) == 24 and set(styles.values()) == {768}
    assert len(labels) == 6 and set(labels.values()) == {512}
    return {"rows": len(rows), "worlds": pin["worlds"], "clauses": 8 * len(rows),
            "per_language_per_style_per_sign": 768, "per_language_per_answer": 512}


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2, sort_keys=True))

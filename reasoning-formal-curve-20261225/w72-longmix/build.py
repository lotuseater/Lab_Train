"""Fixed-count w72 mixture with longer civilian problems and a separate long2."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import random
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "training-shortcuts"))
from audit import load

CORE = HERE.parent / "w72"
PINS = {
    "train": "08b7d3d941cb771b9e1a95f3bc0301fc9f7da43d64af0defc520a92d8ccb4fbd",
    "dev": "21a0dc071b9e0920b9bc819fef0e5a301e840b17d95043b9e31cf393e6703a84",
    "long": "0b629f29dd5060f2e0f3a8d8fe3fef41ee2c2aff18b6afe9a8d611ad0c30cf85",
    "held_all": "e333617afe950ae3cb540c1b1d1e463282cc0d33543a7aae75e34cbd762e6ca8",
    "digits": "977e1827159449b43bb99f8ab2d47a5e0e34db2f695a2b2a8110999cb54aaffd",
    "other": "975ab9ecdfadb34b061dc77dcaeac131788fc885c7bbc2569f0fd680261e3bd2",
    "shown": "9b99309285696d45271a3c24d75c2b3cb3f4d5a639294b030b198c119ecb7ad6",
    "words": "bb07c68828dad67223d94921c30a6925eacccc77c13159f36a87880537f0a280",
}
SUBJECTS = ("counts", "ahead", "logic")
TRAIN = {"counts": tuple(range(11, 17)), "ahead": (9, 11), "logic": (15, 16, 17)}
HELD = {"counts": tuple(range(18, 25)), "ahead": (13,), "logic": tuple(range(18, 23))}
ADD = {"counts": 1666, "ahead": 1667, "logic": 1667}
PEOPLE = "Nora Taras Lada Miro Alina Samir Marta Oren Yana Rina Leon Daria".split()
ITEMS = {"cards": "картки", "tiles": "плитки", "beads": "намистини", "tokens": "жетони"}
PARTS = dict(zip(("sensor valve relay dial timer lamp fan pump meter switch").split(),
                 ("датчик клапан реле циферблат таймер лампа вентилятор насос лічильник перемикач").split()))
TRAITS = dict(zip(
    ("careful calm polite observant quiet patient helpful energetic friendly sincere modest precise "
     "inventive lively thoughtful decisive gentle tidy resourceful prudent prompt artistic steady "
     "curious flexible practical reserved diligent bold cheerful").split(),
    ("обачність спокій ввічливість спостережливість мовчазність терплячість чуйність енергійність "
     "привітність щирість скромність точність винахідливість жвавість розважливість рішучість лагідність "
     "охайність кмітливість розсудливість оперативність артистичність врівноваженість допитливість "
     "гнучкість практичність стриманість старанність сміливість життєрадісність").split(), strict=True))
SLOTS = {
    "c_start": ("who", "n", "items"), "c_give": ("who", "other", "n"),
    "c_lose": ("who", "n"), "c_find": ("who", "n"), "q_count": ("who", "items"),
    "ch_base": ("x", "on", "k"), "ch_rule": ("y", "state", "x", "on", "k"),
    "q_chance": ("x", "on"), "r_fact": ("who", "trait"), "r_if": ("trait", "trait2"),
    "r_ifnot": ("trait", "trait2"), "r_and": ("trait", "trait2", "trait3"),
    "q_logic": ("who", "trait"),
}
COUNTS = {
    "c_start": ("At opening, {who} had {n} {items}.", "На початку в «{who}» було {n} шт. ({items})."),
    "c_give": ("A transfer from {who} to {other} moved {n} units.",
               "Із запасу «{who}» до запасу «{other}» передали {n} шт."),
    "c_lose": ("The log records a loss of {n} units from {who}'s stock.",
               "Зі запасу «{who}» вибуло {n} шт."),
    "c_find": ("A find added {n} units to {who}'s stock.",
               "Знахідка поповнила запас «{who}» на {n} шт."),
    "q_count": ("How many {items} does {who} hold after the last entry?",
                "Скільки одиниць ({items}) залишилося в «{who}» після останнього запису?"),
}


def text(slot, attrs, lang, fresh_held):
    a = dict(attrs)
    uk = lang == "uk"
    if slot in COUNTS:
        if uk and "items" in a:
            a["items"] = ITEMS[a["items"]]
        if not uk and fresh_held and slot in {"c_give", "c_start", "q_count"}:
            return {
                "c_start": "The first inventory lists {n} {items} for {who}.",
                "c_give": "{who} handed {other} a quantity of {n} from the stock.",
                "q_count": "What is the final number of {items} in {who}'s inventory?",
            }[slot].format(**a)
        if not uk and fresh_held:
            return {"c_lose": "After a loss, remove {n} from the inventory of {who}.",
                    "c_find": "The inventory of {who} gained {n} units through a find."}[slot].format(**a)
        return COUNTS[slot][uk].format(**a)
    if slot.startswith(("ch_", "q_chance")):
        if uk:
            a.update({k: PARTS[a[k].removeprefix("the ")] for k in ("x", "y") if k in a})
            if "state" in a:
                a["state"] = {"working": "працює", "faulty": "несправний"}[a["state"]]
        return {
            "ch_base": ("In {k} cases out of 10, {x} is {on}." if not fresh_held else
                        "The starting rate for {x} to be {on} is {k} in 10.",
                        "Початкова частота справної роботи деталі «{x}» становить {k} із 10."),
            "ch_rule": ("When {y} is {state}, {x} is {on} in {k} cases out of 10." if not fresh_held else
                        "The recorded rate for {x} to be {on} is {k} out of 10 when {y} is {state}.",
                        "Коли «{y}» {state}, деталь «{x}» працює у {k} випадках із 10."),
            "q_chance": ("What is the chance that {x} is {on}, rounded to the nearest ten percentage points?" if not fresh_held else
                         "Report how likely {x} is to be {on}, as a percent rounded to the nearest ten.",
                         "Яка ймовірність справної роботи деталі «{x}»? Округліть до найближчих 10 відсоткових пунктів."),
        }[slot][uk].format(**a)
    if uk:
        a.update({k: TRAITS[v] for k, v in attrs.items() if k.startswith("trait")})
    return {
        "r_fact": ("The record attributes {trait} to {who}." if not fresh_held else "The notes give {who} the trait {trait}.", "У записі про «{who}» підтверджено рису «{trait}»."),
        "r_if": ("Whoever has {trait} also has {trait2}." if not fresh_held else
                 "For each person, {trait2} follows from {trait}.",
                 "Кожній людині з рисою «{trait}» притаманна й риса «{trait2}»."),
        "r_ifnot": ("If someone has {trait}, that person lacks {trait2}." if not fresh_held else
                    "No person with {trait} has {trait2}.",
                    "Якщо людині властива риса «{trait}», то їй не властива риса «{trait2}»."),
        "r_and": ( "Having both {trait} and {trait2} implies {trait3} for the same person." if not fresh_held else
                  "Each person who has {trait} as well as {trait2} has {trait3}.",
                  "Поєднання рис «{trait}» і «{trait2}» в однієї людини гарантує рису «{trait3}»."),
        "q_logic": ( "Judge the claim that {who} has {trait}. Answer true, false, or unknown." if not fresh_held else
                    "Does {who} have {trait}? Give one verdict: true, false, or unknown.",
                    "Оцініть твердження, що людині «{who}» властива риса «{trait}». Відповідь: істина, хиба або невідомо."),
    }[slot][uk].format(**a)


def make_counts(rng, size):
    target, other = rng.sample(PEOPLE, 2)
    items = rng.choice(list(ITEMS))
    start = [rng.randint(10, 18), rng.randint(10, 18)]
    stock = dict(zip((target, other), start, strict=True))
    statements = [("c_start", dict(who=p, n=n, items=items)) for p, n in stock.items()]
    for _ in range(size - 2):
        options = ["find"] + (["lose", "give"] if stock[target] >= 5 else []) + (["receive"] if stock[other] >= 5 else [])
        kind, n = rng.choice(options), rng.randint(1, 5)
        if kind in {"give", "receive"}:
            giver, receiver = (target, other) if kind == "give" else (other, target)
            statements.append(("c_give", dict(who=giver, other=receiver, n=n)))
            stock[giver] -= n
            stock[receiver] += n
        else:
            statements.append(("c_" + kind, dict(who=target, n=n)))
            stock[target] += n if kind == "find" else -n
    def ledger(records, initial):
        return initial + sum(f["n"] * (1 if slot == "c_find" or f.get("other") == target else -1)
                             for slot, f in records)
    answer = stock[target]
    if answer != ledger(statements[2:], start[0]):
        raise ValueError("count oracles disagree")
    if answer in {start[0], ledger(statements[2:10], start[0]), statements[-1][1]["n"]}:
        return None
    if len({s for s, _ in statements[2:]}) < 3:
        return None
    return statements, ("q_count", dict(who=target, items=items)), str(answer), {
        "updates": size - 2, "prefix8": ledger(statements[2:10], start[0]),
        "essential_updates": size - 2,
    }


def round_tenths(p):
    return int(p * 10 + Fraction(1, 2)) * 10


def make_chance(rng, size):
    depth = (size - 1) // 2
    names = ["the " + x for x in rng.sample(list(PARTS), depth + 1)]
    initial = Fraction(rng.randint(1, 9), 10)
    rates = [rng.choice(((0, 9), (1, 9), (1, 10), (0, 8), (2, 10),
                         (9, 0), (9, 1), (10, 1), (8, 0), (10, 2))) for _ in range(depth)]
    p = initial
    trace = []
    for off, on in rates:
        p = (p * on + (1 - p) * off) / 10
        trace.append(p)
    independent = Fraction(0)
    for states in product((0, 1), repeat=len(names)):
        if not states[-1]:
            continue
        mass = initial if states[0] else 1 - initial
        for i, (left, right) in enumerate(zip(states, states[1:])):
            chance = Fraction(rates[i][left], 10)
            mass *= chance if right else 1 - chance
        independent += mass
    if p != independent:
        raise ValueError("probability oracles disagree")
    rounded = round_tenths(p)
    if min(abs(p - Fraction(2 * n + 1, 20)) for n in range(10)) < Fraction(1, 200):
        return None
    if rounded in {round_tenths(initial), round_tenths(trace[2])}:
        return None
    statements = [("ch_base", dict(x=names[0], on="working", k=int(initial * 10)))]
    for i, pair in enumerate(rates):
        for state, k in zip(("faulty", "working"), pair, strict=True):
            statements.append(("ch_rule", dict(y=names[i], state=state, x=names[i + 1], on="working", k=k)))
    rng.shuffle(statements)
    return statements, ("q_chance", dict(x=names[-1], on="working")), f"{rounded} percent", {
        "transitions": depth, "exact": str(p), "prefix3": round_tenths(trace[2]),
    }


def make_logic(rng, size, kind, module):
    who, other = rng.sample(PEOPLE, 2)
    depth = size - 5
    chain = rng.sample(list(TRAITS), depth + 5)
    goal, guard, inactive, filler1, filler2 = chain[-5:]
    path = chain[:depth] + [goal]
    facts = [("r_fact", dict(who=who, trait=path[0])),
             ("r_fact", dict(who=other if kind == "unknown" else who, trait=guard)),
             ("r_fact", dict(who=who if kind == "unknown" else other, trait=inactive)),
             ("r_fact", dict(who=other, trait=filler1)), ("r_fact", dict(who=other, trait=filler2))]
    rules = []
    gate = rng.randrange(1, depth - 1)
    for i, (a, b) in enumerate(zip(path, path[1:])):
        if i == gate:
            rules.append(("r_and", dict(trait=a, trait2=guard, trait3=b)))
        else:
            negative = i == depth - 1 and (kind == "false" or kind == "unknown" and rng.getrandbits(1))
            rules.append(("r_ifnot" if negative else "r_if", dict(trait=a, trait2=b)))
    statements = facts + rules
    rng.shuffle(statements)
    if module.verdict(statements, who, goal) != kind:
        raise ValueError("logic CNF disagrees with constructed chain")
    return statements, ("q_logic", dict(who=who, trait=goal)), kind, {"planted_depth": depth}


def materialize(subject, records, question, answer, auxiliary, ident, index, split, lang):
    all_records = [*records, question]
    phrases = [text(slot, attrs, lang, split == "long2") for slot, attrs in all_records]
    ends, offset = [], 0
    for phrase in phrases[:-1]:
        offset += len(phrase.encode())
        ends.append(offset)
        offset += 1
    body = " ".join(phrases[:-1]) + "\n" + phrases[-1]
    formal = "; ".join(f"{slot}({', '.join(str(attrs[k]) for k in SLOTS[slot])})"
                       for slot, attrs in all_records)
    return dict(subject=subject, id=f"{ident}/{lang}", world_id=ident, group_id=ident, index=2_000_000 + SUBJECTS.index(subject) * 10_000 + index,
                split=split, seed=10743, prompt=body + ("\nAnswer:" if lang == "en" else "\nВідповідь:"),
                answer=answer, formal=f"{formal} => {answer}.", question=list(question), statements=records,
                statement_ends=ends, question_end=len(body.encode()), statement_count=len(records), **auxiliary,
                wording=dict(language=lang, writer="OpenAI GPT-6 Codex", part=split,
                             templates=[[s, 2500 if split == "train" else 2600, f"longmix-{split}-{lang}"] for s, _ in all_records]))


def generate(counts, ranges, split, module, seed):
    rng = random.Random(seed)
    for subject in SUBJECTS:
        for i in range(counts[subject]):
            size = ranges[subject][i % len(ranges[subject])]
            kind = ("true", "false", "unknown")[(i // len(ranges[subject])) % 3]
            for _ in range(10000):
                result = (make_counts(rng, size) if subject == "counts" else
                          make_chance(rng, size) if subject == "ahead" else
                          make_logic(rng, size, kind, module))
                if result is not None:
                    break
            else:
                raise ValueError(f"failed to draw {subject}/{size}")
            records, question, answer, auxiliary = result
            if len(records) != size:
                raise ValueError("wrong problem length")
            ident = f"w72-longmix/{split}/{subject}/{i:04d}"
            yield subject, records, question, answer, auxiliary, ident, i, split


def build(out):
    module = load("w72-tollens")
    for split, pin in PINS.items():
        if module.sha(CORE / f"{split}.jsonl.gz") != pin:
            raise ValueError(f"changed baseline: {split}")
    rng = random.Random(10743)
    original = defaultdict(list)
    for row in module.read(CORE / "train.jsonl.gz"):
        original[row["subject"]].append(row)
    original_size = {s: len(original[s]) for s in SUBJECTS}
    retained = [row for s in SUBJECTS for row in rng.sample(original[s], len(original[s]) - ADD[s])]
    fresh = [materialize(*r, "en") for r in generate(ADD, TRAIN, "train", module, 10743)]
    held_worlds = list(generate(dict.fromkeys(SUBJECTS, 126), HELD, "long2", module, 10744))
    held = [materialize(*r, "en") for r in held_worlds]
    ua = [materialize(*r, "uk") for r in held_worlds]
    # No old prompt is lifted into a new world.
    existing = {r["prompt"] for s in PINS for r in module.read(CORE / f"{s}.jsonl.gz")}
    prompts = [r["prompt"] for r in (*fresh, *held, *ua)]
    if len(set(prompts)) != len(prompts) or existing.intersection(prompts):
        raise ValueError("duplicate prompt across new or frozen w72 data")
    mixed = retained + fresh
    rng.shuffle(mixed)
    out.mkdir(exist_ok=True, parents=True)
    files = {
        "train.jsonl.gz": module.write(out / "train.jsonl.gz", mixed),
        "train-long.jsonl.gz": module.write(out / "train-long.jsonl.gz", fresh),
        "long2.jsonl.gz": module.write(out / "long2.jsonl.gz", held),
        "long2-input.jsonl.gz": module.write(out / "long2-input.jsonl.gz",
                                           [dict(id=r["id"], prompt=r["prompt"]) for r in held]),
        "long2-uk-input.jsonl.gz": module.write(out / "long2-uk-input.jsonl.gz",
                                              [dict(id=r["id"], prompt=r["prompt"]) for r in ua]),
        "long2-uk-key.jsonl.gz": module.write(out / "long2-uk-key.jsonl.gz",
                                            [dict(id=r["id"], world_id=r["world_id"], subject=r["subject"],
                                                  statement_count=r["statement_count"],
                                                  **({"prefix8": r["prefix8"]} if "prefix8" in r else {}),
                                                  answer={"true": "істина", "false": "хиба", "unknown": "невідомо"}.get(
                                                      r["answer"], r["answer"].replace(" percent", "%")))
                                             for r in ua]),
    }
    for name in (split for split in PINS if split != "train"):
        filename = f"{name}.jsonl.gz"
        shutil.copyfile(CORE / filename, out / filename)
        files[filename] = dict(sha256=PINS[name], rows=sum(1 for _ in module.read(out / filename)))
    def census(rows):
        return dict(Counter(f"{r['subject']}/{len(r['statements'])}" for r in rows))
    manifest = dict(license="CC0-1.0", writer="OpenAI GPT-6 Codex", source_pins=PINS,
                    original_subject_rows=original_size, replacement_rows=ADD,
                    fresh_statements=census(fresh), long2_statements=census(held),
                    long2_worlds=len(held), files=files)
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "data")
    build(parser.parse_args().out)

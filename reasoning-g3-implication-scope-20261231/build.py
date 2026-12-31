"""Build complete sign × surface negation × clause order groups."""
import argparse
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import random

HOME = Path(__file__).resolve().parent
SEED = 126850
FAMILIES = (("on", "off", "увімкнена", "вимкнена"),
            ("open", "closed", "відкрита", "закрита"))


def render(lang, states, fact, rules, question):
    en = lang == "en"
    pos, neg = states[:2] if en else states[2:]
    header = (f"Every indicator has exactly one of two states: {pos} and {neg}."
              if en else f"Кожна позначка має рівно один із двох станів: {pos} або {neg}.")
    text, ends, statements = header, [], []
    for record in [*fact, *rules]:
        slot, a, b, explicit, reverse = record
        if slot == "r_fact":
            sentence = (f"In file {a}, indicator {b} is {pos}." if en
                        else f"У справі {a} позначка {b} {pos}.")
            fields = {"who": a, "trait": b}
        else:
            state = (pos, neg)[(slot == "r_ifnot") ^ explicit]
            state = (("not " if en else "не ") if explicit else "") + state
            if en:
                premise, result = f"indicator {a} is {pos}", f"indicator {b} is {state}"
                sentence = f"Within a file, {result} provided {premise}." if reverse else f"Within a file, when {premise}, {result}."
            else:
                premise, result = f"позначка {a} {pos}", f"позначка {b} {state}"
                sentence = f"У межах справи {result} за умови, що {premise}." if reverse else f"У межах справи, коли {premise}, {result}."
            fields = {"trait": a, "trait2": b}
        text += " " + sentence
        ends.append(len(text.encode()))
        statements.append([slot, fields])
    a, b = question[1].values()
    query = f"In file {a}, is indicator {b} {pos}?" if en else f"Чи позначка {b} у справі {a} {pos}?"
    body = text + "\n" + query
    return statements, ends, len(body.encode()), body + ("\nAnswer:" if en else "\nВідповідь:")


def examples():
    rng = random.Random(SEED)
    for index in range(128):
        namespace = rng.sample(range(26**3), 8)
        words = ["Qov" + "".join(chr(97 + n // power % 26) for power in (676, 26, 1)) for n in namespace]
        owner, other, root, goal, other_root, other_goal, spare, spare_goal = words
        facts = [("r_fact", owner, root, 0, 0), ("r_fact", other, other_root, 0, 0)]
        rng.shuffle(facts)
        rule_order = rng.sample(range(3), 3)
        world = f"scopeimp-{index:04d}"
        family = index % len(FAMILIES)
        for sign, explicit, reverse, absent in product(range(2), repeat=4):
            controlled = ("r_ifnot" if sign else "r_if", root, goal, explicit, reverse)
            rules = [controlled, ("r_if", other_root, other_goal, 0, 1), ("r_ifnot", spare, spare_goal, 0, 0)]
            question = ["q_logic", {"who": other if absent else owner, "trait": goal}]
            answer = "unknown" if absent else ("false" if sign else "true")
            for lang in ("en", "uk"):
                statements, ends, question_end, prompt = render(
                    lang, FAMILIES[family], facts, [rules[i] for i in rule_order], question)
                seq = "; ".join(f"{op}({', '.join(fields.values())})" for op, fields in [*statements, question])
                yield dict(id=f"{world}/{sign}{explicit}{reverse}{absent}/{lang}", world_id=world,
                           group_id=world, split="train", subject="logic", answer=answer,
                           question=question, statements=statements, statement_ends=ends,
                           question_end=question_end, formal=f"{seq} => {answer}.", prompt=prompt,
                           contrast={"family": family, "sign": sign, "surface_not": explicit,
                                     "consequence_first": reverse, "unbound": absent,
                                     "statement_index": 2 + rule_order.index(0)},
                           wording={"language": lang, "writer": "program:scope-12685"}, licence="CC0-1.0")


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    rows = list(examples())
    raw = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows).encode()
    file = out / "train.jsonl.gz"
    file.write_bytes(gzip.compress(raw, compresslevel=9, mtime=0))
    manifest = dict(split="train", seed=SEED, license="CC0-1.0", worlds=128, rows=len(rows),
                    file=file.name, sha256=hashlib.sha256(file.read_bytes()).hexdigest())
    (out / "MANIFEST.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HOME / "data")
    build(parser.parse_args().out)

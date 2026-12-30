"""Independent paired bilingual count reading for BOARD 11190."""
import argparse
import gzip
import hashlib
import itertools
import json
import random

from pathlib import Path

NAMES = {
    "familiar": (("Lada", "Лада"), ("Marta", "Марта"), ("Nora", "Нора"), ("Daria", "Дарія")),
    "novel": (("Kalina", "Каліна"), ("Hedda", "Гедда"), ("Vesna", "Весна"), ("Fenna", "Фенна")),
}
ITEMS = (("cards", "картки", "карток", "картка"), ("beads", "намистини", "намистин", "намистина"),
         ("tokens", "жетони", "жетонів", "жетон"), ("tiles", "плитки", "плиток", "плитка"))
FRAMES = (
    (("In {name}'s box there {verb} {n} {start_item} at the start.",
      "{name} found {n} more.", "{name} lost {n}.", "{name} handed {n} to {other}.",
      "At the end, how many {item} did {name} have?"),
     ("На початку в коробці з написом «{name}» було {n} {many}.",
      "{name} знаходить ще {n} {unit}.", "{name} губить {n} {unit}.",
      "{name} передає {n} {unit} людині на ім’я {other}.",
      "Скільки в кінці у коробці «{name}» лишилося?")),
    (("The starting inventory for {name} was {n} {start_item}.",
      "{name} picked up another {n}.", "{name} mislaid {n}.",
      "{name} passed along {n} to {other}.", "What was {name}'s final count of {item}?"),
     ("Початковий запас, записаний на ім’я {name}, — {n} {many}.",
      "{name} поповнює запас на {n} {unit}.", "{name} не може знайти {n} {unit} зі свого запасу.",
      "{name} віддає {n} {unit} людині на ім’я {other}.",
      "Який кінцевий запас записати на ім’я {name}?")),
)
KINDS = ("c_start", "c_find", "c_lose", "c_give", "q_count")
SLOTS = {
    "c_start": ("who", "n", "items"), "c_find": ("who", "n"), "c_lose": ("who", "n"),
    "c_give": ("who", "other", "n"), "q_count": ("who", "items"),
}
CELLS = list(itertools.product(("ordinary", "long"), ("small", "large"), ("even", "skewed")))


def make_events(rng, length_band, answer_band, balance):
    length = rng.choice(range(6, 13, 2) if length_band == "ordinary" else range(18, 33, 2))
    answers = rng.sample(range(9, 20) if answer_band == "small" else range(30, 61), 2)
    majority = rng.randrange(2)
    count = length - 2
    actors = [majority] * (count // 2 if balance == "even" else count - rng.randint(1, max(1, min(3, count // 2 - 1)))) + [1 - majority]
    actors.extend([1 - majority] * (count - len(actors)))
    rng.shuffle(actors)
    stock = answers.copy()
    reverse = []
    for actor in reversed(actors):
        other = 1 - actor
        kind = rng.choice(("c_find", "c_lose", "c_give") if balance == "even" else ("c_find", "c_lose"))
        n = rng.randint(1, 3)
        if kind == "c_find" and stock[actor] >= n:
            stock[actor] -= n
        elif kind == "c_give" and stock[other] >= n:
            stock[actor] += n
            stock[other] -= n
        else:
            kind = "c_lose"
            stock[actor] += n
        reverse.append((kind, actor, n))
    events = [("c_start", actor, n) for actor, n in enumerate(stock)] + reverse[::-1]
    return events, answers


def fingerprint(events):
    swapped = [(kind, 1 - who, n) for kind, who, n in events]
    canonical = min(events, swapped[1::-1] + swapped[2:])
    return hashlib.sha256(json.dumps(canonical).encode()).hexdigest()


def replay(events):
    # Independent forward ledger. The generator works backwards from final stock.
    stock, mentions, updates = [0, 0], [0, 0], [0, 0]
    for kind, who, n in events:
        mentions[who] += 1
        if kind in ("c_start", "c_find"):
            stock[who] += n
        else:
            stock[who] -= n
        updates[who] += kind != "c_start"
        if kind == "c_give":
            stock[1 - who] += n
            mentions[1 - who] += 1
            updates[1 - who] += 1
        assert min(stock) >= 0
    return stock, mentions, updates


def render(events, item, names, frame, language, target, order):
    statements, strings, ends, offset = [], [], [], 0
    ordered = events[:2][:: -1 if order else 1] + events[2:]
    for kind, actor, n in ordered:
        args = dict(who=names[actor], n=n)
        if kind == "c_start":
            args["items"] = item[0]
        if kind == "c_give":
            args["other"] = names[1 - actor]
        statements.append((kind, args))
        line = FRAMES[frame][language][KINDS.index(kind)].format(
            name=names[actor], other=names[1 - actor], n=n, item=item[0],
            verb="was" if n == 1 else "were", start_item=item[0][:-1] if n == 1 else item[0],
            unit="одиницю" if n == 1 else "одиниці" if n < 5 and n else "одиниць",
            many=item[3] if n % 10 == 1 and n % 100 != 11 else
                 item[1] if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else item[2])
        strings.append(line)
        offset += len(line.encode())
        ends.append(offset)
        offset += 1
    prefix = " ".join(strings) + "\n"
    question = ("q_count", dict(who=names[target], items=item[0]))
    query = FRAMES[frame][language][-1].format(name=names[target], item=item[0])
    cue = "Answer:" if language == 0 else "Відповідь:"
    form = "; ".join(f"{kind}({', '.join(str(args[k]) for k in SLOTS[kind])})"
                     for kind, args in [*statements, question])
    return prefix, query, cue, statements, question, ends, form


def generate():
    rng = random.Random(11190)
    seen = set()
    held, reserved = [], []
    for split, n_worlds, output in (("held", 32, held), ("reserved", 16, reserved)):
        for cell in CELLS:
            for _ in range(n_worlds):
                while True:
                    events, answers = make_events(rng, *cell)
                    digest = fingerprint(events)
                    stock, mentions, updates = replay(events)
                    assert stock == answers
                    if digest not in seen and ((cell[2] == "even") == (mentions[0] == mentions[1])):
                        break
                seen.add(digest)
                output.append((digest, cell, events, answers, mentions, updates))
        rng.shuffle(output)
    files = {f"held-{lang}-{part}": [] for lang in ("en", "uk") for part in ("input", "key")}
    files["held"], files["held-worlds"], files["reserved-fingerprints"] = [], [], []
    for index, (digest, cell, events, answers, mentions, updates) in enumerate(held):
        world = f"count-query-switch/held/{index:04d}"
        item, frame = ITEMS[index % len(ITEMS)], index // len(ITEMS) % 2
        files["held-worlds"].append(dict(world_id=world, events=events, answers=answers,
                                         mentions=mentions, relevant_updates=updates,
                                         length_band=cell[0], answer_band=cell[1], balance=cell[2],
                                         semantic_sha256=digest, item=item[0]))
        for nameset, order in itertools.product(NAMES, range(2)):
            people = [NAMES[nameset][(index + actor) % 4] for actor in range(2)]
            variant = f"{world}/{nameset}/order{order}"
            for language, lang in enumerate(("en", "uk")):
                names = [person[language] for person in people]
                for target in range(2):
                    prefix, query, cue, stmts, q, ends, form = render(
                        events, item, names, frame, language, target, order)
                    prompt = prefix + query + "\n" + cue
                    row_id = f"{variant}/{lang}/q{target}"
                    meta = dict(id=row_id, world_id=world, variant_id=variant, question_id=f"q{target}",
                                question_start=len(prefix.encode()), question_end=len((prefix + query).encode()))
                    files[f"held-{lang}-input"].append(dict(meta, prompt=prompt))
                    files[f"held-{lang}-key"].append(dict(meta, answer=str(answers[target]), answers=answers,
                        relevant_updates=updates, mentions=mentions, target=target, name_condition=nameset,
                        introduction_order=order, length_band=cell[0], answer_band=cell[1], balance=cell[2]))
                    if lang == "en":
                        files["held"].append(dict(meta, subject="counts", group_id=world,
                            index=4100000 + len(files["held"]), split="held", seed=11190,
                            prompt=prompt, answer=str(answers[target]), formal=form + f" => {answers[target]}.",
                            statements=stmts, question=q, statement_ends=ends, statement_count=len(stmts),
                            updates=len(stmts)-2, essential_updates=updates[target],
                            wording=dict(language="en", writer="OpenAI", part="held")))
    for index, (digest, cell, *_) in enumerate(reserved):
        files["reserved-fingerprints"].append(dict(world_id=f"count-query-switch/reserved/{index:04d}",
            semantic_sha256=digest, length_band=cell[0], answer_band=cell[1], balance=cell[2]))
    return files


def write(out):
    out.mkdir(parents=True, exist_ok=True)
    manifest = {"license": "CC0-1.0", "source": "Original synthetic civilian count stories, BOARD 11190",
                "seed": 11190, "files": {},
                "world_cells": {"/".join(cell): {"held": 32, "reserved": 16} for cell in CELLS}}
    for name, rows in generate().items():
        raw = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows).encode()
        path = out / (name + ".jsonl.gz")
        payload = gzip.compress(raw, mtime=0)
        path.write_bytes(payload)
        manifest["files"][path.name] = {"rows": len(rows), "sha256": hashlib.sha256(payload).hexdigest()}
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path, nargs="?", default=Path(__file__).parent / "data")
    write(parser.parse_args().out)

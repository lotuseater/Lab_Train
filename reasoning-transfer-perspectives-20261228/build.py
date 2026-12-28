"""Build bilingual, prefix-legal transfer worlds and separate held controls."""

import argparse
from collections import Counter
from dataclasses import dataclass
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import random
import re


GRID = tuple(product(range(2), repeat=3))
LANGUAGES = ("en", "uk")
EVENT_COUNTS = (6, 8, 10)
FAMILIES = {
    "seed-library": ("Seed library (seed packets)", "Бібліотека насіння (пакети насіння)"),
    "print-room": ("Print room (sheets of paper)", "Друкарня (аркуші паперу)"),
    "pottery-studio": ("Pottery studio (tiles)", "Керамічна майстерня (плитки)"),
    "hiking-library": ("Hiking club (maps)", "Туристичний клуб (мапи)"),
    "community-garden": ("Community garden (plant labels)", "Громадський сад (етикетки для рослин)"),
    "music-workshop": ("Music workshop (instrument reeds)", "Музична майстерня (тростини для інструментів)"),
}
FILES = ("train", "train-groups", "held-input", "held-key", "held-control-input", "held-control-key")


@dataclass(frozen=True)
class World:
    starting: tuple
    events: tuple
    layout: tuple
    actors: tuple
    focal: int
    distractor: int


def apply(starting, events):
    """Return final balances and whether every prefix is legal."""
    balances = list(starting)
    legal = min(balances) >= 0
    for sender, receiver, amount in events:
        balances[sender] -= amount
        balances[receiver] += amount
        legal &= balances[sender] >= 0
    return tuple(balances), legal


def reverse(events, *indices):
    return tuple((b, a, n) if i in indices else (a, b, n)
                 for i, (a, b, n) in enumerate(events))


def candidate(rng, size, region):
    focal = rng.randrange(region * size // 3, (region + 1) * size // 3)
    distractor = rng.choice([i for i in range(size) if i != focal])
    events = []
    for i in range(size):
        if i == focal:
            a, b = rng.sample((0, 1), 2)
        elif i == distractor:
            a, b = rng.sample((2, 3), 2)
        else:
            a, b = rng.sample(range(4), 2)
        events.append((a, b, rng.randint(1, 9)))
    codes = tuple(rng.sample([f"{letter}{number}" for letter in "BCDFGJKLMNPRSTV"
                              for number in range(1, 10)], 4))
    return World(tuple(rng.randint(0, 23) for _ in codes), tuple(events),
                 tuple(rng.sample(range(4), 4)), codes, focal, distractor)


def prompt(world, events, owner, family, language, split):
    actors = world.actors
    person = actors[owner]
    setting = FAMILIES[family][LANGUAGES.index(language)]
    openings = [f"{actors[i]} = {world.starting[i]}" for i in world.layout]
    if language == "en":
        intro = f"{setting}. Opening balances: " + ", ".join(openings) + "."
        if split == "train":
            records = (f"{i}. {actors[a]} sent {n} to {actors[b]}."
                       for i, (a, b, n) in enumerate(events, 1))
        else:
            records = (f"{i}. Delivery to {actors[b]}: {n} from {actors[a]}."
                       for i, (a, b, n) in enumerate(events, 1))
        question = (f"For {person}, what was the change at transfer {world.focal + 1} "
                    "and the stock after the last transfer?")
        schema = "Reply in three lines: requested code, signed change (example: +2 or -2), final stock."
    else:
        intro = f"{setting}. Початкові залишки: " + ", ".join(openings) + "."
        if split == "train":
            records = (f"{i}. З пункту {actors[a]} передали {n} до пункту {actors[b]}."
                       for i, (a, b, n) in enumerate(events, 1))
        else:
            records = (f"{i}. До пункту {actors[b]} надійшло {n} з пункту {actors[a]}."
                       for i, (a, b, n) in enumerate(events, 1))
        question = (f"Для пункту {person} знайдіть зміну під час передачі №{world.focal + 1} "
                    "та залишок після останньої передачі.")
        schema = "Дайте відповідь у трьох рядках: код пункту, зміна зі знаком (наприклад, +2 або -2), кінцевий залишок."
    return "\n".join((intro, *records, question, schema))


def views(world, family, split, group_id, control=None):
    cells = ((0, 0, 0), (0, 0, 1)) if control else GRID
    for language in LANGUAGES:
        for focal, distractor, owner in cells:
            edits = ([world.focal] if focal else []) + ([world.distractor] if distractor else [])
            events = reverse(world.events, *edits)
            ending, legal = apply(world.starting, events)
            if not legal:
                raise ValueError("cannot export an illegal history")
            sender, receiver, quantity = events[world.focal]
            delta = quantity * ((owner == receiver) - (owner == sender))
            identifier = f"{group_id}-{language}-{focal}{distractor}{owner}"
            payload = {"id": identifier, "prompt": prompt(world, events, owner, family, language, split)}
            key = {
                "id": identifier, "group_id": group_id, "family": family, "language": language,
                "cell": [focal, distractor, owner], "actor": world.actors[owner],
                "delta": delta, "total": ending[owner], "events": len(events),
                "focal": world.focal + 1, "distractor": world.distractor + 1,
                "control": control,
            }
            yield payload, key


def normalize(text):
    return re.sub(r"\s+", " ", text.casefold()).strip()


def write_rows(path, rows):
    with path.open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as stream:
        for row in rows:
            stream.write((json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n").encode())


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    tables = {name: [] for name in FILES}
    audit = {}
    all_shapes = set()
    for split, seed, family_names, quota, control_quota in (
        ("train", 723018, tuple(FAMILIES)[:3], 6, 0),
        ("held", 723019, tuple(FAMILIES)[3:], 3, 2),
    ):
        rng = random.Random(seed)
        counts = Counter()
        for size, region in product(EVENT_COUNTS, range(3)):
            accepted = Counter()
            while (accepted["paired"] < len(family_names) * quota
                   or min(accepted["zero_eligible"], accepted["untouched"]) < control_quota):
                world = candidate(rng, size, region)
                counts["candidates"] += 1
                if not apply(world.starting, world.events)[1]:
                    continue
                counts["legal_originals"] += 1
                legal_single = []
                for i in range(size):
                    final, legal = apply(world.starting, reverse(world.events, i))
                    counts["single_reversals"] += 1
                    counts["single_prefix_legal"] += legal
                    counts["single_final_legal"] += min(final) >= 0
                    counts["single_final_legal_prefix_illegal"] += min(final) >= 0 and not legal
                    legal_single.append(legal)
                both = apply(world.starting, reverse(world.events, world.focal, world.distractor))[1]
                paired = legal_single[world.focal] and legal_single[world.distractor] and both
                if not any(legal_single):
                    kind = "zero_eligible"
                elif paired and accepted["paired"] < len(family_names) * quota:
                    kind = "paired"
                elif paired:
                    kind = "untouched"
                else:
                    continue
                limit = len(family_names) * quota if kind == "paired" else control_quota
                if accepted[kind] >= limit:
                    continue
                # Canonicalize each event's endpoints so opposite orientations cannot cross splits.
                shape = (world.starting, tuple((min(a, b), max(a, b), n) for a, b, n in world.events))
                if shape in all_shapes:
                    continue
                all_shapes.add(shape)
                family = family_names[accepted[kind] % len(family_names)]
                identifier = f"{split}-{kind}-{size}-{region}-{accepted[kind]:02d}"
                accepted[kind] += 1
                counts[kind] += 1
                rows = list(views(world, family, split, identifier, None if kind == "paired" else kind))
                if split == "train":
                    for row, key in rows:
                        answer = f"{key['actor']}\n{key['delta']:+d}\n{key['total']}"
                        tables["train"].append({**row, "response": answer, "group_id": identifier,
                                                "language": key["language"], "domain": family})
                    tables["train-groups"].append({"group_id": identifier, "rows": [row["id"] for row, _ in rows]})
                else:
                    prefix = "held" if kind == "paired" else "held-control"
                    tables[f"{prefix}-input"].extend(row for row, _ in rows)
                    tables[f"{prefix}-key"].extend(key for _, key in rows)
        audit[split] = {"seed": seed, "families": family_names, **counts}

    if len({normalize(row["prompt"]) for row in tables["train"] + tables["held-input"]
            + tables["held-control-input"]}) != sum(len(tables[name]) for name in
                                                   ("train", "held-input", "held-control-input")):
        raise ValueError("duplicate exported prompt")
    entries = {}
    for name, rows in tables.items():
        path = out / f"{name}.jsonl.gz"
        write_rows(path, rows)
        entries[path.name] = {"rows": len(rows), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    manifest = {
        "dataset": "reasoning-transfer-perspectives-20261228", "license": "CC0-1.0",
        "provenance": "Original fictional ledgers generated by build.py in response to BOARD 7226/7230",
        "files": entries, "sampling_audit": audit,
    }
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).parent / "data")
    build(parser.parse_args().out)

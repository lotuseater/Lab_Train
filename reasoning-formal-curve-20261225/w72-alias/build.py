"""Add local aliases to w72 while keeping its canonical control intact."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import re
import shutil

HERE = Path(__file__).resolve().parent
CURVE = HERE.parent
SOURCE = CURVE / "w72"
SEED = 9198
KINDS = ("logic", "counts")
FIXED = ("dev", "digits", "held_all", "long", "other", "words")
NAMES = (
    "Alden",
    "Anwen",
    "Arden",
    "Bryn",
    "Carys",
    "Deryn",
    "Elowen",
    "Emrys",
    "Farah",
    "Galen",
    "Hollis",
    "Ianthe",
    "Idris",
    "Jules",
    "Kestrel",
    "Leonie",
    "Maren",
    "Nerys",
    "Orin",
    "Perrin",
    "Quinn",
    "Remy",
    "Runa",
    "Sable",
    "Tamsin",
    "Tegan",
    "Verity",
    "Wren",
    "Yael",
    "Zora",
)
HELD_NAMES = (
    "Aster",
    "Cleo",
    "Dove",
    "Ellis",
    "Jory",
    "Lark",
    "Mica",
    "Nell",
    "Oona",
    "Rowan",
    "Rue",
    "Sage",
)
HELD_ROLES = (
    "archivist",
    "coach",
    "conductor",
    "diver",
    "farmer",
    "harpist",
    "joiner",
    "mayor",
    "miner",
    "painter",
    "singer",
    "usher",
)
ROLES = (
    "baker",
    "barista",
    "binder",
    "carpenter",
    "clerk",
    "cook",
    "curator",
    "designer",
    "editor",
    "florist",
    "gardener",
    "guide",
    "librarian",
    "potter",
    "printer",
    "dressmaker",
    "tailor",
    "tutor",
    "weaver",
)


def layout_module():
    spec = importlib.util.spec_from_file_location("w72_layout", CURVE / "w72m/build.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


W72 = layout_module()


def person_names(statement):
    _, fields = statement
    return tuple(fields[key] for key in ("who", "other") if key in fields)


def span(name, sentence):
    matches = list(re.finditer(r"(?<!\w)" + re.escape(name) + r"(?!\w)", sentence))
    if len(matches) != 1:
        raise ValueError("person not individually grounded in its w72 statement")
    return matches[0].span()


def eligible(row, texts):
    anchors = {}
    by_position = {}
    for index, statement in enumerate(row["statements"]):
        sentence = texts[index]
        candidates = []
        for name in person_names(statement):
            _, end = span(name, sentence)
            if name in anchors:
                if anchors[name] is not None:
                    candidates.append(name)
            else:
                # Put the parenthetic introduction after the name. The original
                # first mention must not carry a possessive suffix.
                anchors[name] = (
                    None if sentence[end:].startswith(("'s", "’s")) else index
                )
        if candidates:
            by_position[index] = candidates
    return anchors, by_position


def pick(rows, tables):
    rng = random.Random(SEED)
    all_positions = defaultdict(list)
    stats = defaultdict(Counter)
    for line, row in enumerate(rows):
        kind = row["subject"]
        if kind not in KINDS:
            continue
        texts = W72.rendered(row, tables)
        _, positions = eligible(row, texts)
        group = stats[kind]
        group.update(
            worlds=1,
            all_statements=len(row["statements"]),
            named_statements=sum(bool(person_names(s)) for s in row["statements"]),
            eligible_later_statements=len(positions),
        )
        all_positions[kind].extend(
            (line, i, rng.choice(names)) for i, names in positions.items()
        )
    planned = defaultdict(dict)
    for kind in KINDS:
        count = round(stats[kind]["named_statements"] / 3)
        for line, index, name in rng.sample(all_positions[kind], count):
            planned[line][index] = name
    return planned, stats


def introduce(name, alias):
    return (
        f"{name} (called {alias})"
        if not alias.startswith("the ")
        else f"{name} ({alias})"
    )


def install(sentence, edits):
    for (start, end), replacement in sorted(edits, reverse=True):
        sentence = sentence[:start] + replacement + sentence[end:]
    return sentence


def edit(row, planned, tables, rng, names=NAMES, roles=ROLES):
    texts = W72.rendered(row, tables)
    anchors, candidates = eligible(row, texts)
    active = sorted(set(planned.values()))
    occupied = set(re.findall(r"\w+", row["prompt"].casefold()))
    seen = set()
    alias = {}
    for name in active:
        choices = names if rng.randrange(2) else roles
        fresh = [
            x
            for x in choices
            if x.casefold() not in occupied and x.casefold() not in seen
        ]
        term = rng.choice(fresh)
        seen.add(term.casefold())
        alias[name] = term if choices is names else "the " + term

    substitutions = defaultdict(list)
    for person, alias_text in alias.items():
        n = anchors[person]
        substitutions[n].append((span(person, texts[n]), introduce(person, alias_text)))
    records = []
    for index, person in sorted(planned.items()):
        if person not in candidates[index]:
            raise ValueError("unsafe alias substitution")
        start, end = span(person, texts[index])
        mention = alias[person]
        if start == 0:
            mention = mention[0].upper() + mention[1:]
        substitutions[index].append(((start, end), mention))
        records.append([mention, index, person])
    for index, edits in substitutions.items():
        texts[index] = install(texts[index], edits)
    prompt, statement_ends, question_end = W72.layout(texts)
    return {
        **row,
        "prompt": prompt,
        "statement_ends": statement_ends,
        "question_end": question_end,
        "alias": records,
    }


def encode(row):
    return (
        json.dumps(row, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        + "\n"
    ).encode()


def paired_held(out, parent):
    tables = {
        slot: {entry["index"]: entry for entry in parts["held"]}
        for slot, parts in parent["templates"].items()
    }
    rng = random.Random(SEED ^ 0x9198)
    control, treatment = [], []
    stats = Counter()
    for row in W72.read(SOURCE / "held_all.jsonl.gz"):
        kind = row["subject"]
        if kind not in KINDS:
            continue
        _, positions = eligible(row, W72.rendered(row, tables))
        if not positions:
            continue
        chosen = rng.sample(sorted(positions), min(2, len(positions)))
        planned = {i: rng.choice(positions[i]) for i in chosen}
        control.append(encode(row))
        treatment.append(
            encode(edit(row, planned, tables, rng, HELD_NAMES, HELD_ROLES))
        )
        stats[kind] += 1
    for label, records in (("alias-held", treatment), ("alias-held-control", control)):
        (out / (label + ".jsonl.gz")).write_bytes(
            gzip.compress(b"".join(records), mtime=0)
        )
    return stats


def run(out):
    parent = W72.load(SOURCE / "WORDINGS.json")
    tables = W72.template_tables(parent)
    original = SOURCE / "train.jsonl.gz"
    planned, stats = pick(W72.read(original), tables)
    rng = random.Random(SEED ^ 4036)
    out.mkdir(parents=True, exist_ok=True)

    support = Counter()
    with (out / "train.jsonl.gz").open("wb") as buffer, gzip.GzipFile(
        filename="", mode="wb", fileobj=buffer, mtime=0
    ) as output:
        for line, row in enumerate(W72.read(original)):
            overlay = planned.get(line)
            changed = (
                edit(row, overlay, tables, rng) if overlay else {**row, "alias": []}
            )
            if overlay:
                stats[row["subject"]].update(
                    aliased_worlds=1, aliased_statements=len(overlay)
                )
                support[row["subject"]] += len(set(overlay.values())) > 1
                for surface, _, _ in changed["alias"]:
                    stats[row["subject"]][
                        (
                            "role_mentions"
                            if surface.lower().startswith("the ")
                            else "name_mentions"
                        )
                    ] += 1
            output.write(encode(changed))
    shutil.copyfile(original, out / "train-control.jsonl.gz")
    for split in FIXED:
        name = split + ".jsonl.gz"
        shutil.copyfile(SOURCE / name, out / name)

    held_stats = paired_held(out, parent)
    rows = {
        **parent["rows"],
        "train-control": parent["rows"]["train"],
        "alias-held": sum(held_stats.values()),
        "alias-held-control": sum(held_stats.values()),
    }
    rows.pop("shown", None)
    manifest = {
        **parent,
        "rows": rows,
        "parent": "w72",
        "alias_seed": SEED,
        "alias_source": "Original local co-reference anchors",
        "alias_dose_denominator": "statements carrying a canonical person name",
        "alias_statistics": stats,
        "alias_held_worlds": held_stats,
        "worlds_with_multiple_aliased_people": support,
        "alias_field": {
            "position": "zero-based statement index; later surface replacements only",
            "tuple": ["mention_text", "statement_index", "canonical_name"],
        },
        "source_sha256": {
            "w72/WORDINGS.json": W72.digest(SOURCE / "WORDINGS.json"),
            "w72/train.jsonl.gz": W72.digest(original),
        },
        "files": {
            name
            + ".jsonl.gz": {
                "sha256": W72.digest(out / (name + ".jsonl.gz")),
                "rows": total,
            }
            for name, total in rows.items()
        },
    }
    (out / "WORDINGS.json").write_text(
        json.dumps(manifest, indent=1, ensure_ascii=False, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=HERE)
    run(cli.parse_args().out)

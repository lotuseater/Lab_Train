"""Build the w72 wording successor over the pinned w72 formal worlds."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import random
import re
import shutil
from string import Formatter

HERE = Path(__file__).resolve().parent
CURVE = HERE.parent
SOURCE = CURVE / "w72"
FROZEN = ("dev", "digits", "held_all", "long", "other", "shown", "words")
PINS = {
    "train": "08b7d3d941cb771b9e1a95f3bc0301fc9f7da43d64af0defc520a92d8ccb4fbd",
    "other": "975ab9ecdfadb34b061dc77dcaeac131788fc885c7bbc2569f0fd680261e3bd2",
    "held_all": "e333617afe950ae3cb540c1b1d1e463282cc0d33543a7aae75e34cbd762e6ca8",
    "dev": "21a0dc071b9e0920b9bc819fef0e5a301e840b17d95043b9e31cf393e6703a84",
    "digits": "977e1827159449b43bb99f8ab2d47a5e0e34db2f695a2b2a8110999cb54aaffd",
    "long": "0b629f29dd5060f2e0f3a8d8fe3fef41ee2c2aff18b6afe9a8d611ad0c30cf85",
    "words": "bb07c68828dad67223d94921c30a6925eacccc77c13159f36a87880537f0a280",
    "shown": "9b99309285696d45271a3c24d75c2b3cb3f4d5a639294b030b198c119ecb7ad6",
}
WORDINGS_PIN = "c3bee91414787afa7f6e7d22a91986bbf4a50e825215a26c7e4eb021af11281f"
OTHER_PIN = "698eb782a72aabffc19bc022dfe5f160b80761a969c787db49a4b5eca8ddfbc5"
LOGIC = {"r_fact", "r_not", "r_if", "r_ifnot", "r_and"}
POSITIVE = {"r_fact", "r_if"}
CUE = re.compile(r"\b(not|no|never|nobody|none|nothing|without|neither|nor|cannot|lacks?|lacking|absent|fails?|untrue|false|denied)\b|n't\b", re.I)
WORDS = re.compile(r"\{[^}]+\}|[\w]+")
WRITER = "agent:codex-data"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pinned(path, sha):
    if digest(path) != sha:
        raise ValueError(f"unexpected source {path}")


def read(path):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        yield from map(json.loads, stream)


def write(path, rows):
    with path.open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as stream:
        for row in rows:
            stream.write((json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n").encode())
    return dict(rows=len(rows), sha256=digest(path))


def fields(text):
    return {name for _, name, _, _ in Formatter().parse(text) if name is not None}


def family_table(base, other):
    forms = defaultdict(list)
    counters = defaultdict(lambda: 1000)
    source = HERE / "forms.txt"
    for line in source.read_text().splitlines():
        if line.startswith("["):
            split, family, slot = line[1:-1].split()
        elif line:
            allowed = fields(base["templates"][slot]["taught"][0]["text"])
            if fields(line) != allowed:
                raise ValueError(f"bad fields in {line}")
            forms[split, slot].append(dict(text=line, family=family, axis=family,
                                          index=counters[slot], source=WRITER))
            counters[slot] += 1
    for split in ("train", "held"):
        for slot in POSITIVE:
            counts = Counter(x["family"] for x in forms[split, slot])
            if len(counts) != (8 if split == "train" else 2) or any(n < 4 for n in counts.values()):
                raise ValueError("underfilled construction families")

    seen = set()
    max_train_hold = 0.0
    near = []
    for (split, slot), entries in forms.items():
        prior = base["templates"][slot]
        comparison = [
            *(x["text"] for x in prior["held"]),
            *(x["text"] for x in other["slots"][slot]),
            *(x["text"] for x in forms.get(("held" if split == "train" else "train", slot), ())),
        ]
        for item in entries:
            text = item["text"]
            signature = tuple(WORDS.findall(text.lower()))
            if signature in seen or any(signature == tuple(WORDS.findall(x["text"].lower())) for x in prior["taught"]):
                raise ValueError(f"duplicate wording {text}")
            seen.add(signature)
            if split == "train":
                left = set(signature)
                for baseline in comparison:
                    right = set(WORDS.findall(baseline.lower()))
                    jaccard = len(left & right) / len(left | right)
                    max_train_hold = max(max_train_hold, jaccard)
                    if jaccard >= 0.70:
                        near.append((slot, round(jaccard, 3), text, baseline))
    return forms, near, max_train_hold


def sentences(row):
    prompt = row["prompt"].encode()
    ends = [0, *row["statement_ends"], row["question_end"]]
    if prompt[row["question_end"]:] != b"\nAnswer:":
        raise ValueError("unsupported layout")
    return [prompt[a:b].decode().strip() for a, b in zip(ends, ends[1:])]


def frame(slot, text, source):
    """Broad legacy clusters. Authored frames use their exact family labels."""
    text = text.casefold()
    if "?" in text:
        kind = "question"
    elif re.search(r"\b(set|subset|intersection|membership|category|class|group)\b", text):
        kind = "set"
    elif text.startswith(("if ", "when ", "whenever ", "given ", "conditional on ")):
        kind = "antecedent-first"
    elif re.search(r"\b(row|table|entry|log|record|register|ledger|profile)\b", text):
        kind = "record"
    elif text.startswith(("from ", "out of ", "with ", "of ")):
        kind = "fronted-phrase"
    elif re.search(r"\b(probability|chance|measure|fraction)\b", text):
        kind = "probability"
    else:
        kind = "direct"
    return f"{source}/{slot}/{kind}"


def materialize(row, texts, replacements, role, templates):
    triples = list(row["wording"]["templates"])
    family_ids, template_ids = [], []
    texts = list(texts)
    source = "fourth-writer" if role == "held_transfer" else "w72"
    for position, (slot, attrs) in enumerate([*row["statements"], row["question"]]):
        item = replacements.get(position)
        if item is not None:
            texts[position] = item["text"].format(**attrs)
            triples[position] = [slot, item["index"], item["axis"]]
            family = item["family"]
            template_id = f"successor/{slot}/{item['index']}"
            full_text = item["text"]
        else:
            original_index = triples[position][1]
            full_text = templates[source][slot][original_index]
            family = frame(slot, full_text, source)
            template_id = f"{source}/{slot}/{original_index}"
        if position < len(texts) - 1:
            family_ids.append(family)
            template_ids.append(template_id)
    premise = " ".join(texts[:-1])
    end = 0
    offsets = []
    for text in texts[:-1]:
        end += len(text.encode())
        offsets.append(end)
        end += 1
    question = premise + "\n" + texts[-1]
    world = f"w72/{row['seed']}/{row['split']}/{row['subject']}/{row['index']}"
    return dict(row, prompt=question + "\nAnswer:", statement_ends=offsets,
                question_end=len(question.encode()), world_id=world,
                template_family_ids=family_ids, statement_template_ids=template_ids,
                wording={**row["wording"], "templates": triples, "successor_writer": WRITER,
                         "successor_view": role})


def build(out):
    for split, sha in PINS.items():
        pinned(SOURCE / f"{split}.jsonl.gz", sha)
    pinned(SOURCE / "WORDINGS.json", WORDINGS_PIN)
    pinned(CURVE / "gluesol-held-en.json", OTHER_PIN)
    base = json.loads((SOURCE / "WORDINGS.json").read_text())
    other = json.loads((CURVE / "gluesol-held-en.json").read_text())
    forms, near, max_overlap = family_table(base, other)
    if near:
        raise ValueError("\n".join(map(str, near)))
    templates = {
        "w72": {s: {x["index"]: x["text"] for x in parts["taught"]}
                for s, parts in base["templates"].items()},
        "fourth-writer": {s: {i: x["text"] for i, x in enumerate(items)}
                          for s, items in other["slots"].items()},
    }
    rng = random.Random(9834)
    source_rows = list(read(SOURCE / "train.jsonl.gz"))
    source_texts = [sentences(row) for row in source_rows]
    original = Counter()
    shortlist = []
    changes = defaultdict(dict)
    used = Counter()

    def next_form(options, key):
        selected = options[used[key] % len(options)]
        used[key] += 1
        return selected

    for i, row in enumerate(source_rows):
        for j, (slot, _) in enumerate(row["statements"]):
            if slot in LOGIC:
                n = len(CUE.findall(source_texts[i][j]))
                original["logic"] += 1
                original["two_plus"] += n >= 2
                original["negative_two_plus"] += slot in {"r_ifnot", "r_not"} and n >= 2
                if slot in POSITIVE and n < 2:
                    shortlist.append((i, j, slot))
            elif ("train", slot) in forms and rng.random() < 0.40:
                changes[i][j] = next_form(forms["train", slot], ("train", slot))
    rng.shuffle(shortlist)
    target = round(0.125 * original["logic"]) - original["two_plus"]
    lighter = round(0.04 * original["logic"])
    for i, j, slot in shortlist[:target + lighter]:
        high = target > 0
        variants = [x for x in forms["train", slot] if (len(CUE.findall(x["text"])) >= 2) == high]
        changes[i][j] = next_form(variants, ("logic", slot, high))
        target -= 1

    train = [materialize(row, source_texts[i], changes.get(i, {}), "train", templates)
             for i, row in enumerate(source_rows)]
    paired = []
    eligible = defaultdict(list)
    for i, change in changes.items():
        if change:
            eligible[source_rows[i]["subject"]].append(i)
    # Choose the worlds before rewording and never attach them to held data.
    for subject, indices in sorted(eligible.items()):
        for i in rng.sample(sorted(indices), 160):
            alternatives = {}
            for j, (slot, _) in enumerate(source_rows[i]["statements"]):
                if j in changes[i]:
                    options = [candidate for candidate in forms["train", slot]
                               if candidate["family"] != changes[i][j]["family"]]
                    if not options:
                        options = [candidate for candidate in forms["train", slot]
                                   if candidate["index"] != changes[i][j]["index"]]
                    alternatives[j] = rng.choice(options)
            alternate = materialize(source_rows[i], source_texts[i], alternatives, "paired", templates)
            train[i]["pair_id"] = alternate["pair_id"] = train[i]["world_id"]
            paired.append(alternate)

    held = []
    seen_held_ids = defaultdict(set)
    for i, row in enumerate(read(SOURCE / "other.jsonl.gz")):
        replacements = {}
        slots = [(j, slot) for j, (slot, _) in enumerate(row["statements"]) if ("held", slot) in forms]
        if slots and i % 3 != 0:
            j, slot = slots[i % len(slots)]
            replacements[j] = next_form(forms["held", slot], ("held", slot))
        output = materialize(row, sentences(row), replacements, "held_transfer", templates)
        seen_held_ids[row["subject"]].update(output["statement_template_ids"])
        held.append(output)
    if any(len(ids) < 60 for ids in seen_held_ids.values()):
        raise ValueError("held template breadth below target")

    updated = Counter()
    for row in train:
        for (slot, _), sentence in zip(row["statements"], sentences(row)[:-1], strict=True):
            if slot in LOGIC:
                n = len(CUE.findall(sentence))
                updated["logic"] += 1
                updated["two_plus"] += n >= 2
                updated["negative_two_plus"] += slot in {"r_ifnot", "r_not"} and n >= 2
    if updated["negative_two_plus"] != original["negative_two_plus"]:
        raise ValueError("changed a negative cue distribution")
    if not 0.10 <= updated["two_plus"] / updated["logic"] <= 0.15:
        raise ValueError("logic dose falls outside target")
    train_families = {x for row in train for x in row["template_family_ids"]}
    held_families = {x for row in held for x in row["template_family_ids"]}
    if train_families & held_families:
        raise ValueError("overlapping family ids")

    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for split in FROZEN:
        filename = f"{split}.jsonl.gz"
        shutil.copyfile(SOURCE / filename, out / filename)
        files[filename] = dict(rows=base["rows"][split], sha256=PINS[split])
    for name, rows in (("train", train), ("train_pairs", paired), ("held_transfer", held)):
        filename = f"{name}.jsonl.gz"
        files[filename] = write(out / filename, rows)
    manifest = dict(license="CC0-1.0", source_pins=PINS, source_wordings=WORDINGS_PIN,
                    source_other_wordings=OTHER_PIN, files=files, original_cues=original, train_cues=updated,
                    paired_worlds=len(paired), held_statement_templates={s: len(ids) for s, ids in seen_held_ids.items()},
                    train_family_counts=Counter(x for r in train for x in r["template_family_ids"]),
                    held_family_counts=Counter(x for r in held for x in r["template_family_ids"]),
                    max_new_train_to_held_jaccard=max_overlap, forms={f"{s}/{k}": v for (s, k), v in forms.items()})
    (out / "WORDINGS.json").write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "data")
    build(parser.parse_args().out)

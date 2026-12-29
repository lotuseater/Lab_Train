"""Materialize the w72 modus-tollens panel and matched path-break controls."""

import argparse
from collections import Counter, defaultdict, deque
import gzip
import hashlib
import json
from pathlib import Path
from shutil import copyfile
import random
import re

HERE = Path(__file__).resolve().parent
W72 = HERE.parent / "w72"
DEV_SOURCE = HERE.parent / "catalog-dev-source.jsonl.gz"
DEV_PIN = "627dcbc86c7ed30190d3fa9daf58e9d3da89165112becb5dae2e5de247ab5600"
PINS = {
    "train": "08b7d3d941cb771b9e1a95f3bc0301fc9f7da43d64af0defc520a92d8ccb4fbd",
    "held_all": "e333617afe950ae3cb540c1b1d1e463282cc0d33543a7aae75e34cbd762e6ca8",
    "WORDINGS.json": "c3bee91414787afa7f6e7d22a91986bbf4a50e825215a26c7e4eb021af11281f",
}
LAB_REV = "b31b18b70a8b64d2686bd25dfb6a3724d009ffc1"
SLOTS = {
    "r_fact": ("who", "trait"), "r_not": ("who", "trait"),
    "r_if": ("trait", "trait2"), "r_ifnot": ("trait", "trait2"),
    "r_and": ("trait", "trait2", "trait3"), "q_logic": ("who", "trait"),
}
EXPECTED = {
    "train": {1: 6912, 2: 802, 3: 305, 4: 73, 5: 16},
    "held_all": {1: 253, 2: 41, 3: 24, 4: 7, 5: 2},
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        yield from map(json.loads, stream)


def write(path, rows):
    with path.open("wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as f:
        for row in rows:
            f.write((json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n").encode())
    return dict(rows=len(rows), sha256=sha(path))


def to_cnf(statements, who):
    clauses = []
    for slot, attrs in statements:
        arguments = [attrs[field] for field in SLOTS[slot]]
        if slot in ("r_fact", "r_not"):
            if arguments[0] == who:
                clauses.append(((arguments[1], slot == "r_fact"),))
        else:
            *premises, consequence = arguments
            clauses.append(tuple((part, False) for part in premises) + ((consequence, slot != "r_ifnot"),))
    return clauses


def models(clauses, initial=()):
    """Decide CNF satisfiability with unit propagation and branching."""
    def fit(unresolved, queued, assigned):
        while queued:
            name, sign = queued.pop()
            if name in assigned:
                if assigned[name] != sign:
                    return False
                continue
            assigned[name] = sign
            remaining = []
            for clause in unresolved:
                if (name, sign) in clause:
                    continue
                short = tuple(atom for atom in clause if atom != (name, not sign))
                if not short:
                    return False
                if len(short) == 1:
                    queued.append(short[0])
                else:
                    remaining.append(short)
            unresolved = remaining
        if not unresolved:
            return True
        name, sign = min(unresolved, key=len)[0]
        return (fit(unresolved, [(name, sign)], dict(assigned))
                or fit(unresolved, [(name, not sign)], dict(assigned)))
    return fit([c for c in clauses if len(c) > 1],
               [*initial, *(c[0] for c in clauses if len(c) == 1)], {})


def verdict(statements, who, asked):
    clauses = to_cnf(statements, who)
    positive = models(clauses, [(asked, True)])
    negative = models(clauses, [(asked, False)])
    return {(True, True): "unknown", (True, False): "true",
             (False, True): "false", (False, False): "inconsistent"}[positive, negative]


def witness_paths(row):
    who = row["question"][1]["who"]
    told = set()
    graph = defaultdict(list)
    for i, (slot, attrs) in enumerate(row["statements"]):
        if slot in ("r_fact", "r_not") and attrs["who"] == who:
            told.add(attrs["trait"])
        elif slot == "r_if":
            graph[attrs["trait"]].append((attrs["trait2"], i))
    for asked in sorted(graph.keys() - told):
        paths = {asked: ()}
        queue = deque([asked])
        while queue:
            head = queue.popleft()
            for target, index in graph.get(head, ()):
                if target not in paths:
                    paths[target] = (*paths[head], index)
                    queue.append(target)
        available = {trait: path for trait, path in paths.items() if path and trait not in told}
        if available:
            far = min(available, key=lambda trait: (-len(available[trait]), trait))
            yield asked, far, available[far]


def base_sentences(row):
    raw = row["prompt"].encode()
    boundaries = [0, *row["statement_ends"]]
    return [raw[a:b].decode().strip() for a, b in zip(boundaries, boundaries[1:])]


def sentence(template, values):
    rendered = template.format(**values)
    return rendered[0].upper() + rendered[1:]


def record_text(statements, question, answer):
    strings = [f"{slot}({', '.join(attrs[field] for field in SLOTS[slot])})"
               for slot, attrs in (*statements, question)]
    return "; ".join(strings) + f" => {answer}."


def materialize(world, pair, family, statements, statement_text, question, question_text, templates, answer, witness):
    offsets, end = [], 0
    for text in statement_text:
        end += len(text.encode())
        offsets.append(end)
        end += 1
    body = " ".join(statement_text) + "\n" + question_text
    prompt = body + "\nAnswer:"
    ident = hashlib.sha256(("w72-tollens/" + family + "/" + prompt).encode()).hexdigest()
    return dict(id=ident, world_id=world, group_id=pair, family=family, subject="logic",
                answer=answer, response=answer, formal=record_text(statements, question, answer),
                statements=statements, question=question, prompt=prompt, statement_ends=offsets,
                question_end=len(body.encode()), witness_rules=list(witness), depth=len(witness),
                wording=dict(language="en", templates=templates))


def control(base, texts, metadata, witness, who, asked, slot_table):
    pivot = witness[0]
    first = base[pivot][1]
    tokens = lambda ss: sorted(re.findall(r"\w+|[^\w\s]", " ".join(ss)))
    for j, (slot, second) in enumerate(base[:-1]):
        if slot != "r_if" or j in witness or first["trait2"] == second["trait2"]:
            continue
        a = {**first, "trait2": second["trait2"]}
        b = {**second, "trait2": first["trait2"]}
        trial = list(base)
        trial[pivot], trial[j] = ("r_if", a), ("r_if", b)
        unary = [(v["trait"], v["trait2"]) for k, v in trial if k in ("r_if", "r_ifnot")]
        if len(unary) != len(set(unary)) or any(x == y for x, y in unary):
            continue
        if verdict(trial, who, asked) != "unknown":
            continue
        changed = list(texts)
        for index, attrs in ((pivot, a), (j, b)):
            changed[index] = sentence(slot_table[metadata[index][1]], attrs)
        if tokens(changed) == tokens(texts):
            return trial, changed, [pivot, j]
    return None


def build_split(split, bank):
    part = "held" if split == "held_all" else "taught"
    table = {
        slot: {r["index"]: r["text"] for r in item[part]}
        for slot, item in bank["templates"].items()
    }
    forms = {slot: bank["templates"][slot][part] for slot in ("r_fact", "r_not", "q_logic")}
    pairs, controls = [], []
    depth, candidate_depth, rejected_twins = Counter(), Counter(), Counter()
    excluded = 0
    source = DEV_SOURCE if split == "dev" else W72 / f"{split}.jsonl.gz"
    for row in read(source):
        if row["subject"] != "logic":
            continue
        person = row["question"][1]["who"]
        base = row["statements"]
        texts = base_sentences(row)
        metadata = row["wording"]["templates"][:-1]
        world = f"w72/{row['seed']}/{row['split']}/{row['index']}"
        for asked, far, witness in witness_paths(row):
            attrs = {"who": person, "trait": far}
            negative = [*base, ("r_not", attrs)]
            denied_status = verdict(negative, person, asked)
            if denied_status == "inconsistent":
                excluded += 1
                continue
            if denied_status != "false":
                raise ValueError(f"expected exact false at {world}/{asked}")
            candidate_depth[len(witness)] += 1
            positive = [*base, ("r_fact", attrs)]
            status = verdict(positive, person, asked)
            if status != "unknown":
                rejected_twins[status] += 1
                continue
            pair = f"{world}/{asked}"
            n = len(pairs) // 2
            q_template = forms["q_logic"][n % len(forms["q_logic"])]
            q = ("q_logic", {"who": person, "trait": asked})
            q_text = sentence(q_template["text"], q[1])
            both = []
            for mode, records, answer in (("denied", negative, "false"), ("affirmed", positive, "unknown")):
                slot = records[-1][0]
                options = forms[slot]
                chosen = options[n % len(options)]
                wording = [*metadata, [slot, chosen["index"], chosen["axis"]],
                           ["q_logic", q_template["index"], q_template["axis"]]]
                new_text = [*texts, sentence(chosen["text"], attrs)]
                item = materialize(world, pair, mode, records, new_text, q, q_text, wording, answer, witness)
                both.append(item)
                if split == "held_all" and mode == "denied":
                    changed = control(negative, new_text, metadata, witness, person, asked, table["r_if"])
                    if changed is not None:
                        switched, changed_text, indices = changed
                        example = materialize(world, pair, "path-broken", switched, changed_text,
                                              q, q_text, wording, "unknown", witness)
                        example["swapped_rules"] = indices
                        example["matched_denial_id"] = item["id"]
                        controls.append(example)
            pairs.extend(both)
            depth[len(witness)] += 1
    if split in EXPECTED and dict(candidate_depth) != EXPECTED[split]:
        raise ValueError(f"upstream #5051 census mismatch at {split}: {candidate_depth}")
    return pairs, controls, depth, excluded, rejected_twins


def build(out):
    for key, checksum in PINS.items():
        filename = key if key.endswith(".json") else f"{key}.jsonl.gz"
        if sha(W72 / filename) != checksum:
            raise ValueError(f"invalid source pin: {filename}")
    bank = json.loads((W72 / "WORDINGS.json").read_text())
    train, _, train_depth, train_dropped, train_twins = build_split("train", bank)
    held, controls, held_depth, held_dropped, held_twins = build_split("held_all", bank)
    if {r["world_id"] for r in train} & {r["world_id"] for r in held}:
        raise ValueError("cross-split source world")
    rng = random.Random(9974)
    for rows in (train, held, controls):
        rng.shuffle(rows)
    out.mkdir(exist_ok=True, parents=True)
    files = {
        "train.jsonl.gz": write(out / "train.jsonl.gz", train),
        "held-input.jsonl.gz": write(out / "held-input.jsonl.gz", [dict(id=r["id"], prompt=r["prompt"]) for r in held]),
        "held-key.jsonl.gz": write(out / "held-key.jsonl.gz", held),
        "path-control-input.jsonl.gz": write(out / "path-control-input.jsonl.gz",
                                              [dict(id=r["id"], prompt=r["prompt"]) for r in controls]),
        "path-control-key.jsonl.gz": write(out / "path-control-key.jsonl.gz", controls),
    }
    manifest = dict(license="CC0-1.0", source_pins=PINS, native_reference=LAB_REV,
                    train_pairs_by_depth=train_depth, held_pairs_by_depth=held_depth,
                    control_by_original_depth=Counter(r["depth"] for r in controls),
                    contradictory_dropped=dict(train=train_dropped, held=held_dropped),
                    upstream_negative_candidates=EXPECTED,
                    rejected_affirmed_twins=dict(train=train_twins, held=held_twins), files=files)
    (out / "MANIFEST.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")


CATALOG_FILES = {
    "train.jsonl.gz": "train.jsonl.gz",
    "held_tollens.jsonl.gz": "held-key.jsonl.gz",
    "held_tollens_path.jsonl.gz": "path-control-key.jsonl.gz",
}


def build_catalog(out):
    """Add catalog files beside the frozen train payload."""
    source = HERE / "data"
    frozen = json.loads((source / "MANIFEST.json").read_text())["files"]
    out.mkdir(exist_ok=True, parents=True)
    files = {}
    for dest, original in CATALOG_FILES.items():
        if sha(source / original) != frozen[original]["sha256"]:
            raise ValueError(f"changed frozen payload: {original}")
        if out / dest != source / original:
            copyfile(source / original, out / dest)
        files[dest] = dict(frozen[original], source=original)
    if sha(DEV_SOURCE) != DEV_PIN or sha(W72 / "WORDINGS.json") != PINS["WORDINGS.json"]:
        raise ValueError("changed dev source or wordings")
    bank = json.loads((W72 / "WORDINGS.json").read_text())
    dev, _, _, _, _ = build_split("dev", bank)

    def signature(row):
        return tuple(sorted(json.dumps(x, sort_keys=True) for x in row["statements"])), json.dumps(
            row["question"], sort_keys=True)

    others = [row for name in CATALOG_FILES.values() for row in read(source / name)]
    worlds = {r["world_id"] for r in others}
    ids = {r["id"] for r in others}
    signatures = {signature(r) for r in others}
    rejected = {r["group_id"] for r in dev
                if r["id"] in ids or r["world_id"] in worlds or signature(r) in signatures}
    dev = [r for r in dev if r["group_id"] not in rejected]
    stratum = Counter(str(r["depth"]) for r in dev)
    stats = dict(rows_by_depth=stratum, excluded_overlapping_pairs=len(rejected),
                 worlds=len({r["world_id"] for r in dev}))
    random.Random(10123).shuffle(dev)
    if not dev or len({r["id"] for r in dev}) != len(dev):
        raise ValueError("empty or duplicate dev payload")
    files["dev.jsonl.gz"] = write(out / "dev.jsonl.gz", dev)
    manifest = dict(license="CC0-1.0", files=files, dev_source=DEV_SOURCE.name,
                    dev_source_sha256=DEV_PIN, dev=stats)
    (out / "CATALOG.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")


def score(keys, predictions):
    ids = {row["id"] for row in keys}
    supplied = {}
    for row in predictions:
        ident, answer = row["id"], row["answer"]
        if ident not in ids or ident in supplied or not isinstance(answer, str):
            raise ValueError(f"invalid prediction: {ident}")
        match = re.fullmatch(r"(true|false|unknown)\.?", answer.strip(), flags=re.I)
        supplied[ident] = match[1].casefold() if match else None
    rows, groups = defaultdict(Counter), defaultdict(list)
    for row in keys:
        ident = row["id"]
        correct = supplied.get(ident) == row["answer"]
        for cell in ("all", row["family"], f"depth-{row['depth']}"):
            rows[cell].update(rows=1, missing=ident not in supplied, correct=correct)
        if row["family"] != "path-broken":
            groups[row["group_id"]].append(correct)
    target = Counter(pairs=len(groups), complete=sum(len(x) == 2 and all(x) for x in groups.values()))
    necessity = [r for r in keys if r["family"] == "path-broken"]
    path_pairs = Counter(pairs=len(necessity), complete=sum(
        supplied.get(r["matched_denial_id"]) == "false" and supplied.get(r["id"]) == "unknown"
        for r in necessity))
    return dict(rows=rows, sign_pairs=target, path_pairs=path_pairs)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build")
    b.add_argument("--out", default=HERE / "data", type=Path)
    s = sub.add_parser("score")
    s.add_argument("--key", type=Path, required=True)
    s.add_argument("--path-key", type=Path)
    s.add_argument("--predictions", type=Path, required=True)
    catalog = sub.add_parser("catalog")
    catalog.add_argument("--out", type=Path, default=HERE / "data")
    args = cli.parse_args()
    if args.command == "build":
        build(args.out)
    elif args.command == "catalog":
        build_catalog(args.out.resolve())
    else:
        keys = list(read(args.key))
        if args.path_key:
            keys.extend(read(args.path_key))
        print(json.dumps(score(keys, read(args.predictions)), sort_keys=True, indent=2))

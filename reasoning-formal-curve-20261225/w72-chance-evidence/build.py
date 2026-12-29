"""Derive backward and independent-root observation items from pinned w72 worlds."""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction
import gzip
import hashlib
from itertools import product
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
}
OLD_WORDINGS = "1fdf7ec0924ae9beb8c0384292d9ad647fbc7bf8"
OLD_WORDINGS_SHA = "36c2894a1be08578cb4b40ec6fb2ecbe2a6d0bfdb77d21eac3ee1e4601387f59"
MARGIN = Fraction(1, 200)


@dataclass(frozen=True)
class Chain:
    identity: str
    nodes: tuple
    on: str
    off: str
    prior: Fraction
    rules: tuple
    statements: tuple
    texts: tuple
    templates: tuple

    @property
    def depth(self):
        return len(self.rules)

    @property
    def signature(self):
        return self.nodes, self.on, self.off, self.prior, self.rules


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as f:
        for line in f:
            yield json.loads(line)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def chains(split):
    path = DEV_SOURCE if split == "dev" else W72 / f"{split}.jsonl.gz"
    if sha(path) != (DEV_PIN if split == "dev" else PINS[split]):
        raise ValueError(f"changed source {path}")
    output = []
    for row in read(path):
        if row["subject"] != "ahead":
            continue
        base, = (v for slot, v in row["statements"] if slot == "ch_base")
        root, on = base["x"], base["on"]
        rules = defaultdict(dict)
        off, = {v["state"] for slot, v in row["statements"]
                if slot == "ch_rule" and v["state"] != on}
        for slot, v in row["statements"]:
            if slot == "ch_rule":
                rules[v["y"]][v["x"], v["state"]] = Fraction(v["k"], 10)
        leaf = row["question"][1]["x"]
        nodes, transitions = [root], []
        while nodes[-1] != leaf:
            conditions = rules[nodes[-1]]
            child, = {x for x, state in conditions}
            transitions.append((conditions[child, off], conditions[child, on]))
            nodes.append(child)
        if len(transitions) == 0:
            continue
        if len(row["statements"]) != 2 * len(transitions) + 1:
            raise ValueError("unexpected branching w72 row")
        raw = row["prompt"].encode()
        ends = [0, *row["statement_ends"]]
        texts = tuple(raw[x:y].decode().strip() for x, y in zip(ends, ends[1:]))
        output.append(Chain(
            f"w72/{row['seed']}/{row['split']}/{row['index']}", tuple(nodes), on, off,
            Fraction(base["k"], 10), tuple(transitions), tuple(row["statements"]), texts,
            tuple(row["wording"]["templates"][:-1]),
        ))
    return output


def marginal(chain, initial):
    value = initial
    for off, on in chain.rules:
        value = value * on + (1 - value) * off
    return value


def backward(chain, observed):
    likelihood_on = marginal(chain, Fraction(1))
    likelihood_off = marginal(chain, Fraction(0))
    if not observed:
        likelihood_on, likelihood_off = 1 - likelihood_on, 1 - likelihood_off
    joint = chain.prior * likelihood_on
    total = joint + (1 - chain.prior) * likelihood_off
    return joint / total if total else None


def forward(chain, observed):
    if not (chain.prior if observed else 1 - chain.prior):
        return None
    return marginal(chain, Fraction(observed))


def distance(probability):
    return min(abs(probability - Fraction(2 * i + 1, 20)) for i in range(10))


def rounded(probability):
    value = probability * 10 + Fraction(1, 2)
    return value.numerator // value.denominator * 10


def safe(values):
    return all(x is not None and distance(x) >= MARGIN for x in values)


def formal_record(statements, question):
    def part(slot, fields):
        order = {"ch_base": ("x", "on", "k"), "ch_rule": ("y", "state", "x", "on", "k"),
                 "ch_seen": ("x", "state"), "q_chance": ("x", "on")}
        return f"{slot}({', '.join(str(fields[k]) for k in order[slot])})"
    return "; ".join(part(slot, fields) for slot, fields in (*statements, question))


def make_row(bank, worlds, graphs, family, asked, observations, exact, prior, group, observations_text, indices):
    statements, texts, templates = [], [], []
    for graph in graphs:
        statements.extend(graph.statements)
        texts.extend(graph.texts)
        templates.extend(graph.templates)
    if len(graphs) == 2:
        texts[0] = "The two starting parts are independent. " + texts[0]
    for index, (node, state) in zip(indices, observations, strict=True):
        statements.append(("ch_seen", dict(x=node, state=state)))
        sentence = observations_text[index].format(x=node, state=state)
        texts.append(sentence[0].upper() + sentence[1:])
        templates.append(["ch_seen", index, f"retired-{bank}"])
    graph = graphs[asked]
    node = graph.nodes[-1] if family == "causal" else graph.nodes[0]
    question = ("q_chance", dict(x=node, on=graph.on))
    if bank == "taught":
        query = f"What is the probability that {node} is {graph.on}? Round to the nearest ten percentage points."
    else:
        query = f"Find the chance that {node} is {graph.on}. Report a percentage rounded to the closest multiple of ten."
    ends, end = [], 0
    for text in texts:
        end += len(text.encode())
        ends.append(end)
        end += 1
    body = " ".join(texts) + "\n" + query
    prompt = body + "\nAnswer:"
    answer = f"{rounded(exact)} percent"
    formal = formal_record(statements, question) + f" => {answer}."
    ident = hashlib.sha256(("w72-ch-seen/" + prompt).encode()).hexdigest()
    return dict(id=ident, group_id=group, source_worlds=worlds, subject="ahead",
                family=family, case_type="causal" if family == "causal" else "evidential",
                depth=graph.depth, rules_back=None if family == "causal" else graph.depth,
                state_polarities=[state == graph.on for _, state in observations],
                statements=statements, question=question, formal=formal, prompt=prompt,
                statement_ends=ends, question_end=len(body.encode()), answer=answer,
                rounding_margin=str(distance(exact)), exact=str(exact), prior=str(prior),
                prior_answer=f"{rounded(prior)} percent", prior_correct=rounded(prior) == rounded(exact),
                wording=dict(language="en", writer="deepseek-v4.1-flash",
                             observation_split=bank, templates=templates))


def candidates(chains, bank, cap, obs):
    by_depth = defaultdict(list)
    for chain in chains:
        if chain.depth <= 3 and safe([backward(chain, x) for x in (False, True)]):
            by_depth[chain.depth].append(chain)
    rng = random.Random(9910 if bank == "taught" else 9919)
    for rows in by_depth.values():
        rng.shuffle(rows)
    size = min(len(by_depth[x]) for x in (1, 2, 3))
    source = [c for d in (1, 2, 3) for c in by_depth[d][:size]]
    used = 0

    def observation_indices(count):
        nonlocal used
        indices = [(used + i) % len(obs) for i in range(count)]
        used += count
        return indices

    def row(chains, family, asked, observed, result, prior, group, indices):
        worlds = [c.identity for c in chains]
        return make_row(bank, worlds, chains, family, asked, observed, result, prior, group, obs, indices)

    for chain in source:
        leaf = chain.nodes[-1]
        indices = observation_indices(1)
        for state, sign in ((chain.off, False), (chain.on, True)):
            yield row([chain], "backward", 0, [(leaf, state)], backward(chain, sign), chain.prior,
                      chain.identity + "/backward", indices)
    forward_by_depth = {
        depth: [c for c in source if c.depth == depth and safe([forward(c, x) for x in (False, True)])]
        for depth in (1, 2, 3)
    }
    forward_count = min(cap, *(len(worlds) for worlds in forward_by_depth.values()))
    for depth, compatible in forward_by_depth.items():
        for chain in compatible[:forward_count]:
            root = chain.nodes[0]
            indices = observation_indices(1)
            for state, sign in ((chain.off, False), (chain.on, True)):
                yield row([chain], "causal", 0, [(root, state)], forward(chain, sign),
                          marginal(chain, chain.prior), chain.identity + "/causal", indices)
    taken = set()
    partner_count = 0
    # Prefer equal chain lengths so both asked roots populate the depth
    # stratum. Consume unused sources only within each split.
    for depth in (1, 2, 3):
        paired_at_depth = 0
        for a in source:
            if a.depth != depth or a.identity in taken:
                continue
            b = next((c for c in source if c.depth == depth and c.identity not in taken
                      and (c.on, c.off) == (a.on, a.off) and set(a.nodes).isdisjoint(c.nodes)), None)
            if b is None:
                continue
            taken.update((a.identity, b.identity))
            group = f"{bank}/independent-roots/{partner_count:04d}"
            indices = observation_indices(2)
            for sa, sb, asked in product((False, True), (False, True), range(2)):
                graph = (a, b)[asked]
                observed = [(a.nodes[-1], a.on if sa else a.off), (b.nodes[-1], a.on if sb else a.off)]
                result = backward(graph, (sa, sb)[asked])
                yield row([a, b], "independent-roots", asked, observed, result, graph.prior, group, indices)
            partner_count += 1
            paired_at_depth += 1
            if paired_at_depth == cap // 3:
                break


def distinct(original, protected=()):
    seen = set(protected)
    kept = []
    for chain in original:
        if chain.signature not in seen:
            kept.append(chain)
            seen.add(chain.signature)
    return kept


def write(path, rows):
    with path.open("wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as f:
        for row in rows:
            f.write((json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n").encode())
    return dict(rows=len(rows), sha256=sha(path))


def build(out):
    observation_file = HERE / "OBSERVATIONS.json"
    forms = json.loads(observation_file.read_text())
    if set(forms["taught"]) & set(forms["held"]):
        raise ValueError("overlapping observation templates")
    held_source = distinct(chains("held_all"))
    train_source = distinct(chains("train"), (x.signature for x in held_source))
    train = list(candidates(train_source, "taught", 300, forms["taught"]))
    held = list(candidates(held_source, "held", 30, forms["held"]))
    if {source for r in train for source in r["source_worlds"]} & {
            source for r in held for source in r["source_worlds"]}:
        raise ValueError("source world crosses splits")
    if len({r["id"] for r in (*train, *held)}) != len(train) + len(held):
        raise ValueError("duplicate prompts")
    rng = random.Random(9922)
    rng.shuffle(train)
    rng.shuffle(held)
    out.mkdir(exist_ok=True, parents=True)
    files = {
        "train.jsonl.gz": write(out / "train.jsonl.gz", train),
        "held-input.jsonl.gz": write(out / "held-input.jsonl.gz", [{k: r[k] for k in ("id", "prompt")} for r in held]),
        "held-key.jsonl.gz": write(out / "held-key.jsonl.gz", held),
    }
    counts = {}
    for split, rows in (("train", train), ("held", held)):
        census = defaultdict(Counter)
        for row in rows:
            for cell in ("all", row["family"], f"{row['family']}/{row['depth']}"):
                census[cell].update(rows=1, repeat_prior=row["prior_correct"])
        counts[split] = census
    manifest = dict(license="CC0-1.0", source_pins=PINS, files=files, census=counts,
                    rounding_margin=str(MARGIN), retired_wordings_commit=OLD_WORDINGS,
                    retired_wordings_sha256=OLD_WORDINGS_SHA, observation_sha256=sha(observation_file))
    (out / "MANIFEST.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")


CATALOG_FILES = {
    "train.jsonl.gz": "train.jsonl.gz",
    "held_evidence.jsonl.gz": "held-key.jsonl.gz",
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
    observations = HERE / "OBSERVATIONS.json"
    manifest = json.loads((source / "MANIFEST.json").read_text())
    if sha(observations) != manifest["observation_sha256"]:
        raise ValueError("changed observation wordings")
    forms = json.loads(observations.read_text())["taught"]
    protected = {chain.signature for split in PINS for chain in chains(split)}
    sources = distinct(chains("dev"), protected)
    dev = list(candidates(sources, "taught", 30, forms))
    for row in dev:
        if row["family"] == "independent-roots":
            row["group_id"] = row["group_id"].replace("taught/", "dev/", 1)
    others = [row for name in CATALOG_FILES.values() for row in read(source / name)]
    protected_worlds = {world for row in others for world in row["source_worlds"]}
    worlds = {world for row in dev for world in row["source_worlds"]}
    if worlds & protected_worlds or {r["id"] for r in dev} & {r["id"] for r in others}:
        raise ValueError("dev source or row overlaps frozen train or held")
    stats = dict(rows_by_family_depth=Counter(f"{r['family']}/{r['depth']}" for r in dev),
                 worlds=len(worlds), distinct_sources=len(sources))
    random.Random(10124).shuffle(dev)
    if not dev or len({r["id"] for r in dev}) != len(dev):
        raise ValueError("empty or duplicate dev payload")
    files["dev.jsonl.gz"] = write(out / "dev.jsonl.gz", dev)
    manifest = dict(license="CC0-1.0", files=files, dev_source=DEV_SOURCE.name,
                    dev_source_sha256=DEV_PIN, dev=stats)
    (out / "CATALOG.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")


def score(keys, predictions):
    index = {r["id"]: r for r in keys}
    supplied = {}
    for row in predictions:
        ident, answer = row["id"], row["answer"]
        if ident not in index or ident in supplied or not isinstance(answer, str):
            raise ValueError(f"invalid prediction {ident}")
        match = re.fullmatch(r"(100|[0-9]0|0)\s*(?:%|percent)\.?", answer.strip(), re.I)
        supplied[ident] = f"{int(match[1])} percent" if match else None
    counts, groups = defaultdict(Counter), defaultdict(list)
    for ident, row in index.items():
        ok = supplied.get(ident) == row["answer"]
        labels = ("all", row["family"], f"{row['family']}/{row['depth']}",
                  "prior_tie" if row["prior_correct"] else "evidence_moves_answer")
        for label in labels:
            counts[label].update(rows=1, correct=ok, repeat_prior=row["prior_correct"],
                                 missing=ident not in supplied)
        groups[row["family"], row["group_id"]].append(ok)
    paired = defaultdict(Counter)
    for (family, _), items in groups.items():
        paired[family].update(groups=1, complete=all(items))
    return dict(rows=counts, groups=paired)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    build_p = sub.add_parser("build")
    build_p.add_argument("--out", type=Path, default=HERE / "data")
    score_p = sub.add_parser("score")
    score_p.add_argument("--key", type=Path, required=True)
    score_p.add_argument("--predictions", type=Path, required=True)
    catalog = sub.add_parser("catalog")
    catalog.add_argument("--out", type=Path, default=HERE / "data")
    args = parser.parse_args()
    if args.command == "build":
        build(args.out)
    elif args.command == "catalog":
        build_catalog(args.out.resolve())
    else:
        print(json.dumps(score(read(args.key), read(args.predictions)), sort_keys=True, indent=2))

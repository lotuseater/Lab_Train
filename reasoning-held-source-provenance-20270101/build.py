"""Build the held-only repeated-source provenance panel."""
from fractions import Fraction
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import random

from audit_train import PINS, RULE, audit, closure, load

HOME = Path(__file__).resolve().parent
VERSION = "source-provenance-held-v1"
SEED = 1364201
GOAL = 7
TOPOLOGIES = ("single", "diamond", "cycle")
CASES = ("unreachable", "alias", "one_reachable", "independent", "renamed")
WORLD_COUNT = 24


def topology_key():
    path = HOME.parent / "reasoning-cyclic-implications-20270101/build.py"
    spec = spec_from_file_location("cyclic_topology", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.graph_key


def graphs(rng):
    # A and B each reach both arms. U and V only feed the disconnected arm.
    common = [(0, 4), (0, 5), (1, 4), (1, 5), (4, 7), (5, 6), (7, 8),
              (4, 9), (2, 10), (3, 10), (10, 11), (2, 11)]
    for end in range(12, 16):
        common.extend((start, end) for start in rng.sample(range(end), rng.randint(1, 3)))
    return {
        "single": [*common, (6, 9), (3, 11)],
        "diamond": [*common, (6, 7), (3, 11)],
        "cycle": [*common, (6, 7), (7, 4)],
    }


def canonical_json(row):
    return json.dumps(row, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def write(path, rows):
    blob = gzip.compress("".join(canonical_json(r) + "\n" for r in rows).encode(), mtime=0)
    path.write_bytes(blob)
    return {"rows": len(rows), "sha256": hashlib.sha256(blob).hexdigest()}


def prompt(lang, edges, tags, slots, percent):
    goal = tags[GOAL]
    if lang == "en":
        header = ("An archive routes reports between labeled trays. Each report independently activates with its "
                  "stated probability. Placements with the same report ID activate together, because they are copies "
                  "of one report. An active report reaches every tray that can be reached from any of its placements "
                  "by following the arrows. No other reports start in the archive.")
        rules = [f"A report in {tags[a]} passes to {tags[b]}." for a, b in edges]
        records = [f"Place report {source}, activation probability {percent}%, in {tags[root]}."
                   for source, root in slots]
        question = (f"What is the exact probability in percent that tray {goal} receives at least one active report, "
                    "and how many distinct report IDs can reach it? Give JSON with numeric fields "
                    "probability_percent and source_count.")
    else:
        header = ("Архів пересилає повідомлення між лотками з мітками. Кожне повідомлення стає активним незалежно "
                  "від інших із зазначеною ймовірністю. Записи з однаковим ідентифікатором активуються разом, "
                  "бо це копії одного повідомлення. Активне повідомлення потрапляє до всіх лотків, до яких "
                  "ведуть стрілки від будь-якого місця його початкового розміщення. Інших повідомлень в архіві немає.")
        rules = [f"З лотка {tags[a]} повідомлення переходить до лотка {tags[b]}." for a, b in edges]
        records = [f"Помістіть повідомлення {source} з імовірністю активації {percent}% у лоток {tags[root]}."
                   for source, root in slots]
        question = (f"Яка точна ймовірність у відсотках, що до лотка {goal} дійде принаймні одне активне "
                    "повідомлення, і скільки різних ідентифікаторів можуть до нього дійти? Подайте JSON "
                    "із числовими полями probability_percent і source_count.")
    return "\n".join([header, *rules, *records, question])


def build(repo, out):
    graph_key = topology_key()
    old_graphs = set()
    for pin in PINS:
        _, rows = load(repo, pin)
        for row in rows:
            edges = RULE.findall(row["formal"].partition("=>")[0])
            if edges:
                old_graphs.add(graph_key(edges))
    rng = random.Random(SEED)
    inputs, key, witnesses = [], [], []
    for index in range(WORLD_COUNT):
        for _ in range(1000):
            variants = graphs(rng)
            fingerprints = {kind: graph_key(edges) for kind, edges in variants.items()}
            if len(set(fingerprints.values())) == 3 and not set(fingerprints.values()) & old_graphs:
                old_graphs.update(fingerprints.values())
                break
        else:
            raise ValueError("no independent graph")
        world = f"provenance13642/held/{index:03d}"
        tags = [f"R{x}" for x in rng.sample(range(100, 999), 16)]
        sources = [f"D{x}" for x in rng.sample(range(100, 999), 4)]
        percent = (10, 20, 30, 40)[index % 4]
        arms = {
            "unreachable": [(sources[0], 2), (sources[1], 3)],
            "alias": [(sources[0], 0), (sources[0], 1)],
            "one_reachable": [(sources[0], 0), (sources[1], 3)],
            "independent": [(sources[0], 0), (sources[1], 1)],
            "renamed": [(sources[2], 0), (sources[3], 1)],
        }
        order = list(range(len(variants["single"])))
        rng.shuffle(order)
        for kind, case in product(TOPOLOGIES, CASES):
            slots = arms[case]
            edges = [variants[kind][j] for j in order]
            support = sorted({source for source, root in slots if GOAL in closure(edges, root)})
            probability = 100 * (1 - (1 - Fraction(percent, 100)) ** len(support))
            if probability.denominator != 1:
                raise ValueError("percentage must be exact")
            ident = "pv-" + hashlib.sha256(f"{VERSION}/{world}/{kind}/{case}".encode()).hexdigest()[:20]
            key.append(dict(id=ident, world_id=world, topology=kind, graph_key=fingerprints[kind],
                            case=case, rules=edges, slots=slots, tags=tags,
                            activation_percent=percent, goal=GOAL, source_ids=support,
                            source_count=len(support), probability_percent=probability.numerator))
            for lang in ("en", "uk"):
                inputs.append(dict(id=f"{ident}/{lang}", prompt=prompt(lang, edges, tags, slots, percent)))
        for kind, root, backward in product(TOPOLOGIES, range(4), (False, True)):
            edges = variants[kind]
            clauses = [f"r_if({tags[a].lower()},{tags[b].lower()})" for a, b in edges]
            start, goal = (GOAL, root) if backward else (root, GOAL)
            fact = "r_not" if backward else "r_fact"
            clauses.extend((f"{fact}(person,{tags[start].lower()})", f"q_logic(person,{tags[goal].lower()})"))
            answer = ("false" if backward else "true") if GOAL in closure(edges, root) else "unknown"
            witnesses.append(dict(id=f"{world}/{kind}/{root}/{'backward' if backward else 'forward'}",
                                  world_id=world, split="held", subject="logic", answer=answer,
                                  formal="; ".join(clauses) + f" => {answer}."))
    out.mkdir(parents=True, exist_ok=True)
    files = {"held-input": inputs, "held-key": key, "held-native-witness": witnesses}
    manifest = {"split": "held-only", "generator": VERSION, "seed": SEED, "worlds": WORLD_COUNT,
                "license": "lab-generated", "train_audit": audit(repo),
                "files": {f"{name}.jsonl.gz": write(out / f"{name}.jsonl.gz", rows)
                          for name, rows in files.items()}}
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    build(args.repo, args.out)

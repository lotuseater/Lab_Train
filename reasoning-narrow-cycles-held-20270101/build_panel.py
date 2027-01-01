"""Build a held-only matched narrow implication-cycle diagnostic."""
from argparse import ArgumentParser
from collections import Counter
from itertools import product
import json
from pathlib import Path
import random
import subprocess
import sys

HOME = Path(__file__).resolve().parent
sys.path.insert(0, str(HOME.parent / "reasoning-cyclic-implications-20270101"))
from build import digest, graph_key, positive_edges, read_gzip, write_gzip

VERSION = "narrow-cycles-held-v1"
SEED = 1366201
DEPTHS = range(2, 6)
GROUPS_PER_DEPTH = 16
FORMS = ("ring", "cut")
DIRECTIONS = ("forward", "backward")
EVIDENCE = ("seeded", "off_person", "detached", "branch")
PINS = {
    "432": ("0f027857ba29318b665790e04e54703e6dc26123",
            "reasoning-formal-expanded-20270101/data/train.jsonl.gz"),
    "474": ("c7a7ec2629909f5aa2164a2ee3222bc9f62f5dcc",
            "reasoning-formal-expanded-20270101/path-omission-retention-v1/addon.train.jsonl.gz"),
    "481-train": ("4337a41660163fbab338f4f07a25c0575fe8436d",
                  "reasoning-cyclic-implications-20270101/data/train/formal.jsonl.gz"),
    "481-held": ("4337a41660163fbab338f4f07a25c0575fe8436d",
                 "reasoning-cyclic-implications-20270101/data/held/formal-key.jsonl.gz"),
    "482-held": ("988eaf1e740bec0a343adaaa7b24336de4a747a9",
                 "reasoning-held-source-provenance-20270101/data/held-native-witness.jsonl.gz"),
}
LABELS = (
    ("aspen", "осика"), ("barley", "ячмінь"), ("copper", "мідь"), ("dune", "дюна"),
    ("eagle", "орел"), ("fig", "інжир"), ("ginger", "імбир"), ("honey", "мед"),
    ("island", "острів"), ("jasper", "яшма"), ("karst", "карст"), ("larch", "модрина"),
    ("mint", "м'ята"), ("nutmeg", "мускат"), ("olive", "олива"), ("poppy", "мак"),
    ("raven", "крук"), ("saffron", "шафран"), ("thistle", "будяк"), ("willow", "верба"),
)
NAMES = (("Alina", "Аліна"), ("Denys", "Денис"), ("Halyna", "Галина"),
         ("Ilona", "Ілона"), ("Marko", "Марко"), ("Nazar", "Назар"),
         ("Oksana", "Оксана"), ("Yurii", "Юрій"))


def topology(rng, length):
    ring = [(node, (node + 1) % length) for node in range(length)]
    branch = (0, length)
    ring.append(branch)
    outgoing = Counter(a for a, _ in ring)
    for leaf in range(length + 1, length + 7):
        eligible = [a for a in range(leaf) if outgoing[a] < 2]
        for parent in rng.sample(eligible, rng.choice((1, 1, 2))):
            ring.append((parent, leaf))
            outgoing[parent] += 1
    ring.append((length + 7, length + 8))
    incoming = Counter(b for _, b in ring)
    cut_index = rng.randrange(length - 1)
    anchor, _ = ring[cut_index]
    targets = [b for b in range(length, length + 7) if incoming[b] < 2 and (anchor, b) not in ring]
    if not targets:
        return None
    cut = ring.copy()
    cut[cut_index] = anchor, rng.choice(targets)
    return ring, cut, branch


def prompt(lang, traits, names, statements, goal, voice):
    i = ("en", "uk").index(lang)
    if lang == "en":
        header = ("A workshop uses arbitrary badges. Treat the list as the facts and rules you know. "
                  "Answer true if the claim follows, false if its denial follows, or unknown if neither follows.")
        rules = ("The badge “{a}” always comes with “{b}”.",
                 "Everyone issued “{a}” is also issued “{b}”.")
        positive, negative = "{name} holds “{a}”.", "{name} does not hold “{a}”."
        question = "Claim to check: {name} holds “{a}”."
    else:
        header = ("У майстерні користуються умовними відзнаками. Спирайтеся на наведені факти й правила. "
                  "Відповідайте «так», якщо твердження випливає з них, «ні», якщо випливає його "
                  "заперечення, або «невідомо», якщо не випливає ні те, ні інше.")
        rules = ("Разом із відзнакою «{a}» завжди видають «{b}».",
                 "Кожен, хто отримує відзнаку «{a}», отримує й «{b}».")
        positive, negative = "{name} має відзнаку «{a}».", "{name} не має відзнаки «{a}»."
        question = "Твердження для перевірки: {name} має відзнаку «{a}»."
    lines = []
    for index, (op, a, b) in enumerate(statements):
        if op == "r_if":
            lines.append(rules[(index + voice) % 2].format(a=traits[a][i], b=traits[b][i]))
        else:
            template = positive if op == "r_fact" else negative
            lines.append(template.format(name=names[a][i], a=traits[b][i]))
    return "\n".join([header, *lines, question.format(name=names[0][i], a=traits[goal][i])])


def rows_for_world(rng, world, length, graph, shapes):
    traits = rng.sample(LABELS, length + 10)
    names = rng.sample(NAMES, 2)
    ring, cut, branch = graph
    positions = list(range(len(ring) + 2))
    rng.shuffle(positions)
    voice = rng.randrange(2)
    for (form, rules), direction, evidence in product(zip(FORMS, (ring, cut)), DIRECTIONS, EVIDENCE):
        src, goal = branch if evidence == "branch" else (0, length - 1)
        backward = direction == "backward"
        if backward:
            src, goal = goal, src
        if evidence == "detached":
            src = length + 7
        fact = ("r_not" if backward else "r_fact", int(evidence == "off_person"), src)
        slots = [*(("r_if", a, b) for a, b in rules), fact, ("r_not", 0, length + 9)]
        statements = [slots[j] for j in positions]
        wire = []
        for op, a, b in statements:
            left = traits[a][0] if op == "r_if" else names[a][0].lower()
            wire.append(f"{op}({left},{traits[b][0]})")
        wire.append(f"q_logic({names[0][0].lower()},{traits[goal][0]})")
        settled = evidence == "branch" or (form == "ring" and evidence == "seeded")
        answer = ("false" if backward else "true") if settled else "unknown"
        ident = "nc-" + digest(f"{world}/{form}/{direction}/{evidence}".encode())[:20]
        native = dict(id=ident, world_id=world, topology=form, evidence=evidence, direction=direction,
                      graph_key=shapes[form], cycle_length=length, split="held", subject="logic",
                      formal="; ".join(wire) + f" => {answer}.", answer=answer)
        yield native, [dict(id=f"{ident}/{lang}", prompt=prompt(lang, traits, names, statements, goal, voice))
                       for lang in ("en", "uk")]


def build(repo, out):
    out.mkdir(parents=True, exist_ok=True)
    occupied, pins = set(), {}
    for name, (rev, path) in PINS.items():
        blob = subprocess.check_output(["git", "-C", str(repo), "show", f"{rev}:{path}"])
        rows = read_gzip(blob)
        pins[name] = {"commit": rev, "path": path, "rows": len(rows), "sha256": digest(blob)}
        for row in rows:
            if edges := positive_edges(row["formal"]):
                occupied.add(graph_key(edges))
    rng = random.Random(SEED)
    keyed, inputs = [], []
    for length, index in product(DEPTHS, range(GROUPS_PER_DEPTH)):
        for _ in range(10000):
            graph = topology(rng, length)
            if graph is None:
                continue
            shapes = {form: graph_key(edges) for form, edges in zip(FORMS, graph[:2], strict=True)}
            if len(set(shapes.values())) == 2 and not occupied.intersection(shapes.values()):
                occupied.update(shapes.values())
                break
        else:
            raise ValueError("failed to allocate a disjoint graph")
        world = f"narrow13662/{length}/{index:02d}"
        for native, language in rows_for_world(rng, world, length, graph, shapes):
            keyed.append(native)
            inputs.extend(language)
    key = [{k: row[k] for k in ("id", "world_id", "topology", "evidence", "direction", "cycle_length", "answer")}
           for row in keyed]
    files = {}
    for name, rows in [("held_narrow", keyed), ("held-input", inputs), ("held-key", key)]:
        file = out / f"{name}.jsonl.gz"
        write_gzip(file, rows)
        files[file.name] = {"rows": len(rows), "sha256": digest(file.read_bytes())}
    manifest = {"id": VERSION, "split": "held-only", "seed": SEED, "license": "lab-generated",
                "worlds": len(DEPTHS) * GROUPS_PER_DEPTH, "graph_screen": pins, "files": files}
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    build(args.repo, args.out)

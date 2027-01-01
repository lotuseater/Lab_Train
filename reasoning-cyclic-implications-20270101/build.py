"""Build bilingual implication-cycle contrasts and disjoint graph families."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import product
import gzip
import json
from pathlib import Path
import random
import subprocess

BASE_PIN = "c7a7ec2629909f5aa2164a2ee3222bc9f62f5dcc"
BASE = "reasoning-formal-expanded-20270101"
BASE_FILES = (f"{BASE}/data/train.jsonl.gz",
              f"{BASE}/path-omission-retention-v1/addon.train.jsonl.gz")
VOCAB = {
    "train": [
        ("amber", "бурштин"), ("birch", "береза"), ("coral", "корал"),
        ("dew", "роса"), ("elm", "в'яз"), ("fern", "папороть"),
        ("granite", "граніт"), ("heather", "верес"), ("iris", "півники"),
        ("jade", "нефрит"), ("kite", "шуліка"), ("linen", "льон"),
        ("maple", "клен"), ("nettle", "кропива"), ("opal", "опал"),
        ("pine", "сосна"), ("reed", "очерет"), ("sage", "шавлія"),
    ],
    "held": [
        ("acorn", "жолудь"), ("basalt", "базальт"), ("cedar", "кедр"),
        ("dahlia", "жоржина"), ("ebony", "чорне дерево"), ("flint", "кремінь"),
        ("garnet", "гранат"), ("hazel", "ліщина"), ("ivory", "слонова кістка"),
        ("juniper", "ялівець"), ("kelp", "ламінарія"), ("lilac", "бузок"),
        ("mica", "слюда"), ("oat", "овес"), ("pearl", "перлина"),
        ("quartz", "кварц"), ("rosemary", "розмарин"), ("spruce", "ялина"),
    ],
}
NAMES = {
    "train": [("Ada", "Ада"), ("Marta", "Марта"), ("Olena", "Олена"), ("Petro", "Петро"),
              ("Nina", "Ніна"), ("Ivan", "Іван"), ("Luka", "Лука"), ("Orest", "Орест")],
    "held": [("Emma", "Емма"), ("Iryna", "Ірина"), ("Sofia", "Софія"), ("Bohdan", "Богдан"),
             ("Roman", "Роман"), ("Taras", "Тарас"), ("Vira", "Віра"), ("Yana", "Яна")],
}
TEXT = {
    ("train", "en"): (
        "The labels in this register are arbitrary. Use only these notes. For the claim, answer true if it follows, false if its negation follows, or unknown otherwise.",
        ("Anyone with label “{a}” also has label “{b}”.",
         "Having “{a}” is enough to establish “{b}” for the same person."),
        "{p} has label “{a}”.", "{p} does not have label “{a}”.",
        "Claim: {p} has label “{a}”.",
    ),
    ("train", "uk"): (
        "Позначки в реєстрі умовні. Спирайтеся лише на ці записи. Відповідайте «так», якщо твердження випливає з них, «ні», якщо випливає його заперечення, або «невідомо» в решті випадків.",
        ("Кожен, хто має позначку «{a}», має також позначку «{b}».",
         "Позначки «{a}» досить, щоб зробити висновок, що та сама особа має позначку «{b}»."),
        "{p} має позначку «{a}».", "{p} не має позначки «{a}».",
        "Твердження: {p} має позначку «{a}».",
    ),
    ("held", "en"): (
        "Treat the following as the complete rule sheet for an invented filing system. Mark the proposed statement true, false, or unknown according to what the sheet guarantees.",
        ("The sheet assigns “{b}” to every person it marks “{a}”.",
         "Whenever a person is marked “{a}”, the sheet requires marking that person “{b}” as well."),
        "The entry for {p} includes “{a}”.", "The entry explicitly excludes “{a}” for {p}.",
        "Proposed statement: the entry for {p} includes “{a}”.",
    ),
    ("held", "uk"): (
        "Уявіть, що перед вами всі правила вигаданої картотеки. Оцініть наведене твердження лише за ними. Варіанти відповіді: «так», «ні» або «невідомо».",
        ("Усім, кого в картотеці відмічено як «{a}», присвоюють також позначку «{b}».",
         "Якщо особу відмітили як «{a}», для неї обов'язкова також позначка «{b}»."),
        "У картці зазначено, що {p} має позначку «{a}».",
        "У картці прямо зазначено, що {p} не має позначки «{a}».",
        "На перевірку: {p} має позначку «{a}».",
    ),
}
WORDS = {"en": {"true": "true", "false": "false", "unknown": "unknown"},
         "uk": {"true": "так", "false": "ні", "unknown": "невідомо"}}


def digest(data):
    return sha256(data).hexdigest()


def read_gzip(blob):
    return [json.loads(line) for line in gzip.decompress(blob).splitlines()]


def write_gzip(path, rows):
    raw = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
                  for r in rows).encode()
    path.write_bytes(gzip.compress(raw, mtime=0))


def graph_key(edges):
    """Name- and order-invariant directed color refinement. Refuse even hash ties."""
    vertices = {v for edge in edges for v in edge}
    incoming = {v: [] for v in vertices}
    outgoing = {v: [] for v in vertices}
    for start, end in edges:
        incoming[end].append(start)
        outgoing[start].append(end)
    colors = dict.fromkeys(vertices, "0")
    for _ in range(len(vertices)):
        colors = {
            v: digest(json.dumps([colors[v], sorted(colors[w] for w in incoming[v]),
                                  sorted(colors[w] for w in outgoing[v])]).encode())
            for v in vertices
        }
    return digest("".join(sorted(colors.values())).encode())


def positive_edges(formal):
    edges = []
    for clause in formal.partition("=>")[0].split(";"):
        op, _, args = clause.strip().partition("(")
        if op == "r_if":
            edges.append(tuple(a.strip() for a in args.rstrip().removesuffix(")").split(",")))
    return edges


def topology(rng, length):
    # The extra predicates have arrows only from the cycle or earlier branches.
    core = list(zip(range(length), list(range(1, length)) + [0]))
    edges = [*core, (0, length)]
    for leaf in range(length + 1, length + 7):
        for parent in rng.sample(range(leaf), rng.randint(1, min(3, leaf))):
            edges.append((parent, leaf))
    cut_index = length - 2
    stable = (0, length)
    cut = list(edges)
    cut[cut_index] = length - 2, length + 6
    if len(set(cut)) != len(cut):
        return None
    return edges, cut, stable


def prompt(split, lang, traits, names, statements, goal, styles):
    i = ("en", "uk").index(lang)
    head, rules, yes, no, question = TEXT[split, lang]

    def render(statement, style):
        op, a, b = statement
        if op == "r_if":
            return rules[style].format(a=traits[a][i], b=traits[b][i])
        return (yes if op == "r_fact" else no).format(p=names[a][i], a=traits[b][i])

    context = "\n".join(render(s, style) for s, style in zip(statements, styles, strict=True))
    return "\n".join([head, context, question.format(p=names[0][i], a=traits[goal][i])])


def world_rows(split, index, length, topologies, rng):
    traits = rng.sample(VOCAB[split], length + 8)
    names = rng.sample(NAMES[split], 2)
    world = f"cyclic13626/{split}/{length}/{index:03d}"
    ring, cut, stable = topologies
    order = list(range(len(ring) + 2))
    rng.shuffle(order)
    styles = [rng.randrange(2) for _ in order]
    for (form, edges), backward, evidence in product(
        (("ring", ring), ("cut", cut)), (False, True), ("seeded", "off_person", "branch")
    ):
        src, goal = stable if evidence == "branch" else (0, length - 1)
        if backward:
            src, goal = goal, src
        root = ("r_not" if backward else "r_fact", int(evidence == "off_person"), src)
        noise = ("r_not", 0, length + 7)
        originals = [*(("r_if", a, b) for a, b in edges), root, noise]
        statements = [originals[j] for j in order]
        gold = ("false" if backward else "true") if (
            evidence == "branch" or (form == "ring" and evidence == "seeded")
        ) else "unknown"
        formal = []
        for op, a, b in statements:
            left = traits[a][0] if op == "r_if" else names[a][0].lower()
            formal.append(f"{op}({left},{traits[b][0]})")
        formal.append(f"q_logic({names[0][0].lower()},{traits[goal][0]})")
        direction = "backward" if backward else "forward"
        row = {"id": f"{world}/{form}/{direction}/{evidence}", "world_id": world,
               "split": split, "subject": "logic", "formal": "; ".join(formal) + f" => {gold}.",
               "answer": gold, "cycle_length": length, "topology": form, "direction": direction,
               "evidence": evidence, "graph_key": graph_key(edges)}
        yield row, [dict(id=f"{row['id']}/{lang}", language=lang, world_id=world,
                         prompt=prompt(split, lang, traits, names, statements, goal, styles),
                         answer=WORDS[lang][gold]) for lang in ("en", "uk")]


def build(repo, out):
    seen_graphs, pins = set(), {}
    expanded_blob = None
    for path in BASE_FILES:
        blob = subprocess.check_output(["git", "-C", str(repo), "show", f"{BASE_PIN}:{path}"])
        if path == BASE_FILES[0]:
            expanded_blob = blob
        rows = read_gzip(blob)
        pins[path] = {"sha256": digest(blob), "rows": len(rows)}
        seen_graphs.update(graph_key(edges) for row in rows if (edges := positive_edges(row["formal"])))

    out.mkdir(parents=True, exist_ok=True)
    manifest = {"baseline_commit": BASE_PIN, "baseline_inputs": pins, "files": {},
                "recipe": "cyclic-implication-v1", "license": "lab-generated",
                "graph_split": "directed positive-rule refinement, no shared signatures across any worlds or with pinned train",
                "split_policy": "train files only for training. held prompts and separate scoring keys are eval-only."}
    for split, seed, count in (("train", 1362601, 48), ("held", 1362602, 16)):
        rng = random.Random(seed)
        rows, natural = [], []
        for length in range(2, 6):
            for index in range(count):
                for _ in range(10000):
                    candidate = topology(rng, length)
                    if candidate is None:
                        continue
                    keys = {graph_key(edges) for edges in candidate[:2]}
                    if len(keys) == 2 and not keys & seen_graphs:
                        seen_graphs.update(keys)
                        break
                else:
                    raise ValueError("could not allocate a new graph")
                for row, bilingual in world_rows(split, index, length, candidate, rng):
                    rows.append(row)
                    natural.extend(bilingual)
        outputs = {"train/formal": rows, "train/bilingual": natural} if split == "train" else {
            "held/formal-key": rows,
            "held/input": [{k: r[k] for k in ("id", "prompt")} for r in natural],
            "held/key": [{k: r[k] for k in ("id", "language", "answer", "world_id")} for r in natural],
        }
        for name, entries in outputs.items():
            file = out / f"{name}.jsonl.gz"
            file.parent.mkdir(exist_ok=True)
            write_gzip(file, entries)
            manifest["files"][file.relative_to(out).as_posix()] = {"rows": len(entries), "sha256": digest(file.read_bytes())}
        manifest[split] = {"seed": seed, "worlds": count * 4, "labels": dict(Counter(r["answer"] for r in rows))}
    train_blob = (out / "train/formal.jsonl.gz").read_bytes()
    parent_manifest = json.loads(subprocess.check_output(
        ["git", "-C", str(repo), "show", f"{BASE_PIN}:{BASE}/data/MANIFEST.json"]
    ))
    manifest["registration"] = {
        "bank_id": "formal-v1-w72-refresh-expanded-cyclic-implication-v1",
        "mode": "opt-in Stage A exact typed warm start",
        "parent_train": BASE_FILES[0],
        "append_train": "train/formal.jsonl.gz",
        "composed_train_sha256": digest(expanded_blob + train_blob),
        "composed_train_rows": pins[BASE_FILES[0]]["rows"] + manifest["files"]["train/formal.jsonl.gz"]["rows"],
        "scoring_sha256": {
            name: entry["sha256"] for name, entry in parent_manifest["evaluation"].items()
        } | {"held_cyclic.jsonl.gz": manifest["files"]["held/formal-key.jsonl.gz"]["sha256"]},
        "held_is_scoring_only": True,
    }
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    build(args.repo, args.out)

"""Cross renaming and rule order independently for signed reasoning development."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import importlib.util
from itertools import product
import json
from pathlib import Path
import random
import re


HERE = Path(__file__).resolve().parent
ORACLE_PATH = HERE.parent / "mixed-topic-27b/candidates/coverage-20261228/graph.py"
spec = importlib.util.spec_from_file_location("release_oracle", ORACLE_PATH)
logic = importlib.util.module_from_spec(spec)
spec.loader.exec_module(logic)
LANGS = ("en", "uk")
LABELS = {"en": ("true", "false", "unknown"), "uk": ("істина", "хиба", "невідомо")}
SHAPES = ("ceramic log", "print log", "display log")
UK_SHAPES = ("Журнал кераміки", "Журнал друку", "Журнал експозиції")
ATOM = r"[A-Z]{2}[2-9]"


def render(lang, family, root, tickets, chosen, rules, target):
    en = lang == "en"
    heading = SHAPES[family] if en else UK_SHAPES[family]
    header = f"Recorded entry: {root}." if en else f"Записано: {root}."
    status = ("filed", "unfiled") if en else ("є", "немає запису")
    marks = " / ".join(f"{tag}={status[i != chosen]}" for i, tag in enumerate(tickets))
    records = []
    for premises, result in rules:
        antecedents = (" and " if en else " і ").join(premises)
        if result.startswith("-"):
            result = ("not " if en else "не ") + result[1:]
        records.append(f"If {antecedents}, record {result}." if en else f"Якщо {antecedents}, запишіть {result}.")
    ask = (f"Verdict on {target}? Reply with true, false or unknown. Unfiled means no fact. "
           "Use false only when the opposite follows.") if en else (
           f"Вердикт щодо {target}? Напишіть «істина», «хиба» або «невідомо». "
           "Відсутність запису не є запереченням. Хиба лише коли випливає заперечення.")
    return "\n".join((heading, header, marks, *records, ask))


def parse(text, lang):
    _, h, marks, *rows, ask = text.splitlines()
    en = lang == "en"
    root, = re.findall(ATOM, h)
    ticket, = [s.split("=")[0] for s in marks.split(" / ") if s.endswith("=filed" if en else "=є")]
    target, = re.findall(ATOM, ask)
    rules = []
    for line in rows:
        pattern = r"If (.+), record (.+)\." if en else r"Якщо (.+), запишіть (.+)\."
        premises, result = re.fullmatch(pattern, line).groups()
        prefix = "not " if en else "не "
        if result.startswith(prefix):
            result = "-" + result[len(prefix):]
        rules.append((tuple(re.findall(ATOM, premises)), result))
    return (root, ticket), rules, target


def network(depth, family, sources):
    # Shared chain, then mutually exclusive signed exits. Shortcuts requiring the
    # unfiled tickets cannot activate. Varied dead-end edges distinguish graph shapes.
    positive, negative, absent, target = depth, depth+1, depth+2, depth+3
    rules = [((i-1,), i) for i in range(1, depth)]
    rules += [((depth-1, positive), target), ((depth-1, negative), -target)]
    for i, p in enumerate(sources):
        dest = depth+4+i
        premises = ((p, positive) if (i+family)%3 == 0 else
                    (p, negative) if (i+family)%3 == 1 else (p, absent))
        rules.append((premises, dest))
    return rules, (positive, negative, absent), target


def generate():
    rng = random.Random(742824)
    prefixes = "BA BC BD BE BF BG BH BJ BK BL BM BN DA DC DD DE DF DG DH DJ DK DL DM DN".split()
    alphabet = [prefix+n for prefix in prefixes for n in "23456789"]
    for depth in (6, 7, 8):
        distinct = rng.sample(list(product(range(depth), repeat=3)), 24)
        for n in range(24):
            family = n % 3
            abstract, tickets, target = network(depth, family, distinct[n])
            ids = rng.sample(alphabet, depth+7)
            renamed = ids[1:] + ids[:1]
            first = rng.sample(range(len(abstract)), len(abstract))
            second = rng.sample(range(len(abstract)), len(abstract))
            while first == second:
                second = rng.sample(range(len(abstract)), len(abstract))
            world = f"signed-rendering-dev-{depth}-{n:02d}"
            for naming, ordering, verdict in product((0, 1), (0, 1), range(3)):
                names = (ids, renamed)[naming]
                ordered = (first, second)[ordering]
                rules = [(tuple(names[p] for p in abstract[i][0]),
                          ("-" if abstract[i][1] < 0 else "")+names[abs(abstract[i][1])]) for i in ordered]
                for lang in LANGS:
                    prompt = render(lang, family, names[0], [names[t] for t in tickets], verdict, rules, names[target])
                    seen_facts, seen_rules, query = parse(prompt, lang)
                    depths, _ = logic.closure(seen_facts, seen_rules)
                    actual = logic.oracle(seen_facts, seen_rules, query)
                    expected = LABELS["en"][verdict]
                    symbol = query if verdict == 0 else "-" + query
                    if (seen_rules != rules or actual != expected or
                            (verdict != 2 and depths.get(symbol) != depth)):
                        raise ValueError("visible oracle mismatch")
                    identifier = f"{world}-{lang}-{naming}{ordering}{verdict}"
                    yield {"id": identifier, "prompt": prompt}, {
                        "id": identifier, "group_id": world, "language": lang, "cell": [naming, ordering, verdict],
                        "label": LABELS[lang][verdict], "verdict": expected,
                        "matched_depth": depth, "proof_depth": depth if verdict != 2 else None,
                    }


def build(out):
    rows = list(generate())
    bags = defaultdict(set)
    for r, k in rows:
        bags[k["group_id"], k["language"], k["cell"][0]].add(tuple(sorted(re.findall(r"\w+|[^\w\s]", r["prompt"]))))
    if any(len(b) != 1 for b in bags.values()):
        raise ValueError("surface intervention changed the word or punctuation bag")
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for name, index in (("dev-input", 0), ("dev-key", 1)):
        path = out/f"{name}.jsonl.gz"
        raw = "".join(json.dumps(x[index], sort_keys=True, ensure_ascii=False)+"\n" for x in rows)
        path.write_bytes(gzip.compress(raw.encode(), mtime=0))
        files[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest = {"seed": 742824, "split": "development-only", "license": "CC0-1.0", "files": files,
                "worlds": len(bags)//4, "rows": len(rows),
                "labels": Counter(k["verdict"] for _, k in rows),
                "oracle_sha256": hashlib.sha256(ORACLE_PATH.read_bytes()).hexdigest(),
                "source": "Original civilian rule logs and synthetic placeholder codes"}
    (out/"MANIFEST.json").write_text(json.dumps(manifest, sort_keys=True, indent=2)+"\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=HERE/"data")
    build(p.parse_args().out)

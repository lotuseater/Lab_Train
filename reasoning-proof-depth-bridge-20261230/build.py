"""Original bilingual medium-depth, signed Horn proof bridge."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import random

# (antecedents, head, negative). Each auxiliary is an independently seeded chain.
def graph(depth, widths, held):
    rules = []
    roots = ["root"]
    for level, width in enumerate(widths, 1):
        inputs = [roots[-1]]
        if level == 1:
            inputs.insert(0, "firstAnchor")
        elif width >= 0:
            previous = f"b{level}x0"
            for step in range(1, width + 1):
                node = f"b{level}x{step}"
                rules.append(((previous,), node, False))
                previous = node
            inputs.append(previous)
        node = f"p{level}"
        rules.append((tuple(inputs), node, False))
        roots.append(node)
    if held:
        previous = "held0"
        for step in range(1, depth):
            node = f"held{step}"
            rules.append(((previous,), node, False))
            previous = node
        tail = (roots[-1], previous)
    else:
        tail = (roots[-1], "extra")
    rules.append((tail, "goal", False))
    heads = {head for _, head, _ in rules}
    facts = {a for ant, _, _ in rules for a in ant if a not in heads}
    return rules, facts


def signature(rules):
    heads = {head: ant for ant, head, _ in rules}
    def visit(node):
        return "(" + "".join(sorted(visit(a) for a in heads[node])) + ")" if node in heads else "L"
    return visit("goal")


def text(lang, held, facts, rules, target, question):
    if lang == "en":
        intro = "Each code denotes membership in a collection." if not held else "Use only the enrolment notes below."
        fact = (lambda person, trait: f"{person} has code {trait}.")
        rule = (lambda a, head, neg: ("A person with " + " and ".join(a) + " is recorded as "
                                     + ("lacking " if neg else "having ") + head + "."))
        if held:
            rule = lambda a, head, neg: ("Record " + ("absence of " if neg else "membership in ") + head
                                         + " for anyone listed under " + " and ".join(a) + ".")
        query = f"Does {target} have code {question}? Answer true, false, or unknown."
    else:
        intro = "Кожен код означає належність до колекції." if not held else "Спирайтеся лише на ці записи про членство."
        fact = lambda person, trait: f"У картці {person} є код {trait}."
        rule = lambda a, head, neg: ("Якщо людина має " + " і ".join(a) + ", то в неї "
                                    + ("немає " if neg else "є ") + head + ".")
        if held:
            rule = lambda a, head, neg: ("Позначте " + ("відсутність " if neg else "наявність ") + head
                                         + " для кожного, кого внесено до " + " і ".join(a) + ".")
        query = f"Чи є код {question} у картці {target}? Відповідайте true, false або unknown."
    lines = [fact(person, trait) for person, trait in facts] + [rule(*r) for r in rules]
    return "\n".join([intro, *lines, query])


def records(split):
    held = split == "held"
    words = ("VX", "WY") if held else ("AP", "BT")
    for depth in range(6, 10):
        rng = random.Random(11566_000 + depth + 100 * held)
        seen = set()
        for index in range(32 if held else 112):
            while True:
                widths = [rng.randrange(-1, max(1, i)) for i in range(depth - 1)]
                rules, roots = graph(depth, widths, held)
                sig = signature(rules)
                if sig not in seen:
                    seen.add(sig)
                    break
            neg = bool(index % 2)
            rules[-1] = (rules[-1][0], "goal", neg)
            pool = sorted(roots | {head for _, head, _ in rules} | {"decoy"})
            ids = rng.sample(range(100, 999), len(pool))
            names = {n: f"{words[0]}{k}" for n, k in zip(pool, ids, strict=True)}
            renamed = [(tuple(names[a] for a in ant), names[head], sign) for ant, head, sign in rules]
            rng.shuffle(renamed)
            people = tuple(f"{words[1]}{n}" for n in rng.sample(range(100, 999), 2))
            order = sorted(roots | {"decoy"})
            rng.shuffle(order)
            group = f"depth-bridge-{split}-{depth}-{index:03}"
            for intact in (True, False):
                facts = [(people[(n == "root" and not intact) or (n == "decoy" and intact)], names[n])
                         for n in order]
                answer = ("false" if neg else "true") if intact else "unknown"
                for lang in ("en", "uk"):
                    yield {
                        "id": f"{group}/{lang}/{int(intact)}", "group_id": group,
                        "language": lang, "topic": "logic-depth-bridge",
                        "prompt": text(lang, held, facts, renamed, people[0], names["goal"]),
                        "response": answer, "depth_cell": depth, "intact": intact,
                    }


def write(out):
    out.mkdir(parents=True, exist_ok=True)
    manifest = {"license": "CC0-1.0", "files": {}}
    for split in ("train", "held"):
        rows = list(records(split))
        for suffix, selection in (
            [("train", rows)] if split == "train" else [
                ("held-input", [{k: r[k] for k in ("id", "prompt")} for r in rows]),
                ("held-key", [{k: v for k, v in r.items() if k != "prompt"} for r in rows]),
            ]
        ):
            raw = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in selection)
            stream = io.BytesIO()
            with gzip.GzipFile(fileobj=stream, mode="wb", mtime=0) as gz:
                gz.write(raw.encode())
            payload = stream.getvalue()
            name = f"{suffix}.jsonl.gz"
            (out / name).write_bytes(payload)
            manifest["files"][name] = {"rows": len(rows), "sha256": hashlib.sha256(payload).hexdigest()}
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "data")
    write(parser.parse_args().out)

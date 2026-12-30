"""Two equal-depth chains, crossed queries and reciprocal root ownership."""
import argparse
import gzip
import hashlib
import io
import itertools
import json
from pathlib import Path
import random

LABELS = ("agate agave amethyst aspen birch carnelian celadon chestnut citrine cypress garnet "
          "hemlock hibiscus iris juniper lapis larch lilac marigold nickel obsidian ochre "
          "onyx peridot poplar rosemary sandalwood sapphire sorrel spruce tangerine titanium "
          "tourmaline violet walnut zinc").split()
PEOPLE = ("Asterin", "Cavell", "Daven", "Elvine", "Falren", "Ismer", "Luneth", "Nivara")


def rows():
    rng = random.Random(125470)
    for depth, _ in itertools.product(range(2, 6), range(24)):
        people = rng.sample(PEOPLE, 2)
        first, second = (list(x) for x in itertools.batched(rng.sample(LABELS, 2 * (depth + 1)), depth + 1))
        world = f"eqdepth-{rng.getrandbits(64):016x}"
        chains = (first, second)
        negative = rng.randrange(2)
        facts = [["r_fact", {"who": person, "trait": chain[0]}]
                 for person, chain in zip(people, chains, strict=True)]
        rules = []
        for i, chain in enumerate(chains):
            for step, (a, b) in enumerate(zip(chain, chain[1:])):
                sign = (i == negative and step == depth - 1)
                rules.append(["r_ifnot" if sign else "r_if", {"trait": a, "trait2": b}])
        rng.shuffle(rules)
        for swapped in (0, 1):
            bindings = [["r_fact", dict(fields, who=people[i ^ swapped])] for i, (_, fields) in enumerate(facts)]
            statements = bindings + rules
            for person, goal in itertools.product(range(2), repeat=2):
                answer = "unknown" if person ^ swapped != goal else "false" if goal == negative else "true"
                question = ["q_logic", {"who": people[person], "trait": chains[goal][-1]}]
                form = "; ".join(f"{op}({', '.join(f.values())})" for op, f in [*statements, question])
                for lang in ("en", "uk"):
                    text, ends = "", []
                    for op, f in statements:
                        if op == "r_fact":
                            clause = (f"{f['who']} is enrolled under the {f['trait']} label."
                                      if lang == "en" else f"У списку {f['who']} має мітку {f['trait']}.")
                        elif lang == "en":
                            flag = "lacks" if op == "r_ifnot" else "carries"
                            clause = f"Whoever carries the {f['trait']} label {flag} the {f['trait2']} label."
                        else:
                            flag = "не має" if op == "r_ifnot" else "має"
                            clause = f"Кожен із міткою {f['trait']} {flag} мітку {f['trait2']}."
                        text += (" " if text else "") + clause
                        ends.append(len(text.encode()))
                    f = question[1]
                    query = (f"Does {f['who']} carry the {f['trait']} label?" if lang == "en"
                             else f"Чи має {f['who']} мітку {f['trait']}?")
                    body = text + "\n" + query
                    yield {
                        "id": f"{world}/{lang}/{swapped}/{person}/{goal}", "world_id": world,
                        "group_id": world, "swapped": swapped, "person_index": person, "goal_index": goal,
                        "depth": depth, "subject": "logic", "split": "held", "answer": answer,
                        "prompt": body + ("\nAnswer:" if lang == "en" else "\nВідповідь:"),
                        "formal": form + f" => {answer}.", "question": question,
                        "statement_ends": ends, "question_end": len(body.encode()), "statements": statements,
                        "wording": {"language": lang, "writer": "program:equal-depth-12547"},
                        "licence": "CC0-1.0",
                    }


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    raw = list(rows())
    manifest = {"license": "CC0-1.0", "eval_only": True, "seed": 125470, "worlds": 96, "files": {}}
    for lang in ("en", "uk"):
        subset = [r for r in raw if r["wording"]["language"] == lang]
        for suffix, entries in (("", subset), ("-input", [{k: r[k] for k in ("id", "prompt")} for r in subset])):
            source = "".join(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n" for r in entries)
            buf = io.BytesIO()
            with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0, compresslevel=9) as gz:
                gz.write(source.encode())
            blob = buf.getvalue()
            name = f"held_{lang}{suffix}.jsonl.gz"
            (out / name).write_bytes(blob)
            manifest["files"][name] = {"rows": len(entries), "sha256": hashlib.sha256(blob).hexdigest()}
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "data")
    build(cli.parse_args().out)

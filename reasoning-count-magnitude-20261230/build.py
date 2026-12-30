"""Build independent bilingual Native count evaluation strata."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import random

LENGTHS = (12, 18, 24, 25, 28, 32)
FIELDS = {
    "c_start": ("who", "n", "items"), "c_find": ("who", "n"),
    "c_lose": ("who", "n"), "c_give": ("who", "other", "n"),
    "q_count": ("who", "items"),
}
PATRONS = {"dev": ("Alda", "Bruno"), "held": ("Miro", "Daria")}


def render(split, lang, op, fields):
    templates = {
        ("dev", "en"): ("{who} opens with {n} tiles.", "Add {n} to {who}.",
                        "Remove {n} from {who}.", "Move {n} from {who} to {other}.",
                        "How many tiles does {who} have at closing?"),
        ("held", "en"): ("Initial stock for {who}: {n} tiles.", "{who} receives a new batch of {n}.",
                         "{who} sends {n} out of the store.", "{who} passes {n} to {other}.",
                         "What is the final tile count for {who}?"),
        ("dev", "uk"): ("На початку запас {who} становить {n} одиниць плитки.", "Додайте {n} до запасу {who}.",
                        "Відніміть {n} від запасу {who}.", "Передайте {n} із запасу {who} до запасу {other}.",
                        "Скільки одиниць плитки має {who} наприкінці?"),
        ("held", "uk"): ("Початковий запас {who}: {n} одиниць плитки.", "{who} отримує нову партію з {n} одиниць.",
                         "{who} відправляє {n} одиниць за межі складу.", "{who} передає {n} одиниць до запасу {other}.",
                         "Який підсумковий запас плитки у {who}?"),
    }
    return templates[split, lang][list(FIELDS).index(op)].format(**fields)


def formal_signature(events, target):
    other = next(args["who"] for op, args in events if op == "c_start" and args["who"] != target)
    role = {target: 0, other: 1}
    starts = sorted((role[f["who"]], int(f["n"])) for op, f in events if op == "c_start")
    return tuple(starts), tuple(
        (op, role[f["who"]], role[f["other"]] if "other" in f else -1, int(f["n"]))
        for op, f in events if op != "c_start"
    )


def construct(rng, target, other, count, value):
    while True:
        increments = [rng.choice((-1, 1)) * rng.randint(1, 7) for _ in range(count)]
        initial = value - sum(increments)
        if not 4 <= initial <= 63 or initial == value or initial + sum(increments[:8]) == value:
            continue
        stock, peer = initial, 29
        events = [("c_start", dict(who=target, n=stock, items="tiles")),
                  ("c_start", dict(who=other, n=peer, items="tiles"))]
        if rng.randrange(2):
            events.reverse()
        for delta in increments:
            n = abs(delta)
            if rng.randrange(3):
                sender, receiver = (other, target) if delta > 0 else (target, other)
                events.append(("c_give", dict(who=sender, other=receiver, n=n)))
                peer -= delta
            else:
                events.append(("c_find" if delta > 0 else "c_lose", dict(who=target, n=n)))
            stock += delta
            if min(stock, peer) < 0 or max(stock, peer) > 95:
                break
        else:
            return events


def records(split):
    seed = 12401 + (split == "held")
    rng = random.Random(seed)
    seen = set()
    for length in LENGTHS:
        for value in range(20, 61):
            for _ in range(1 if split == "dev" else 3):
                target, other = PATRONS[split]
                if rng.randrange(2):
                    target, other = other, target
                while True:
                    events = construct(rng, target, other, length - 2, value)
                    key = formal_signature(events, target)
                    if key not in seen:
                        seen.add(key)
                        break
                question = ("q_count", dict(who=target, items="tiles"))
                world = f"count-magnitude-{split}-{rng.getrandbits(64):016x}"
                index = len(seen) - 1
                form = "; ".join(op + "(" + ", ".join(str(args[k]) for k in FIELDS[op]) + ")"
                                 for op, args in [*events, question]) + f" => {value}."
                for lang in ("en", "uk"):
                    body, ends = "", []
                    for op, args in events:
                        if body:
                            body += " "
                        body += render(split, lang, op, args)
                        ends.append(len(body.encode()))
                    body += "\n" + render(split, lang, *question)
                    yield {
                        "id": f"{world}/{lang}", "world_id": world, "group_id": world,
                        "index": index, "seed": seed, "subject": "counts", "split": split,
                        "prompt": body + ("\nAnswer:" if lang == "en" else "\nВідповідь:"),
                        "formal": form, "answer": str(value), "statements": events, "question": question,
                        "statement_ends": ends, "question_end": len(body.encode()),
                        "statement_count": length, "updates": length - 2,
                        "essential_updates": length - 2,
                        "wording": {"language": lang, "writer": "program:count-magnitude",
                                    "part": f"{split}-magnitude"},
                        "licence": "CC0-1.0",
                    }


def write(out):
    out.mkdir(parents=True, exist_ok=True)
    manifest = {"license": "CC0-1.0", "evaluation_only": True, "statement_counts": LENGTHS, "files": {}}
    for split in ("dev", "held"):
        variants = list(records(split))
        for lang in ("en", "uk"):
            selected = [r for r in variants if r["wording"]["language"] == lang]
            stem = split if lang == "en" else f"{split}_uk"
            for name, rows in (
                (stem, selected),
                (f"{stem}-input", [{k: r[k] for k in ("id", "prompt")} for r in selected]),
            ):
                raw = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows)
                buffer = io.BytesIO()
                with gzip.GzipFile(fileobj=buffer, mode="wb", compresslevel=9, mtime=0) as stream:
                    stream.write(raw.encode())
                blob = buffer.getvalue()
                name += ".jsonl.gz"
                (out / name).write_bytes(blob)
                manifest["files"][name] = {"rows": len(rows), "sha256": hashlib.sha256(blob).hexdigest()}
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "data")
    write(parser.parse_args().out)

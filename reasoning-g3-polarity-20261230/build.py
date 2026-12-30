"""Train-only polarity surfaces paired on the same formal worlds."""
import argparse
import gzip
import hashlib
import io
import itertools
import json
from pathlib import Path
import random

from base_census import PIN

TRAITS = "amber bronze cedar coral crystal fern flint gold ivory jade maple moss olive pearl pine quartz ruby sage silver slate spruce teal topaz willow".split()
PEOPLE = ("Alba", "Brina", "Celia", "Doran", "Elara", "Faron", "Greta", "Halen", "Iona", "Joren", "Klara", "Loris")
FIELDS = {"r_fact": ("who", "trait"), "r_not": ("who", "trait"),
          "r_if": ("trait", "trait2"), "r_ifnot": ("trait", "trait2"),
          "q_logic": ("who", "trait")}
TEXT = {
    ("en", "fact", False): ("{a} has the {b} badge.", "Without doubt, {a} has the {b} badge.",
                             "{a} is not without the {b} badge."),
    ("en", "fact", True): ("{a} does not have the {b} badge.",) * 3,
    ("en", "rule", False): ("Anyone with the {a} badge has the {b} badge.",
                             "Anyone with the {a} badge has the {b} badge without exception.",
                             "Anyone with the {a} badge is not without the {b} badge."),
    ("en", "rule", True): ("Anyone with the {a} badge does not have the {b} badge.",) * 3,
    ("uk", "fact", False): ("У {a} є позначка {b}.", "У {a} є позначка {b}, без сумніву.",
                             "У {a} не може не бути позначки {b}."),
    ("uk", "fact", True): ("У {a} немає позначки {b}.",) * 3,
    ("uk", "rule", False): ("Хто має позначку {a}, той має позначку {b}.",
                             "Хто має позначку {a}, той має позначку {b}, без винятку.",
                             "Хто має позначку {a}, той не може не мати позначки {b}."),
    ("uk", "rule", True): ("Хто має позначку {a}, той не має позначки {b}.",) * 3,
}
QUESTION_RULE = {
    ("en", False): "Who has the {a} badge? Every such person has the {b} badge.",
    ("en", True): "Who has the {a} badge? Every such person lacks the {b} badge.",
    ("uk", False): "У кого є позначка {a}? У кожного з них є позначка {b}.",
    ("uk", True): "У кого є позначка {a}? У кожного з них немає позначки {b}.",
}



def worlds():
    rng = random.Random(12457)
    choices = list(itertools.permutations(TRAITS, 3))
    rng.shuffle(choices)
    for kind in ("fact", "rule"):
        for cue in range(3):
            for _ in range(36):
                a, b, goal = choices.pop()
                target, other = rng.sample(PEOPLE, 2)
                world = f"g3-pol-{rng.getrandbits(64):016x}"
                yield world, kind, cue, a, b, goal, target, other, bool(rng.randrange(2))


def rows(arm):
    for world, kind, cue, a, b, goal, target, other, reverse in worlds():
        for downside in (False, True):
            if kind == "fact":
                contrast = [(kind, target, a, downside), (kind, other, a, not downside)]
                context = [("fact", target, b, False)]
                query = a
            else:
                contrast = [(kind, a, goal, downside), (kind, b, goal, not downside)]
                context = [("fact", target, a, False), ("fact", other, b, False)]
                query = goal
            if reverse:
                contrast.reverse()
            for language in ("en", "uk"):
                prompt = ""
                statements, ends = [], []
                for i, (slot, first, second, neg) in enumerate(context + contrast):
                    level = cue if arm == "crossed" and i >= len(context) else 0
                    template = TEXT[language, slot, neg][level]
                    if arm == "crossed" and slot == "rule" and cue == 0:
                        template = QUESTION_RULE[language, neg]
                    statement = template.format(a=first, b=second)
                    prompt += (" " if prompt else "") + statement
                    ends.append(len(prompt.encode()))
                    if slot == "fact":
                        statements.append(("r_not" if neg else "r_fact", {"who": first, "trait": second}))
                    else:
                        statements.append(("r_ifnot" if neg else "r_if", {"trait": first, "trait2": second}))
                question = ("q_logic", {"who": target, "trait": query})
                prompt += ("\n" + (f"Does {target} have the {query} badge?" if language == "en"
                                    else f"Чи є у {target} позначка {query}?"))
                end = len(prompt.encode())
                answer = "false" if downside else "true"
                formal = "; ".join(op + "(" + ", ".join(args[k] for k in FIELDS[op]) + ")"
                                   for op, args in [*statements, question]) + f" => {answer}."
                yield {"id": f"{world}/{language}/{int(downside)}", "world_id": world, "group_id": world,
                       "subject": "logic", "split": "train", "family": f"{kind}-cue{cue}", "depth": int(kind == "rule"),
                       "prompt": prompt + ("\nAnswer:" if language == "en" else "\nВідповідь:"),
                       "answer": answer, "formal": formal, "statements": statements, "question": question,
                       "statement_ends": ends, "question_end": end,
                       "wording": {"language": language, "writer": "program:g3-polarity"},
                       "licence": "CC0-1.0"}


def compress(payload):
    stream = io.BytesIO()
    with gzip.GzipFile(fileobj=stream, mode="wb", compresslevel=9, mtime=0) as gz:
        gz.write(payload)
    return stream.getvalue()


def mix(base, extra):
    if not base.endswith(b"\n") or not extra.endswith(b"\n"):
        raise ValueError("source must have complete JSONL lines")
    mixed = (base + extra).splitlines(keepends=True)
    random.Random(12457).shuffle(mixed)
    return compress(b"".join(mixed))


def write(out):
    out.mkdir(parents=True, exist_ok=True)
    manifest = {"base_train_sha256": PIN, "license": "CC0-1.0", "train_only": True, "files": {}}
    for arm in ("plain", "crossed"):
        records = list(rows(arm))
        raw = "".join(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n" for r in records).encode()
        payload = compress(raw)
        name = f"{arm}-train.jsonl.gz"
        (out / name).write_bytes(payload)
        manifest["files"][name] = {"rows": len(records), "sha256": hashlib.sha256(payload).hexdigest()}
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "data")
    cli.add_argument("--base", type=Path, help="materialize matched train-only mixes from exact active base")
    args = cli.parse_args()
    write(args.out)
    if args.base:
        payload = args.base.read_bytes()
        if hashlib.sha256(payload).hexdigest() != PIN:
            cli.error("base train digest mismatch")
        base = gzip.decompress(payload)
        for arm in ("plain", "crossed"):
            extra = gzip.decompress((args.out / f"{arm}-train.jsonl.gz").read_bytes())
            result = mix(base, extra)
            (args.out / f"{arm}-mix.jsonl.gz").write_bytes(result)
            print(arm, (base + extra).count(b"\n"), hashlib.sha256(result).hexdigest())

"""Draw a held-only formal compare set in the existing Stage C row format."""

import argparse
from collections import Counter
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import subprocess

HERE = Path(__file__).resolve().parent
LAB_PIN = "8407f0997ff0b9c029e73f95423d93cc3bd92cae"
SEED = 80447993
PINS = {
    "formal.py": "4eb14ea5ea40e47d70c6a166218eb4fe80610790400bbd617e16877458ee1f05",
    "lessons.py": "7e4e246f5dd97fadd993732ab522047507a5c879862d9eb84f9f6f610df58a8a",
    "wordings.json": "36c2894a1be08578cb4b40ec6fb2ecbe2a6d0bfdb77d21eac3ee1e4601387f59",
}
SOURCE = HERE.parent / "reasoning-formal-20261222"
COUNTS = {
    ("logic", "short"): 1024,
    ("logic", "long"): 1024,
    ("ahead", "short"): 512,
    ("ahead", "long"): 512,
    ("counts", "short"): 512,
    ("counts", "long"): 512,
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def record_id(row):
    statements = [json.dumps(s, sort_keys=True) for s in row["statements"]]
    if row["subject"] != "counts":
        statements.sort()
    return digest(json.dumps([statements, row["question"]], sort_keys=True).encode())


def proof_depth(statements, question):
    """Synchronous forward chaining, keeping positive and negative conclusions separate."""
    q = question[1]
    who, target = q["who"], q["trait"]
    known = {
        (fields["trait"], kind == "r_fact")
        for kind, fields in statements
        if kind in ("r_fact", "r_not") and fields["who"] == who
    }
    for depth in range(len(statements) + 1):
        if (target, True) in known and (target, False) in known:
            raise ValueError("contradictory logic world")
        if (target, True) in known:
            return "true", depth
        if (target, False) in known:
            return "false", depth
        derived = set()
        for kind, fields in statements:
            if (
                kind not in ("r_if", "r_ifnot", "r_and")
                or (fields["trait"], True) not in known
            ):
                continue
            if kind == "r_and":
                if (fields["trait2"], True) in known:
                    derived.add((fields["trait3"], True))
            else:
                derived.add((fields["trait2"], kind == "r_if"))
        upcoming = known | derived
        if upcoming == known:
            return "unknown", None
        known = upcoming
    raise ValueError("logic closure did not stabilize")


def existing():
    previous = set()
    inputs = {}
    for name in ("train", "shown", "dev", "words", "long"):
        path = SOURCE / "data" / f"{name}.jsonl.gz"
        inputs[name] = digest(path.read_bytes())
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            previous.update(record_id(json.loads(line)) for line in stream)
    return previous, inputs


def build(lab, out, engine=None):
    spec = importlib.util.spec_from_file_location(
        "formal_original_builder", SOURCE / "build.py"
    )
    base = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(base)
    code = lab / base.CODE
    for name, pin in PINS.items():
        if digest((code / name).read_bytes()) != pin:
            raise ValueError(f"unexpected Lab source {name}")
    formal, lessons = base.load(lab)
    wordings = lessons.Wordings()
    seen, previous = existing()
    rows, lengths, verdicts = [], Counter(), Counter()
    for (subject, length), count in COUNTS.items():
        standard = lessons.SIZES[formal.LESSON[subject]][length == "long"]
        sizes = (7, 8) if (subject, length) == ("logic", "long") else standard
        quotas = Counter(("true", "false", "unknown")[i % 3] for i in range(count))
        accepted = 0
        for attempt in range(count * 8):
            seed = f"attention-native/{SEED}/{subject}/{length}/{attempt}"
            args = subject, random.Random(seed), attempt, *sizes, True, wordings
            prompt, worked, text, answer, statements, question = formal.draw(*args)
            spans_prompt, ends, q_end = base.draw_spans(
                formal,
                lessons,
                subject,
                random.Random(seed),
                attempt,
                *sizes,
                True,
                wordings,
            )
            if spans_prompt != prompt or len(ends) != len(statements):
                raise ValueError("formal sentence boundaries changed")
            why = formal.check(statements, question) or formal.grounded(
                statements, question, prompt
            )
            if why:
                raise ValueError(why)
            depth = None
            if subject == "logic":
                verified, depth = proof_depth(statements, question)
                if verified != answer or (
                    depth is not None and length == "long" and depth < 7
                ):
                    raise ValueError(f"unexpected logic depth or verdict: {seed}")
                if quotas[answer] <= 0:
                    continue
            row = {
                "split": "held_all",
                "seed": SEED,
                "subject": subject,
                "length": length,
                "language": "en",
                "prompt": prompt,
                "worked": worked,
                "formal": text,
                "answer": answer,
                "statements": statements,
                "question": question,
                "statement_ends": ends,
                "question_end": q_end,
                "writer": "program:lab-formal-bank-1222",
                "wordings_writer": wordings.writer,
                "licence": "lab-generated",
            }
            world = record_id(row)
            if world in seen:
                continue
            seen.add(world)
            row.update(id=world, world_id=world, proof_depth=depth)
            rows.append(row)
            verdicts[f"{subject}/{length}/{answer}"] += 1
            if subject == "logic":
                quotas[answer] -= 1
                if depth is not None:
                    lengths[f"{length}/{depth}"] += 1
            accepted += 1
            if accepted == count:
                break
        if accepted != count:
            raise ValueError(f"insufficient distinct worlds: {subject}/{length}")
    rows.sort(key=lambda row: row["id"])
    for i, row in enumerate(rows):
        row["index"] = i
    if engine is not None:
        lines = "".join(f'{r["answer"]}\t{r["formal"]}\n' for r in rows)
        subprocess.run([engine], input=lines, encoding="utf-8", check=True)
    out.mkdir(parents=True, exist_ok=True)
    text = "".join(
        json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows
    ).encode()
    blob = gzip.compress(text, mtime=0)
    (out / "held_all.jsonl.gz").write_bytes(blob)
    manifest = {
        "file": "held_all.jsonl.gz",
        "rows": len(rows),
        "sha256": digest(blob),
        "seed": SEED,
        "source_revision": LAB_PIN,
        "source_pins": PINS,
        "dedup_prior_gzip_sha256": previous,
        "decisive_logic_depth": lengths,
        "logic_verdicts": {k: v for k, v in verdicts.items() if k.startswith("logic/")},
        "cells": {"/".join(k): v for k, v in COUNTS.items()},
        "provenance": "Lab-generated from the native formal-v1 lesson sampler using held templates only",
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab", required=True, type=Path)
    parser.add_argument("--out", default=HERE / "data", type=Path)
    parser.add_argument("--engine", type=Path)
    args = parser.parse_args()
    build(args.lab, args.out, args.engine)

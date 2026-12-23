"""Build the logic bank v3 (23 Dec 2026): logic-v2's chain worlds plus branch worlds, so a specialist trained here meets
the structure the Lab's reasoning panel asks about.

Why: the entity-statement graph trained on logic-v2 scores 0.99-1.00 on its own long split and on reasoning-formal's
logic, but 0.41 on the panel's logic problems written by the 2B, even on writes equal to the gold ones (Learning Lab
#440, reasoning agent, 23 Dec). The panel's logic worlds (glue-net code/panel.py make_logic) differ in structure: three
branches of rules from three roots, the root told of the asked person picks the branch, about 6 facts about that person
(vs 2.3 in logic-v2's train) and about 4 two-condition rules per problem (vs 0.4).

Branch worlds here are written by this file, not by panel.py: three branches of `depth` rules from three roots; one
ends in the asked trait, one in its negation, one is cut before its last rule (a condition nobody holds, held by another
person, or denied of the asked person). Each link has a second condition held by the asked person with probability 0.3,
or a second condition held by nobody (so the link is closed) with probability 0.1 in the cut branch. Another person
holds another root. The lessons generator's two lone rules stay.

Splits: train (half chain worlds of 1-5 rounds, half branch worlds of 2-5 rules), dev and words (the same mix and
depths, structures not in train; words with held-out wordings), long (branch worlds of 6-9 rules), and v2long (chain
worlds of 6-9 rounds). No test structure is in train, and no structure of any panel item (the glue-net panel's seed 20261209, and seeds
0-3) is anywhere in this bank, by the same Weisfeiler-Lehman hash as logic-v2. Sentences come from lessons.Wordings via formal._Recording as in
logic-v2; answers come from panel.solve; every row passes formal.check and formal.grounded. No text is written here.

    python build.py --lab /path/to/probabilistic-learning-lab --out data [--train 20000 --tests 512 --seed 0]
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import importlib.util
import json
import random
import subprocess
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("logic_v2", HERE.parent / "reasoning-logic-v2-20261222" / "build.py")
v2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v2)

WRITER = "program:lab-logic-v3-1223"
ANSWERS = v2.ANSWERS


def branch_world(rng, say, w, depth, answer):
    """Three branches of `depth` rules from three roots; the root told of `who` picks the branch."""
    who, other = rng.sample(w["names"], 2)
    pool = rng.sample(w["traits"], len(w["traits"]))
    asked = pool.pop()
    said, roots = [], {}
    outcomes = ["true", "false", "unknown"]
    rng.shuffle(outcomes)
    for out in outcomes:
        chain = [pool.pop() for _ in range(depth)]
        roots[out] = chain[0]
        for a, b in zip(chain, chain[1:]):
            r = rng.random()
            if r < 0.3:
                extra = pool.pop()
                said += [say("r_fact", who=who, trait=extra), say("r_and", trait=a, trait2=extra, trait3=b)]
            elif r < 0.4 and out != answer:
                said.append(say("r_and", trait=a, trait2=pool.pop(), trait3=b))      # a closed link off the answer
            else:
                said.append(say("r_if", trait=a, trait2=b))
        if out == "unknown":
            cut = pool.pop()
            said.append(say(rng.choice(("r_if", "r_ifnot")), trait=cut, trait2=asked))
            how = rng.randrange(3)
            if how == 1:
                said.append(say("r_fact", who=other, trait=cut))
            elif how == 2:
                said.append(say("r_not", who=who, trait=cut))
        else:
            said.append(say("r_if" if out == "true" else "r_ifnot", trait=chain[-1], trait2=asked))
    lone = [pool.pop(), pool.pop()]
    said += [say("r_if", trait=lone[0], trait2=asked), say("r_ifnot", trait=lone[1], trait2=asked),
             say("r_fact", who=other, trait=lone[0]), say("r_not", who=who, trait=lone[1])]
    said.append(say("r_fact", who=other, trait=roots[rng.choice([o for o in outcomes if o != answer])]))
    said.append(say("r_fact", who=who, trait=roots[answer]))
    rng.shuffle(said)
    return said, say("q_logic", who=who, trait=asked)


def draw(formal, panel, wordings, rng, kind, depths, held):
    """A row of `kind` (chain or branch) whose depth is in `depths` (chain: forward-chaining rounds; branch: rules per
    branch), drawn until panel.solve gives the meant answer and formal's checks pass."""
    if kind == "chain":
        r = v2.draw(formal, None, panel, wordings, rng, depths, held)
        return dict(r, world="chain", writer=WRITER)
    while True:
        answer = rng.choice(ANSWERS)
        depth = rng.choice(list(depths))
        rec = formal._Recording(wordings)
        say = lambda slot, **f: rec.say(slot, rng, held, **f)                # noqa: E731
        said, ask = branch_world(rng, say, wordings.words, depth, answer)
        line = " ".join(said)
        texts = formal._sentences(line, rec.said)
        statements = [tuple(rec.said[t]) for t in texts]
        question = tuple(rec.said[ask])
        prompt = line + "\n" + ask + "\nAnswer:"
        if formal.check(statements, question) or formal.grounded(statements, question, prompt):
            continue
        try:
            if panel.solve("logic", statements, question) != answer:
                continue
        except ValueError:
            continue
        _, rounds, _ = panel.logic_steps(statements, question)
        ends, at = [], 0
        for t in texts:
            at += len(t)
            ends.append(at)
            at += 1
        return {"subject": "logic", "prompt": prompt, "answer": answer, "unknown_kind": None, "rounds": rounds,
                "world": "branch", "branch_rules": depth,
                "formal": f" {formal.serialize(statements, question)}{formal.MARK} {answer}.",
                "statements": [[s, f] for s, f in statements], "question": list(question),
                "statement_ends": ends, "question_end": len(line) + 1 + len(ask),
                "orphan_rule": v2.orphan_rule(statements),
                "structure": v2.structure([tuple(s) for s in statements], question, answer),
                "writer": WRITER, "wordings_writer": wordings.writer, "licence": "lab-generated"}


PANEL_SEED = 20261209                  # run_glue_net.PANEL_SEED: the items every glue-net arm answers


def panel_structures(panel, seeds=(PANEL_SEED, 0, 1, 2, 3)):
    out = set()
    for seed in seeds:
        for it in panel.items(seed=seed, subjects=("logic",)):
            st = [(s, f) for s, f in it["world"]["statements"]]
            q = tuple(it["world"]["question"])
            out.add(v2.structure([tuple(s) for s in st], q, it["answer"]))
    return out


def build(lab: Path, train: int, tests: int, seed: int):
    formal, _, panel = v2.load(lab)
    import lessons  # noqa: E402  (on the path after load)
    wordings = lessons.Wordings()
    banned = panel_structures(panel)
    out = {}
    rng = random.Random(f"logic-v3 train {seed}")
    rows, seen = [], set()
    while len(rows) < train:
        kind = "chain" if len(rows) % 2 == 0 else "branch"
        r = draw(formal, panel, wordings, rng, kind, range(1, 6) if kind == "chain" else range(2, 6), False)
        if r["prompt"] in seen or r["structure"] in banned:
            continue
        seen.add(r["prompt"])
        rows.append(dict(r, split="train", seed=seed, index=len(rows)))
    out["train"] = rows
    known = {r["structure"] for r in rows} | banned
    plan = (("dev", None, False), ("words", None, True), ("long", ("branch", range(6, 10)), False),
            ("v2long", ("chain", range(6, 10)), False))
    for split, fixed, held in plan:
        rng = random.Random(f"logic-v3 {split}")
        got = []
        while len(got) < tests:
            if fixed is None:
                kind = "chain" if len(got) % 2 == 0 else "branch"
                depths = range(1, 6) if kind == "chain" else range(2, 6)
            else:
                kind, depths = fixed
            r = draw(formal, panel, wordings, rng, kind, depths, held)
            if r["structure"] in known or r["prompt"] in seen:
                continue
            known.add(r["structure"])
            seen.add(r["prompt"])
            got.append(dict(r, split=split, seed=seed, index=len(got)))
        out[split] = got
    return out, wordings, len(banned)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lab", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=HERE / "data")
    ap.add_argument("--train", type=int, default=20000)
    ap.add_argument("--tests", type=int, default=512)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    out, wordings, banned = build(a.lab, a.train, a.tests, a.seed)
    a.out.mkdir(parents=True, exist_ok=True)
    files = {}
    for split, rows in out.items():
        raw = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows).encode()
        path = a.out / f"{split}.jsonl.gz"
        with gzip.GzipFile(path, "wb", mtime=0) as f:
            f.write(raw)
        files[split] = {"file": path.name, "rows": len(rows), "sha256_uncompressed": hashlib.sha256(raw).hexdigest(),
                        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                        "answers": dict(Counter(r["answer"] for r in rows)),
                        "worlds": dict(Counter(r["world"] for r in rows)),
                        "rounds": dict(sorted(Counter(str(r["rounds"]) for r in rows).items())),
                        "baselines": v2.baselines(rows)}
    code = a.lab / v2.CODE
    try:
        commit = subprocess.run(["git", "-C", str(a.lab), "rev-parse", "HEAD"], capture_output=True, text=True,
                                check=True).stdout.strip()
    except Exception:
        commit = "unknown"
    manifest = {"bank": "reasoning-logic-v3-20261223", "lab_commit": commit,
                "sources": {name: v2.sha256(code / name) for name in v2.PINNED},
                "wordings_sha256": wordings.sha256, "wordings_writer": wordings.writer, "writer": WRITER,
                "panel_structures_excluded": banned,
                "settings": {"train": a.train, "tests": a.tests, "seed": a.seed}, "files": files}
    (a.out.parent / "MANIFEST.json").write_text(json.dumps(manifest, indent=1) + "\n")
    print(json.dumps({k: {"rows": v["rows"], "baselines": v["baselines"], "answers": v["answers"], "worlds": v["worlds"]}
                      for k, v in files.items()}))


if __name__ == "__main__":
    main()

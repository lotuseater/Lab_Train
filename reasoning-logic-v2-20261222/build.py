"""Build the logic bank v2 (22 Dec 2026): logic questions where no rule without chaining gets the answer.

Why: in reasoning-formal-20261222 (and lessons._logic) "unknown" occurs exactly when some rule's premise is in no fact
and no conclusion, so that one check scores 1.00 on every split, and most test items repeat a training structure under
other names (Learning Lab #440, review 7966318518). Here:
- "unknown" comes three ways: a broken link with an untold premise (as before); the chain starting from another
  person's fact; a link whose premise is told only of another person. The last two leave no orphan premise.
- Orphan rules (a premise told of nobody) appear in about half of the items of every answer.
- Distractor chains have 1-5 rules, start from other people's facts or from untold premises, and sometimes end at the
  asked trait.
- The lessons generator's two lone rules (one for and one against the asked trait, from traits not true of the asked
  person) stay, so a word match decides nothing.
- Test items are drawn until their structure (entity-statement graph up to renaming and order, with the answer) is not
  in train: dev and words share train's depths (1-5 forward-chaining rounds), long has 6-9.

Sentences come from the Lab's lessons.Wordings (writer recorded in the manifest), recorded slot by slot by
glue-net code/formal.py's _Recording, so each row has the exact statements, and the answer comes from panel.solve
(shares no code with this generator). Every row passes formal.check and formal.grounded. No text is written here.

    python build.py --lab /path/to/probabilistic-learning-lab --out data [--train 20000 --tests 512 --seed 0]
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import random
import subprocess
import sys
from collections import Counter
from pathlib import Path

CODE = "tools/lab-jobs/kinds/glue-net/code"
PINNED = ("formal.py", "lessons.py", "panel.py", "wordings.json")
WRITER = "program:lab-logic-v2-1222"
ANSWERS = ("true", "false", "unknown")
UNKNOWN_KINDS = ("orphan", "other", "short")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(lab: Path):
    sys.path.insert(0, str(lab / CODE))
    import formal  # noqa: E402
    import lessons  # noqa: E402
    import panel  # noqa: E402
    return formal, lessons, panel


def world(rng, say, w, depth, answer, kind):
    """One logic world of `depth` chained rules: (said sentences, ask sentence, what the generator meant)."""
    who, other, third = rng.sample(w["names"], 3)
    pool = rng.sample(w["traits"], len(w["traits"]))
    chain = [pool.pop() for _ in range(depth + 1)]
    asked = chain[-1]
    said = []
    start = other if kind == "other" else who
    said.append(say("r_fact", who=start, trait=chain[0]))
    cut = rng.randrange(depth) if kind in ("orphan", "short") else -1
    for i, (a, b) in enumerate(zip(chain, chain[1:])):
        last = i == depth - 1
        if i == cut and kind == "orphan":
            said.append(say("r_if", trait=pool.pop(), trait2=b))            # a premise told of nobody
        elif i == cut and kind == "short":
            x = pool.pop()
            said += [say("r_fact", who=rng.choice((other, third)), trait=x), say("r_if", trait=x, trait2=b)]
        elif not last and rng.random() < 0.25:
            extra = pool.pop()
            said += [say("r_fact", who=start, trait=extra), say("r_and", trait=a, trait2=extra, trait3=b)]
        else:
            denies = last and (answer == "false" or (answer == "unknown" and rng.random() < 0.5))
            said.append(say("r_ifnot" if denies else "r_if", trait=a, trait2=b))
    # distractor chains of 1-5 rules: from another person's fact or from an untold premise
    for _ in range(rng.choice((1, 1, 2, 2, 3))):
        length = rng.randint(1, 5)
        d = [pool.pop() for _ in range(length + 1)]
        if rng.random() < 0.3:
            d[-1] = asked                                                    # ends where the question asks
        if rng.random() < 0.5:
            said.append(say("r_fact", who=rng.choice((other, third)), trait=d[0]))
        for a, b in zip(d, d[1:]):
            said.append(say(rng.choice(("r_if", "r_if", "r_ifnot")), trait=a, trait2=b))
    if rng.random() < 0.5:                                                   # orphan rules in every kind of answer
        for _ in range(rng.randint(1, 2)):
            said.append(say("r_if", trait=pool.pop(), trait2=rng.choice(chain[:-1] + [pool[-1]])))
    lone = [pool.pop(), pool.pop()]                                          # lessons' two lone rules
    said += [say("r_if", trait=lone[0], trait2=asked), say("r_ifnot", trait=lone[1], trait2=asked),
             say("r_fact", who=other, trait=lone[0]), say("r_not", who=who, trait=lone[1])]
    rng.shuffle(said)
    return said, say("q_logic", who=who, trait=asked)


def structure(statements, question, answer):
    """A hash of the entity-statement graph up to renaming and order (3 rounds of Weisfeiler-Lehman colours)."""
    ents = sorted({v for _, f in statements + [question] for v in f.values()})
    nodes = [(s, list(f.values())) for s, f in statements] + [("Q:" + question[0], list(question[1].values()))]
    colour = {("e", e): "e" for e in ents}
    colour.update({("s", i): s for i, (s, _) in enumerate(nodes)})
    for _ in range(3):
        new = {}
        for i, (s, vals) in enumerate(nodes):
            new[("s", i)] = hashlib.sha1(json.dumps([colour[("s", i)], [colour[("e", v)] for v in vals]]).encode()).hexdigest()
        for e in ents:
            seen = sorted(f"{colour[('s', i)]}:{j}" for i, (_, vals) in enumerate(nodes) for j, v in enumerate(vals) if v == e)
            new[("e", e)] = hashlib.sha1(json.dumps([colour[("e", e)], seen]).encode()).hexdigest()
        colour = new
    return hashlib.sha1(json.dumps([sorted(colour.values()), answer]).encode()).hexdigest()


def orphan_rule(statements):
    """The shortcut of the first bank: some rule premise is in no fact and no conclusion."""
    told = {f["trait"] for s, f in statements if s in ("r_fact", "r_not")}
    concl = {f.get("trait3", f.get("trait2")) for s, f in statements if s in ("r_if", "r_ifnot", "r_and")}
    prem = set()
    for s, f in statements:
        if s in ("r_if", "r_ifnot"):
            prem.add(f["trait"])
        elif s == "r_and":
            prem |= {f["trait"], f["trait2"]}
    return any(p not in told and p not in concl for p in prem)


def draw(formal, lessons, panel, wordings, rng, depths, held):
    """A row: a world drawn until panel.solve gives the meant answer, formal's checks pass and its forward-chaining depth
    is in `depths`."""
    while True:
        answer = rng.choice(ANSWERS)
        kind = rng.choice(UNKNOWN_KINDS) if answer == "unknown" else None
        depth = rng.randint(min(depths), max(depths))
        rec = formal._Recording(wordings)
        say = lambda slot, **f: rec.say(slot, rng, held, **f)                # noqa: E731
        said, ask = world(rng, say, wordings.words, depth, answer, kind)
        line = " ".join(said)
        texts = formal._sentences(line, rec.said)
        statements = [tuple(rec.said[t]) for t in texts]
        question = tuple(rec.said[ask])
        prompt = line + "\n" + ask + "\nAnswer:"
        if formal.check(statements, question) or formal.grounded(statements, question, prompt):
            continue
        try:
            got = panel.solve("logic", statements, question)
        except ValueError:
            continue
        if got != answer:
            continue
        _, rounds, _ = panel.logic_steps(statements, question)
        if answer != "unknown" and rounds not in depths:
            continue
        ends, at = [], 0
        for t in texts:
            at += len(t)
            ends.append(at)
            at += 1
        return {"subject": "logic", "prompt": prompt, "answer": answer, "unknown_kind": kind, "rounds": rounds,
                "formal": f" {formal.serialize(statements, question)}{formal.MARK} {answer}.",
                "statements": [[s, f] for s, f in statements], "question": list(question),
                "statement_ends": ends, "question_end": len(line) + 1 + len(ask),
                "orphan_rule": orphan_rule(statements),
                "structure": structure([tuple(s) for s in statements], question, answer),
                "writer": WRITER, "wordings_writer": wordings.writer, "licence": "lab-generated"}


def build(lab: Path, train: int, tests: int, seed: int):
    formal, lessons, panel = load(lab)
    wordings = lessons.Wordings()
    out = {}
    rng = random.Random(f"logic-v2 train {seed}")
    rows, seen = [], set()
    while len(rows) < train:
        r = draw(formal, lessons, panel, wordings, rng, range(1, 6), False)
        if r["prompt"] in seen:
            continue
        seen.add(r["prompt"])
        rows.append(dict(r, split="train", seed=seed, index=len(rows)))
    out["train"] = rows
    known = {r["structure"] for r in rows}
    for split, depths, held in (("dev", range(1, 6), False), ("words", range(1, 6), True), ("long", range(6, 10), False)):
        rng = random.Random(f"logic-v2 {split}")
        got = []
        while len(got) < tests:
            r = draw(formal, lessons, panel, wordings, rng, depths, held)
            if r["structure"] in known or r["prompt"] in seen:
                continue
            known.add(r["structure"])
            seen.add(r["prompt"])
            got.append(dict(r, split=split, seed=seed, index=len(got)))
        out[split] = got
    return out, wordings


def baselines(rows):
    """The no-chaining rules, for the manifest: majority answer, and the first bank's orphan rule (unknown if an orphan
    premise, else the majority of true and false)."""
    n = len(rows)
    major = Counter(r["answer"] for r in rows).most_common(1)[0][1] / n
    tf = Counter(r["answer"] for r in rows if r["answer"] != "unknown").most_common(1)
    rest = tf[0][0] if tf else "true"
    orphan = sum((("unknown" if r["orphan_rule"] else rest) == r["answer"]) for r in rows) / n
    return {"majority": round(major, 4), "orphan_rule": round(orphan, 4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lab", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path("data"))
    ap.add_argument("--train", type=int, default=20000)
    ap.add_argument("--tests", type=int, default=512)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    out, wordings = build(a.lab, a.train, a.tests, a.seed)
    a.out.mkdir(parents=True, exist_ok=True)
    files = {}
    for split, rows in out.items():
        raw = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows).encode()
        path = a.out / f"{split}.jsonl.gz"
        with gzip.GzipFile(path, "wb", mtime=0) as f:
            f.write(raw)
        files[split] = {"file": path.name, "rows": len(rows), "sha256_uncompressed": hashlib.sha256(raw).hexdigest(),
                        "answers": dict(Counter(r["answer"] for r in rows)),
                        "unknown_kinds": dict(Counter(r["unknown_kind"] for r in rows if r["unknown_kind"])),
                        "rounds": dict(sorted(Counter(str(r["rounds"]) for r in rows).items())),
                        "baselines": baselines(rows)}
    code = a.lab / CODE
    try:
        commit = subprocess.run(["git", "-C", str(a.lab), "rev-parse", "HEAD"], capture_output=True, text=True,
                                check=True).stdout.strip()
    except Exception:
        commit = "unknown"
    manifest = {"bank": "reasoning-logic-v2-20261222", "lab_commit": commit,
                "sources": {name: sha256(code / name) for name in PINNED},
                "wordings_sha256": wordings.sha256, "wordings_writer": wordings.writer, "writer": WRITER,
                "settings": {"train": a.train, "tests": a.tests, "seed": a.seed}, "files": files}
    (a.out.parent / "MANIFEST.json").write_text(json.dumps(manifest, indent=1) + "\n")
    print(json.dumps({k: {"rows": v["rows"], "baselines": v["baselines"], "answers": v["answers"]} for k, v in files.items()}))


if __name__ == "__main__":
    main()

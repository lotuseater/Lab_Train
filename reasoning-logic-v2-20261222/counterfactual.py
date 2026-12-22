"""Counterfactual pairs for the logic bank v2 (22 Dec 2026): does a model follow the chain, or read local cues?

For each true or false row of dev and long whose answer takes at least 3 rounds of forward chaining, one rule in the
middle of its proof is broken: a rule whose conclusion is first derived at a round strictly between the first and the
last, chosen so that panel.solve then says "unknown". Two kinds, each in its own file:
- cut: the rule is removed. Its conclusion's next rule now has a premise in no fact and no conclusion (the first
  bank's orphan cue, which v2's training rows decorrelate from the answer but which a model may still read).
- reroute: the rule's premise is replaced by a new trait told only of another person in the row (r_fact(other, x);
  r_if(x, b)), the "short" kind of v2's unknown rows. No orphan premise appears; only the chain decides.
The rest of the row is unchanged. A model that reads only local cues (the last rule into the asked trait, which person
the facts are about) answers a pair the same; a model that follows the chain answers both right.

    python counterfactual.py --lab /path/to/probabilistic-learning-lab --data data

Writes data/{cut,reroute}_{dev,long}.jsonl.gz: each row as in the bank, with `pair` (the index of the original row in
its split), `cut` (the broken statement) and `cut_round`. In cut rows the statement's sentence is removed from the
prompt by its statement_ends offsets. Reroute rows are formal only (`prompt`, `statement_ends` and `question_end` are
null): their new statements have no recorded sentence, and stage A reads `formal`. Deterministic: the middle-most
candidate is broken, the new trait is the first unused one in the lessons' trait list, the other person the first in
name order.
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
from pathlib import Path

CODE = "tools/lab-jobs/kinds/glue-net/code"


def derived_round(statements, question):
    """The round at which each rule (by statement index) first fires in forward chaining for the asked person."""
    who = question[1]["who"]
    yes = {f["trait"] for s, f in statements if s == "r_fact" and f["who"] == who}
    no = {f["trait"] for s, f in statements if s == "r_not" and f["who"] == who}
    first = {}
    for step in range(1, len(statements) + 2):
        fire = []
        for i, (s, f) in enumerate(statements):
            if s not in ("r_if", "r_ifnot", "r_and") or i in first:
                continue
            need = {f["trait"]} | ({f["trait2"]} if s == "r_and" else set())
            then = f["trait3"] if s == "r_and" else f["trait2"]
            if need <= yes and then not in (yes if s != "r_ifnot" else no):
                fire.append((i, then, s != "r_ifnot"))
        if not fire:
            break
        for i, then, sign in fire:
            first[i] = step
            (yes if sign else no).add(then)
    return first


def cut_row(row, formal, panel, traits=None):
    statements = [tuple(s) for s in row["statements"]]
    question = tuple(row["question"])
    answer, rounds, _ = panel.logic_steps(statements, question)
    if answer == "unknown" or rounds is None or rounds < 3:
        return None
    fired = derived_round(statements, question)
    candidates = []
    for i, (s, _) in enumerate(statements):
        r = fired.get(i)
        if r is None or not 1 < r < rounds:
            continue
        if traits is None:
            rest = statements[:i] + statements[i + 1:]
        else:
            if s != "r_if":
                continue
            used = {v for _, f in statements + [question] for v in f.values()}
            x = next(t for t in traits if t not in used)
            others = sorted({f["who"] for _, f in statements if "who" in f} - {question[1]["who"]})
            if not others:
                continue
            f = dict(statements[i][1], trait=x)
            rest = statements[:i] + [("r_fact", {"who": others[0], "trait": x}), ("r_if", f)] + statements[i + 1:]
        if panel.solve("logic", rest, question) == "unknown" and not formal.check(rest, question):
            candidates.append((abs(r - (rounds + 1) / 2), r, i, rest))
    if not candidates:
        return None
    _, r, i, rest = min(candidates)
    common = dict(answer="unknown", statements=[[s, f] for s, f in rest], pair=row["index"], cut=list(statements[i]),
                  cut_round=r, formal=f" {formal.serialize(rest, question)}{formal.MARK} unknown.")
    if traits is not None:
        return dict(row, **common, unknown_kind="reroute", prompt=None, statement_ends=None, question_end=None,
                    split="reroute_" + row["split"])
    ends = row["statement_ends"]
    start = ends[i - 1] + 1 if i else 0
    prompt = row["prompt"][:start] + row["prompt"][ends[i] + 1:]
    shift = ends[i] + 1 - start
    new_ends = [e for e in ends[:i]] + [e - shift for e in ends[i + 1:]]
    return dict(row, **common, unknown_kind="cut", prompt=prompt, statement_ends=new_ends,
                question_end=row["question_end"] - shift, split="cut_" + row["split"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lab", type=Path, required=True)
    ap.add_argument("--data", type=Path, default=Path("data"))
    a = ap.parse_args()
    sys.path.insert(0, str(a.lab / CODE))
    import formal  # noqa: E402
    import lessons  # noqa: E402
    import panel  # noqa: E402
    traits = list(lessons.Wordings().words["traits"])
    for kind, extra in (("cut", None), ("reroute", traits)):
        for split in ("dev", "long"):
            with gzip.open(a.data / f"{split}.jsonl.gz", "rt") as f:
                rows = [json.loads(l) for l in f]
            out = [c for c in (cut_row(r, formal, panel, extra) for r in rows) if c]
            for k, c in enumerate(out):
                c["index"] = k
            raw = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in out).encode()
            with gzip.GzipFile(a.data / f"{kind}_{split}.jsonl.gz", "wb", mtime=0) as f:
                f.write(raw)
            print(kind, split, len(rows), "->", len(out), "pairs")


if __name__ == "__main__":
    main()

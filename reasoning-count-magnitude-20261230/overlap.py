"""Check exact and role-normalized overlap with pinned related Native banks."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unicodedata

from build import formal_signature
from verify import load

SOURCES = {
    "reasoning-formal-refresh-20261230/data":
        ("train", "dev", "held_all", "held_longcount", "long", "other", "words", "digits"),
    "reasoning-formal-curve-20261225/w72": ("train", "dev", "held_all", "long", "other"),
    "reasoning-formal-curve-20261225/w72-long-count-supplement/data": ("train", "dev", "held"),
    "reasoning-formal-curve-20261225/w72-longmix/data": ("train", "long2"),
    "reasoning-count-question-switch-20261230/data": ("held",),
}


def norm(prompt):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", prompt).casefold()).strip()


def signature(row):
    question = row.get("question")
    if not question or question[0] != "q_count":
        return None
    events = row.get("statements", [])
    target = question[1]["who"]
    starts = {args["who"] for op, args in events if op == "c_start"}
    names = {args[k] for op, args in events for k in ("who", "other") if k in args}
    if len(starts) != 2 or names != starts or target not in starts:
        return None
    return formal_signature(events, target)


def run(repo, revision, local):
    rows = [r for stem in ("dev", "held", "dev_uk", "held_uk") for r in load(local, stem)]
    keys = {"prompt": {norm(r["prompt"]) for r in rows}, "formal": {r["formal"] for r in rows},
            "world": {r["world_id"] for r in rows}, "role_ledger": {signature(r) for r in rows}}
    files = {}
    for directory, names in SOURCES.items():
        for name in names:
            path = f"{directory}/{name}.jsonl.gz"
            payload = subprocess.check_output(["git", "-C", str(repo), "show", f"{revision}:{path}"])
            parsed = list(map(json.loads, gzip.decompress(payload).splitlines()))
            hits = dict.fromkeys(keys, 0)
            comparable = 0
            for r in parsed:
                ledger = signature(r)
                comparable += ledger is not None
                hits["role_ledger"] += ledger is not None and ledger in keys["role_ledger"]
                hits["world"] += r.get("world_id", r.get("group_id")) in keys["world"]
                hits["formal"] += r.get("formal") in keys["formal"]
                hits["prompt"] += norm(r.get("prompt", "")) in keys["prompt"]
            assert not any(hits.values()), (path, hits)
            files[path] = {"sha256": hashlib.sha256(payload).hexdigest(), "rows": len(parsed),
                           "comparable_two_actor_count_rows": comparable, "overlap": hits}
    return {"source_revision": revision, "sources": files}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("repo", type=Path)
    p.add_argument("revision")
    args = p.parse_args()
    print(json.dumps(run(args.repo, args.revision, Path(__file__).resolve().parent / "data"),
                     indent=2, sort_keys=True))

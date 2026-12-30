"""Audit the new worlds against exact refresh and repair data, without model outputs."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unicodedata

from verify import load, role_shape


def norm(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def clause_forms(row):
    prompt = row.get("prompt", "").encode()
    start = 0
    for i, (statement, end) in enumerate(zip(row.get("statements", []), row.get("statement_ends", []))):
        op, values = statement
        if op in ("r_if", "r_ifnot"):
            text = norm(prompt[start:end].decode())
            for field in ("trait", "trait2"):
                text = re.sub(r"(?<!\w)" + re.escape(norm(values[field])) + r"(?!\w)", f"<{field}>", text)
            yield i, text
        start = end


def exact_formal(row):
    return re.sub(r"\s+", "", row.get("formal", "").split("=>", 1)[0])


def audit(repo, revision, data):
    fresh = sum([load(data / f"held_{lang}.jsonl.gz") for lang in ("en", "uk")], [])
    keys = {
        "prompt": {norm(r["prompt"]) for r in fresh},
        "world": {r["world_id"] for r in fresh},
        "formal": {exact_formal(r) for r in fresh},
        "phrase": {s for r in fresh for i, s in clause_forms(r) if i == r["focus"]},
        "shape": {role_shape(r) for r in fresh},
    }
    keys["shape"].discard(None)
    root = "reasoning-formal-refresh-20261230/data/"
    paths = subprocess.check_output(["git", "-C", repo, "ls-tree", "-r", "--name-only", revision, root],
                                    text=True).splitlines()
    paths = [path for path in paths if path.endswith(".jsonl.gz")]
    paths += [f"reasoning-g3-polarity-20261230/data/{arm}-train.jsonl.gz" for arm in ("plain", "crossed")]
    report = {}
    for path in paths:
        blob = subprocess.check_output(["git", "-C", repo, "show", f"{revision}:{path}"])
        old_rows = list(map(json.loads, gzip.decompress(blob).splitlines()))
        hits = dict.fromkeys(keys, 0)
        shapes = phrases = 0
        for r in old_rows:
            hits["prompt"] += norm(r.get("prompt", "")) in keys["prompt"]
            hits["world"] += (r.get("world_id") or r.get("group_id")) in keys["world"]
            hits["formal"] += exact_formal(r) in keys["formal"]
            shape = role_shape(r)
            hits["shape"] += shape is not None and shape in keys["shape"]
            shapes += shape is not None
            for _, phrase in clause_forms(r):
                hits["phrase"] += phrase in keys["phrase"]
                phrases += 1
        assert not any(hits.values()), (path, hits)
        report[path] = {"sha256": hashlib.sha256(blob).hexdigest(), "rows": len(old_rows),
                        "comparable_chain_shapes": shapes, "compared_rule_phrases": phrases, "matches": hits}
    return {"source_revision": revision, "files": report}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("repo")
    cli.add_argument("revision")
    args = cli.parse_args()
    print(json.dumps(audit(args.repo, args.revision, Path(__file__).resolve().parent / "data"),
                     indent=2, sort_keys=True))

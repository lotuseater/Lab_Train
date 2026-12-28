"""Dispatch to each frozen ledger source scorer and compare complete worlds."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import subprocess
import sys

from build import HERE, SOURCES, digest, folder, index, read

# Separate imports preserve each source's original build/score imports.
WORKER = """
import json
import sys
from collections import defaultdict
from score import score
request=json.load(sys.stdin)
keys=request["keys"]
observed=request["outputs"]
groups=defaultdict(list)
rows={}
for key in keys:
    groups[key["group_id"]].append(key)
for row in observed:
    rows[row["id"]]=row
world={}
for group, held in groups.items():
    predictions=[rows[k["id"]] for k in held if k["id"] in rows]
    report=score(held,predictions)
    if report["worlds"]!=1:
        raise ValueError("source scorer did not return exactly one world")
    world[group]=bool(report["complete_worlds"])
print(json.dumps({"result":score(keys,observed),"world_complete":world}))
"""


def score(keys, predictions):
    by_id, observed = index(keys), index(predictions)
    if observed.keys() - by_id.keys():
        raise ValueError("unexpected prediction IDs")
    grouped = defaultdict(list)
    overall = Counter()
    per_family = {}
    for key in keys:
        grouped[key["source_family"]].append(key)
    unknown = grouped.keys() - SOURCES.keys()
    if unknown:
        raise ValueError(f"unknown source families: {sorted(unknown)}")
    for family, rows in grouped.items():
        observed_rows = [observed[k["id"]] for k in rows if k["id"] in observed]
        result = subprocess.run(
            [sys.executable, "-B", "-c", WORKER],
            cwd=folder(family),
            text=True,
            check=True,
            capture_output=True,
            input=json.dumps(
                {"keys": rows, "outputs": observed_rows}, ensure_ascii=False
            ),
        )
        report = json.loads(result.stdout)
        data = report["result"]
        stats = data["rows"]["all"]
        count = (
            stats["reduced_correct"]
            if family == "uncertain-shared-cutoff"
            else stats["complete"]
        )
        overall.update(
            rows=stats["rows"],
            complete_rows=count,
            worlds=data["worlds"],
            complete_worlds=data["complete_worlds"],
            missing=stats["missing"],
        )
        per_family[family] = report
    return {"overall": overall, "by_family": per_family}


def paired(prior, candidate):
    overall = Counter()
    differences = {}
    for family, current in candidate["by_family"].items():
        before = prior["by_family"][family]["world_complete"]
        after = current["world_complete"]
        if before.keys() != after.keys():
            raise ValueError(f"world inventory changed: {family}")
        counts = Counter()
        for ident, value in after.items():
            earlier = before[ident]
            counts.update(
                worlds=1,
                both_complete=earlier and value,
                gained=value and not earlier,
                lost=earlier and not value,
                neither=not value and not earlier,
            )
        differences[family] = counts
        overall.update(counts)
    return {"overall": overall, "by_family": differences}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--predictions", type=Path, required=True)
    p.add_argument("--baseline", type=Path)
    a = p.parse_args()
    data = HERE / "data"
    key = data / "held-key.jsonl.gz"
    manifest = json.loads((data / "MANIFEST.json").read_text())
    if digest(key.read_bytes()) != manifest["files"][key.name]["sha256"]:
        raise ValueError("packed held key changed")
    keys = read(key)
    result = score(keys, read(a.predictions))
    if a.baseline:
        result["paired_worlds"] = paired(score(keys, read(a.baseline)), result)
    print(json.dumps(result, sort_keys=True, indent=2))

"""Count actual cutoff-visible versions in earlier dated replay and held banks."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import gzip
import json
from pathlib import Path
import subprocess

ROOT = "reasoning-dated-arithmetic-20261229"
PIN330 = "5b461593d8ccb38d6c0191e8a4e670642804f449"
PIN340 = "7495b85ee5f0fbceb96c77a925edc2ddf97e76f0"
PIN346 = "3832a33cdd6a9228c7971e1d6fa2b638d0048c97"
PIN348 = "bc84013700c82873f2aef7b8ee815d44ef059a76"
PIN471 = "9044aae86563628df22fe3d43119e9c2caa41a0e"
FILES = {
    "330-train-notices": [(PIN330, f"{ROOT}/data/train.jsonl.gz")],
    "330-held-notices": [(PIN330, f"{ROOT}/data/held-input.jsonl.gz")],
    "340-train-full": [(PIN340, f"{ROOT}/stage-c-replay-smoke-v1/full/train.jsonl.gz")],
    "346-held-full": [(PIN346, f"{ROOT}/stage-c-held-restoration-v1/history.jsonl.gz")],
    "348-held-full": [(PIN348, f"{ROOT}/stage-c-held-restoration-48-v1/shard-{i:02d}/history.jsonl.gz")
                      for i in range(1, 7)],
    "471-train-full": [(PIN471, f"{ROOT}/stage-c-replay-expanded-v1/data/train.jsonl.gz")],
}


def read_pin(repo, pin, path):
    blob = subprocess.check_output(["git", "-C", str(repo), "show", f"{pin}:{path}"])
    return {"commit": pin, "path": path, "sha256": sha256(blob).hexdigest()}, [
        json.loads(line) for line in gzip.decompress(blob).splitlines()]


def visible(h):
    if h is None:
        return []
    active = {}
    for event in h["events"]:
        if event["episode"] > h["observed_at"]:
            break
        if event["op"] == "put":
            active[event["support"]] = event
        elif event["op"] == "withdraw":
            del active[event["support"]]
        else:
            raise ValueError("unexpected projected operation")
    return [active[key] for key in sorted(active) if active[key]["from"] <= h["valid_at"] < active[key]["until"]]


def visible_payload(history):
    return tuple((e["support"], e["episode"], e["from"], e["until"], e["text"]) for e in visible(history))


def audit(repo, projection):
    reports = {}
    for name, pins in FILES.items():
        sources, hist, ids = [], Counter(), set()
        for pin, path in pins:
            source, rows = read_pin(repo, pin, path)
            ids.update(r["id"] for r in rows)
            if name.endswith("-notices"):
                histories = projection(rows, name == "330-train-notices")
            else:
                histories = [r["history"] for r in rows]
            counts = Counter(len(visible(history)) for history in histories)
            source["rows"] = len(rows)
            sources.append(source)
            hist.update(counts)
        assert sum(hist.values()) == len(ids)
        reports[name] = {"sources": sources, "rows": len(ids), "visible_histogram": dict(hist),
                         "raw_target_width_rows": {k: hist[k] for k in (8, 16, 32, 48, 64)}}
    return reports


if __name__ == "__main__":
    from importlib.util import module_from_spec, spec_from_file_location
    import sys

    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--projector", type=Path, required=True)
    parser.add_argument("--upstream", type=Path, required=True)
    args = parser.parse_args()
    spec = spec_from_file_location("audit", args.upstream / "audit.py")
    upstream_audit = module_from_spec(spec)
    sys.modules["audit"] = upstream_audit
    spec.loader.exec_module(upstream_audit)
    sys.path.insert(0, str(args.upstream))
    from free_panel import project

    def project_inputs(rows, train):
        items = [upstream_audit.extract(row, train) for row in rows]
        return project(args.projector, items).values()

    print(json.dumps(audit(args.repo, project_inputs), indent=2, sort_keys=True))

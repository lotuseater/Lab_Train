"""Compact paired CPU evidence from the two probe JSON files."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import random
from statistics import fmean
import sys


def paired(rows, metric):
    grouped = defaultdict(list)
    for r in rows:
        grouped[r["photo"]].append(r["adaptive"][metric] - r["raw"][metric])
    delta = [fmean(grouped[key]) for key in sorted(grouped)]
    rng = random.Random(470)
    means = sorted(fmean(rng.choices(delta, k=len(delta))) for _ in range(10000))
    return {"delta": fmean(delta), "p025": means[249], "p975": means[9749],
            "wins": sum(x > 1e-12 for x in delta), "losses": sum(x < -1e-12 for x in delta),
            "worst": min(delta), "best": max(delta)}


def summarize(path, grids, count):
    data = json.loads(Path(path).read_text())
    assert set(map(int, data["summary"])) == set(grids)
    for grid, summary in data["summary"].items():
        rows = [r for r in data["records"] if r["grid"] == int(grid)]
        assert len(rows) == count and summary["anchorLoss"] == 0
        summary["decisions"] = Counter(r["decision"] for r in rows)
        summary["photoDeltas"] = {m: paired(rows, m) for m in ("iou", "boundaryF1At3px")}
    return data["summary"]


source = Path(__file__).with_name("adaptive-mask.cpp").read_bytes()
print(json.dumps({"source_sha256": hashlib.sha256(source).hexdigest(),
                  "codec467": summarize(sys.argv[1], [24, 48], 28),
                  "sources521": summarize(sys.argv[2], [24, 48, 64], 65)}, indent=2, sort_keys=True))

"""Check factorial balance, provenance and overlap on named training banks."""
from collections import Counter, defaultdict
import gzip
import hashlib
from itertools import product
import json
import re
import subprocess
import unicodedata

from build import HOME

REV = "f406a72ae15a90a5f2b72dc84cb495b3c3f810c5"
BANKS = (
    "reasoning-formal-curve-20261225/w72/train.jsonl.gz",
    "mixed-topic-27b/replay-21topic-20261225/train.jsonl.gz",
    *(f"candidates/civil-arithmetic-edge-cases-20261226/train.{lang}.jsonl.gz" for lang in ("en", "uk")),
    *(f"candidates/civil-crossed-cards-20261226/train.x{i:02d}.{lang}.jsonl.gz"
      for i in range(1, 5) for lang in ("en", "uk")),
)
LITERAL = re.compile(r"(?<![\w.])[+-]?\d+(?![\w.]\d)")
V1 = "reasoning-exact-integer-boundary-20270101/data/held-input.jsonl"


def norm(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def read(name):
    return [json.loads(line) for line in (HOME / "data" / name).read_bytes().splitlines()]


def audit():
    manifest = json.loads((HOME / "data/MANIFEST.json").read_bytes())
    for name, pin in manifest["files"].items():
        assert hashlib.sha256((HOME / "data" / name).read_bytes()).hexdigest() == pin
    prompts = {norm(row["prompt"]) for row in read("held-input.jsonl")}
    masked = {LITERAL.sub("#", text) for text in prompts}
    groups, bands, vals = defaultdict(list), Counter(), {}
    for row in read("held-key.jsonl"):
        groups[row["cluster"]].append(row)
    dist, prefixes, label_signs = set(), defaultdict(set), defaultdict(Counter)
    for cluster, rows in groups.items():
        assert len(rows) == 56
        assert {(r["lang"], r["source_alias"], r["variant"]) for r in rows} == set(
            product(("en", "uk"), (False, True), range(14)))
        band, bucket, gap = rows[0]["band"], rows[0]["gap_bucket"], rows[0]["gap"]
        assert all((r["band"], r["gap_bucket"], r["gap"]) == (band, bucket, gap) for r in rows)
        bands[band, bucket] += 1
        pairs = {alias: {tuple(row["source_pair"]) for row in rows if row["source_alias"] == alias}
                 for alias in (False, True)}
        (x, a), = pairs[True]
        (x2, b), = pairs[False]
        assert x == x2 and 2*x == a+b
        assert len({len(str(n)) for n in (x, a, b)}) == 1
        assert len({str(n)[-4:] for n in (x, a, b)}) == 1
        dist.add(gap)
        prefixes[band].update(str(v)[:6] for v in (x, a, b))
        for value in (x, a, b):
            assert value not in vals
            vals[value] = cluster
        for r in rows:
            answer = r["answer"]
            if answer == "unknown":
                category = "unknown"
            else:
                v = int(answer)
                category = "positive" if v > 0 else "negative" if v < 0 else "zero"
            label_signs[r["op"], r["lang"], r["source_alias"]][category] += 1
    assert len(groups) == 128 and len(bands) == 16 and set(bands.values()) == {8}
    assert len(prompts) == manifest["rows"]
    reports = {}
    for file in (*BANKS, V1):
        payload = subprocess.check_output(["git", "-C", str(HOME), "show", f"{REV}:{file}"])
        lines = (gzip.decompress(payload) if file.endswith(".gz") else payload).splitlines()
        exact, shape, shared = 0, 0, set()
        for line in lines:
            row = json.loads(line)
            text = norm(row["prompt"])
            exact += text in prompts
            shape += LITERAL.sub("#", text) in masked
            shared.update(abs(int(x)) for x in LITERAL.findall(text) if len(x.lstrip("+-")) >= 12)
        hit = set(vals) & shared
        assert exact == shape == len(hit) == 0, (file, exact, shape, sorted(hit))
        reports[file] = dict(rows=len(lines), exact_prompt=exact, number_masked_prompt=shape,
                             shared_operand_magnitudes=len(hit), sha256=hashlib.sha256(payload).hexdigest())
    return dict(source_commit=REV, banks=reports, gap_count=len(dist), gap_min=min(dist), gap_max=max(dist),
                distinct_six_digit_prefixes_by_band={str(k): len(v) for k, v in sorted(prefixes.items())},
                labels={"/".join(map(str, key)): value for key, value in sorted(label_signs.items())})


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True))

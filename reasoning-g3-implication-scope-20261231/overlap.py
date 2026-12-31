"""Report exact normalized collisions with the pinned readable G3 files."""
import gzip
import hashlib
import json
import re
import subprocess
import unicodedata

from verify import HOME, load

REV = "91e12b98454fc4890b3d73e33b22503ec1539d1c"
FILES = (
    "reasoning-g3-background-20261231/data/train.jsonl.gz",
    "reasoning-formal-refresh-20261230/data/train.jsonl.gz",
    "reasoning-g3-polarity-20261230/plain/train.jsonl.gz",
    "reasoning-g3-polarity-20261230/crossed/train.jsonl.gz",
) + tuple(
    f"reasoning-g3-{panel}-20261230/data/held_{lang}.jsonl.gz"
    for panel in ("unseen-wording", "query-swap") for lang in ("en", "uk")
)


def norm(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def keys(row):
    text = row["prompt"].encode()
    stops = row["statement_ends"]
    bounds = zip([0, *stops[:-1]], stops, strict=True)
    return (row.get("world_id", row.get("group_id", "")),
            re.sub(r"\s+", "", row["formal"].split("=>")[0]),
            norm(row["prompt"]), norm(text[:stops[-1]].decode()),
            {norm(text[a:b].decode()) for a, b in bounds})


if __name__ == "__main__":
    rows = load(HOME / "data/train.jsonl.gz")
    expected = [set() for _ in range(5)]
    for row in rows:
        *fields, clauses = keys(row)
        for values, field in zip(expected[:4], fields, strict=True):
            values.add(field)
        expected[4].update(clauses)
    report = {}
    for file in FILES:
        blob = subprocess.check_output(["git", "-C", str(HOME), "show", f"{REV}:{file}"])
        reference = gzip.decompress(blob).splitlines()
        hits = [0] * 5
        for line in reference:
            *fields, clauses = keys(json.loads(line))
            for index, field in enumerate(fields):
                hits[index] += field in expected[index]
            hits[4] += bool(clauses & expected[4])
        assert not any(hits), (file, hits)
        report[file] = {"sha256": hashlib.sha256(blob).hexdigest(), "rows": len(reference),
                        "rows_with_match": dict(zip(("world", "formal", "prompt", "premises", "any_clause"), hits))}
    print(json.dumps({"source_commit": REV, "banks": report, "sealed_excluded": "#417"}, indent=2, sort_keys=True))

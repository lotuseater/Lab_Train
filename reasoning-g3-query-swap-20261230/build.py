"""Derive a query-only counterfactual from the sealed #415 evaluation."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import re

SOURCE_COMMIT = "aa2d9167dfffa09d68912577ec61077605273415"
SOURCE_MANIFEST = "6d368f57d0945709e17377171461ac6a44175312fa775e861a2723a58ee13e44"


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def load_source(path):
    raw = (path / "MANIFEST.json").read_bytes()
    if digest(raw) != SOURCE_MANIFEST:
        raise ValueError("wrong #415 manifest")
    result = {}
    for name, pin in json.loads(raw)["files"].items():
        if not name.endswith("-input.jsonl.gz"):
            blob = (path / name).read_bytes()
            if digest(blob) != pin["sha256"]:
                raise ValueError(f"wrong #415 file {name}")
            result[name] = list(map(json.loads, gzip.decompress(blob).splitlines()))
            if len(result[name]) != pin["rows"]:
                raise ValueError(f"wrong #415 row count {name}")
    return result


def swap(row):
    _, query = row["question"]
    original = query["who"]
    persons = {f["who"] for op, f in row["statements"] if op == "r_fact"}
    other, = persons - {original}
    prefix = row["statement_ends"][-1]
    end = row["question_end"]
    raw = row["prompt"].encode()
    change, n = re.subn(rb"\b" + re.escape(original.encode()) + rb"\b", other.encode(), raw[prefix:end])
    if n != 1:
        raise ValueError(f"question owner not unique: {row['id']}")
    old_query = f"q_logic({original}, {query['trait']}) => {row['answer']}."
    if not row["formal"].endswith(old_query):
        raise ValueError("unexpected source formal suffix")
    formal = row["formal"].removesuffix(old_query) + f"q_logic({other}, {query['trait']}) => unknown."
    return dict(
        row, id=row["id"] + "/swap", original_id=row["id"], pair_id=row["id"],
        prompt=(raw[:prefix] + change + raw[end:]).decode(),
        question=["q_logic", dict(query, who=other)], question_end=prefix + len(change),
        formal=formal, answer="unknown", proof_depth=None, original_proof_depth=row["proof_depth"],
    )


def write(source, target):
    target.mkdir(parents=True, exist_ok=True)
    manifest = {"license": "CC0-1.0", "eval_only": True, "source_commit": SOURCE_COMMIT,
                "source_manifest_sha256": SOURCE_MANIFEST, "new_worlds": 0, "files": {}}
    for name, originals in load_source(source).items():
        swapped = list(map(swap, originals))
        manifest["files"][name] = {"rows": len(swapped), "source_order_sha256": digest(
            "".join(row["id"] + "\n" for row in originals).encode())}
        for filename, records in (
            (name, swapped),
            (name.replace(".jsonl.gz", "-input.jsonl.gz"),
             [{"id": r["id"], "prompt": r["prompt"]} for r in swapped]),
        ):
            raw = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in records).encode()
            buffer = io.BytesIO()
            with gzip.GzipFile(fileobj=buffer, mode="wb", mtime=0, compresslevel=9) as archive:
                archive.write(raw)
            payload = buffer.getvalue()
            (target / filename).write_bytes(payload)
            manifest["files"].setdefault(filename, {}).update(rows=len(records), sha256=digest(payload))
    (target / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    home = Path(__file__).resolve().parent
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source", type=Path, default=home.parent / "reasoning-g3-unseen-wording-20261230/data")
    cli.add_argument("--out", type=Path, default=home / "data")
    args = cli.parse_args()
    write(args.source, args.out)

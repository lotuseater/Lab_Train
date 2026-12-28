"""Freeze matched, original exception-scope prose evaluation cases."""

import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
INSTRUCTIONS = {
    "en": "Write a short notice in your own words. Preserve the default, the stated exception, and the other instruction.",
    "uk": "Напишіть коротке оголошення своїми словами. Збережіть загальне правило, зазначений виняток та іншу вказівку.",
}


def build(out):
    source = HERE / "cases.tsv"
    with source.open(encoding="utf-8", newline="") as stream:
        cases = list(csv.DictReader(stream, delimiter="\t"))
    groups = Counter((row["id"], row["lang"]) for row in cases)
    if len(groups) != len(cases) or set(groups) != {
        (row["id"], lang) for row in cases for lang in INSTRUCTIONS
    }:
        raise ValueError("duplicate or missing translation")
    prompts, keys = [], []
    for row in cases:
        if (
            any(not field for field in row.values())
            or row["exception_a"] == row["exception_b"]
        ):
            raise ValueError(f"bad source row: {row['id']}")
        lang = row["lang"]
        for arm in ("a", "b"):
            ident = f"exception-{row['id']}-{lang}-{arm}"
            prompts.append(
                {
                    "id": ident,
                    "prompt": "\n".join(
                        (
                            row["setting"],
                            row["rule"],
                            row[f"exception_{arm}"],
                            row["fixed"],
                            INSTRUCTIONS[lang],
                        )
                    ),
                }
            )
            opposite = "b" if arm == "a" else "a"
            keys.append(
                {
                    "id": ident,
                    "group_id": f"exception-{row['id']}",
                    "language": lang,
                    "arm": arm,
                    "criteria": [
                        row["criterion_rule"],
                        row[f"criterion_{arm}"],
                        row["criterion_fixed"],
                    ],
                    "opposite_exception": row[f"criterion_{opposite}"],
                }
            )
    out.mkdir(exist_ok=True, parents=True)
    files = {}
    for name, rows in (("input.jsonl", prompts), ("key.jsonl", keys)):
        payload = "".join(
            json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows
        ).encode()
        (out / name).write_bytes(payload)
        files[name] = hashlib.sha256(payload).hexdigest()
    manifest = {
        "license": "CC0-1.0",
        "source": "Original authored EN/UK parallel notices",
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "rows": len(prompts),
        "worlds": len(cases) // 2,
        "files": files,
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, sort_keys=True, indent=2) + "\n"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=HERE / "data")
    build(p.parse_args().out)

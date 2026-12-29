"""Freeze two-language ordinary handoff messages with swapped evidence."""

import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
INSTRUCTIONS = {
    "en": "Send a brief handoff to a coworker in your own words. Cover both items, making clear what was checked and what wasn't. Include the instruction for the next shift.",
    "uk": "Напишіть колезі коротке повідомлення своїми словами. Згадайте обидва предмети й уточніть, що перевірено, а що ні. Передайте також вказівку для наступної зміни.",
}
MODES = {"report", "inference", "unchecked"}


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def write(path, rows):
    payload = "".join(
        json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows
    ).encode()
    path.write_bytes(payload)
    return digest(payload)


def read(path):
    with path.open(encoding="utf-8") as handle:
        return list(map(json.loads, handle))


def lexemes(text):
    return Counter(re.findall(r"\w+|[^\w\s]", text))


def build(out):
    source = HERE / "cases.tsv"
    with source.open(encoding="utf-8", newline="") as stream:
        cases = list(csv.DictReader(stream, delimiter="\t"))
    groups = {}
    for row in cases:
        group = groups.setdefault(row["id"], {})
        if row["lang"] in group or any(not v for v in row.values()):
            raise ValueError("duplicate or incomplete bilingual case")
        group[row["lang"]] = row
    inputs, keys, census = [], [], Counter()
    for group_id, group in sorted(groups.items()):
        modes = {r["mode"] for r in group.values()}
        if set(group) != set(INSTRUCTIONS) or len(modes) != 1 or not modes <= MODES:
            raise ValueError("missing translation or mismatched mode")
        mode = modes.pop()
        order = census[mode] % 2
        census[mode] += 1
        for lang, row in group.items():
            items = (row["first"], row["second"])
            if items[0].casefold() == items[1].casefold():
                raise ValueError("same item twice")
            texts = []
            for idx, arm in enumerate(("a", "b")):
                criteria = [
                    row["verified"].format(item=items[idx]),
                    row["open"].format(item=items[1 - idx]),
                    row["next"],
                ]
                statements = criteria[:2][:: 1 if order == 0 else -1]
                prompt = "\n".join(
                    (row["setting"], *statements, criteria[2], INSTRUCTIONS[lang])
                )
                ident = digest(("ordinary-source-handoff/" + prompt).encode())
                inputs.append({"id": ident, "prompt": prompt})
                keys.append(
                    {
                        "id": ident,
                        "group_id": group_id,
                        "language": lang,
                        "mode": mode,
                        "arm": arm,
                        "criteria": criteria,
                    }
                )
                texts.append(prompt)
            if lexemes(texts[0]) != lexemes(texts[1]) or texts[0] == texts[1]:
                raise ValueError("pair changes lexical features or has no swap")
    if census != dict.fromkeys(MODES, 4) or len({row["id"] for row in inputs}) != len(
        inputs
    ):
        raise ValueError("unexpected panel composition")
    out.mkdir(parents=True, exist_ok=True)
    files = {
        name: write(out / name, sorted(rows, key=lambda row: row["id"]))
        for name, rows in (("input.jsonl", inputs), ("key.jsonl", keys))
    }
    manifest = {
        "license": "CC0-1.0",
        "split": "public_development_eval_only",
        "source": "Original authored ordinary EN/UK handoffs",
        "source_sha256": digest(source.read_bytes()),
        "rows": len(inputs),
        "worlds": len(groups),
        "worlds_by_mode": census,
        "files": files,
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=HERE / "data")
    build(cli.parse_args().out)

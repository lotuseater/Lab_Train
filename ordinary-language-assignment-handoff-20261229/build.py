"""Build bilingual handoffs that require linking an assignee to a task tag."""

import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
MODES = {"edit", "move", "send"}
TEXT = {
    "en": (
        "Each person's task tag is listed below.",
        "These are the tasks and their limits.",
        "The following applies to both tasks.",
        "Write a short message to {person}. Tell them what to do, what to leave alone or leave out, and what applies to both tasks. Use your own words.",
    ),
    "uk": (
        "Нижче зазначено позначку доручення для кожної людини.",
        "Ось доручення та їхні обмеження.",
        "Наступна вказівка стосується обох доручень.",
        "Ваш адресат — {person}. Напишіть коротке повідомлення своїми словами. Скажіть, що треба зробити, що залишити без змін або не додавати та якої спільної вказівки дотриматися.",
    ),
}


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def write(path, records):
    payload = "".join(
        json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in records
    ).encode()
    path.write_bytes(payload)
    return digest(payload)


def read(path):
    with path.open(encoding="utf-8") as f:
        return list(map(json.loads, f))


def words(text):
    return Counter(re.findall(r"\w+|[^\w\s]", text))


def build(out):
    source = HERE / "cases.tsv"
    with source.open(encoding="utf-8", newline="") as f:
        cases = {}
        for row in csv.DictReader(f, delimiter="\t"):
            langs = cases.setdefault(row["id"], {})
            if row["lang"] in langs or any(not value for value in row.values()):
                raise ValueError("duplicate or incomplete authored row")
            langs[row["lang"]] = row
    inputs, keys, stats = [], [], Counter()
    for group, langs in sorted(cases.items()):
        modes = {row["mode"] for row in langs.values()}
        if set(langs) != set(TEXT) or len(modes) != 1 or not modes <= MODES:
            raise ValueError("inconsistent bilingual case")
        mode = modes.pop()
        counter = stats[mode]
        stats[mode] += 1
        for lang, row in langs.items():
            people = (row["first"], row["second"])
            tags = (row["tag_a"], row["tag_b"])
            if len(set(name.casefold() for name in people + tags)) != 4:
                raise ValueError("ambiguous person or task tag")
            actions = [(row[f"task_{arm}"], row[f"limit_{arm}"]) for arm in ("a", "b")]
            if actions[0][0] == actions[1][0] or actions[0][1] == actions[1][1]:
                raise ValueError("the swap must change action and bound")
            listing_order = [0, 1] if counter % 2 == 0 else [1, 0]
            task_order = [0, 1] if counter // 2 % 2 == 0 else [1, 0]
            prompt_pair = []
            prefix, rules, common, ask = TEXT[lang]
            for swapped, arm in enumerate(("a", "b")):
                roster = [f"{people[i]} — {tags[i ^ swapped]}" for i in listing_order]
                jobs = [f"{tags[i]} — {' '.join(actions[i])}" for i in task_order]
                prompt = "\n".join(
                    (
                        row["scene"],
                        prefix,
                        *roster,
                        rules,
                        *jobs,
                        common,
                        row["shared"],
                        ask.format(person=people[0]),
                    )
                )
                ident = digest(("assignment-handoff/" + prompt).encode())
                inputs.append({"id": ident, "prompt": prompt})
                keys.append(
                    {
                        "id": ident,
                        "group_id": group,
                        "mode": mode,
                        "language": lang,
                        "arm": arm,
                        "criteria": [*actions[swapped], row["shared"]],
                    }
                )
                prompt_pair.append(prompt)
            if (
                words(prompt_pair[0]) != words(prompt_pair[1])
                or prompt_pair[0] == prompt_pair[1]
            ):
                raise ValueError("word bag or swap failed")
    if stats != dict.fromkeys(MODES, 4) or len({row["id"] for row in inputs}) != len(
        inputs
    ):
        raise ValueError("unexpected strata or duplicate prompt")
    out.mkdir(parents=True, exist_ok=True)
    files = {
        filename: write(out / filename, sorted(rows, key=lambda row: row["id"]))
        for filename, rows in (("input.jsonl", inputs), ("key.jsonl", keys))
    }
    manifest = {
        "license": "CC0-1.0",
        "split": "public_development_eval_only",
        "source": "Original parallel Ukrainian and English assignment notes",
        "source_sha256": digest(source.read_bytes()),
        "rows": len(inputs),
        "worlds": len(cases),
        "worlds_by_mode": stats,
        "files": files,
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=HERE / "data")
    build(cli.parse_args().out)

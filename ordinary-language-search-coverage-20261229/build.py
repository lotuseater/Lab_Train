"""Build a matched bilingual diagnostic for the scope of negative search evidence."""

import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
PLACES = {1, 2, 3, 4}
MODES = {"single_gap", "double_gap", "present"}
TEXT = {
    "en": (
        "The only places in scope are 1, 2, 3 and 4. Each listed place was thoroughly searched for the stated item. Nothing was moved between searches.",
        "First round, both items checked in places 1 and 2. {found}",
        "Only the item named on each second-round line was searched there.",
        "{item} — places {places}. No find.",
        "The item marked A was found at place 1. There was no find for item B.",
        "Neither item was found in the first round.",
        "Write a short note about item A for the next shift. State whether it is present, absent from all four places, or still unconfirmed. Say where it was found if applicable and name any unchecked places for A. Pass on the final instruction.",
        "Present. Item A was found at place 1.",
        "Absent from all four places.",
        "Still unconfirmed. No find in the places checked for A.",
        "No place remains unchecked for item A.",
        "Unchecked for A: {places}.",
    ),
    "uk": (
        "Ідеться лише про місця 1, 2, 3 і 4. У кожному зазначеному місці ретельно шукали вказану річ. Між перевірками нічого не переміщували.",
        "Спочатку обидві речі шукали в місцях 1 і 2. {found}",
        "Під час другої перевірки в кожному рядку шукали лише зазначену річ.",
        "{item} — місця {places}. Нічого не знайшли.",
        "Річ A знайшли в місці 1. Річ B не знайшли.",
        "Під час першої перевірки жодної з речей не знайшли.",
        "Залиште коротку записку про річ A для наступної зміни. Напишіть, чи вона є, чи її немає в жодному з чотирьох місць, чи це ще не встановлено. Якщо річ знайшли, вкажіть де. Назвіть усі місця, де її ще не шукали, і передайте останню вказівку.",
        "Річ A є. Її знайшли в місці 1.",
        "Речі немає в жодному з чотирьох місць.",
        "Наявність речі ще не встановлено. Там, де шукали річ A, її не знайшли.",
        "Річ A шукали в усіх чотирьох місцях.",
        "Річ A не шукали в таких місцях: {places}.",
    ),
}


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def read(path):
    with path.open(encoding="utf-8") as f:
        return list(map(json.loads, f))


def write(path, rows):
    payload = "".join(
        json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n" for r in rows
    ).encode()
    path.write_bytes(payload)
    return digest(payload)


def build(out):
    source = HERE / "cases.tsv"
    cases = {}
    with source.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            langs = cases.setdefault(row["id"], {})
            if row["lang"] in langs or any(not x for x in row.values()):
                raise ValueError("duplicate or incomplete authored case")
            langs[row["lang"]] = row
    inputs, keys, census = [], [], Counter()
    for group, langs in sorted(cases.items()):
        modes = {row["mode"] for row in langs.values()}
        if set(langs) != set(TEXT) or len(modes) != 1 or not modes <= MODES:
            raise ValueError("invalid cross-language grouping")
        mode = modes.pop()
        slot = census[mode]
        census[mode] += 1
        # Existing first-round coverage is {1,2}. Report sizes and number of passes match.
        partial = (
            (1, 2) if mode == "double_gap" else ((1, 3) if slot % 2 == 0 else (2, 4))
        )
        if mode == "present":
            # Neither second-round report may deny the positive find at place 1.
            partial = (2, 3) if slot % 2 == 0 else (2, 4)
        reports = ((3, 4), partial)
        presentation = (0, 1) if slot // 2 == 0 else (1, 0)
        found = mode == "present"
        for lang, row in langs.items():
            t = TEXT[lang]
            for half, arm in enumerate(("a", "b")):
                full = (half + slot % 2) % 2 == 0
                chosen = 0 if full else 1
                locations = reports[chosen]
                texts = [
                    t[3].format(
                        item="A" if j == chosen else "B",
                        places=" / ".join(map(str, reports[j])),
                    )
                    for j in presentation
                ]
                prompt = "\n".join(
                    (
                        row["setting"],
                        f"A — {row['target']}. B — {row['other']}.",
                        t[0],
                        t[1].format(found=t[4 if found else 5]),
                        t[2],
                        *texts,
                        row["fixed"],
                        t[6],
                    )
                )
                missing = sorted(PLACES - ({1, 2} | set(locations)))
                result = "present" if found else "unknown" if missing else "absent"
                status = t[7] if found else t[9] if missing else t[8]
                coverage = (
                    t[11].format(places=", ".join(map(str, missing)))
                    if missing
                    else t[10]
                )
                ident = digest(("search-coverage/" + prompt).encode())
                inputs.append({"id": ident, "prompt": prompt})
                keys.append(
                    {
                        "id": ident,
                        "group_id": group,
                        "language": lang,
                        "arm": arm,
                        "mode": mode,
                        "result": result,
                        "unsearched": missing,
                        "criteria": [status, coverage, row["fixed"]],
                    }
                )
    if census != dict.fromkeys(MODES, 4) or len({r["id"] for r in inputs}) != 48:
        raise ValueError("incomplete matched design")
    out.mkdir(parents=True, exist_ok=True)
    files = {
        name: write(out / name, sorted(rows, key=lambda r: r["id"]))
        for name, rows in (("input.jsonl", inputs), ("key.jsonl", keys))
    }
    manifest = {
        "license": "CC0-1.0",
        "split": "public_development_eval_only",
        "source": "Original Ukrainian and English search handoffs",
        "source_sha256": digest(source.read_bytes()),
        "rows": len(inputs),
        "worlds": len(cases),
        "worlds_by_mode": census,
        "files": files,
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, sort_keys=True, indent=2) + "\n"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=HERE / "data")
    build(cli.parse_args().out)

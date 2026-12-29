"""Build matched bilingual development prompts for scoped corrections."""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
LABELS = {
    "en": ("Original plan", "Time", "Place", "Approved", "Discarded",
           "Write a short message for the next person giving the final time and place and the standing instruction. Apply only the approved correction to the field it names."),
    "uk": ("Початковий план", "Час", "Місце", "Затверджено", "Відхилено",
           "Напишіть коротке повідомлення для наступної зміни. Укажіть остаточний час, місце й чинну вказівку. Застосуйте лише затверджене виправлення до поля, якого воно стосується."),
}


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def read(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def write(path, rows):
    blob = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
                   for row in sorted(rows, key=lambda row: row["id"])).encode()
    path.write_bytes(blob)
    return digest(blob)


def oracle(prompt, language):
    root, time, place, accepted, _, _ = LABELS[language]
    initial = re.search(rf"^{root}\. {time}: ([0-9:]+)\. {place}: ([^.]+)\.$",
                        prompt, flags=re.MULTILINE)
    patch = re.search(rf"^{accepted}\. ({time}|{place}): ([^.]+)\.$",
                      prompt, flags=re.MULTILINE)
    hour, room = initial.groups()
    field, value = patch.groups()
    return (value, room) if field == time else (hour, value)


def build(out):
    source = HERE / "cases.tsv"
    worlds = defaultdict(dict)
    with source.open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file, delimiter="\t"):
            group, lang = row["id"], row["lang"]
            if lang in worlds[group] or any(not value for value in row.values()):
                raise ValueError("duplicate or incomplete case")
            worlds[group][lang] = row
    counts = Counter()
    prior_shortcuts = Counter()
    inputs, key = [], []
    for group, cases in sorted(worlds.items()):
        mode = cases["en"]["mode"]
        if set(cases) != set(LABELS) or cases["uk"]["mode"] != mode:
            raise ValueError("incomplete bilingual case")
        if any(cases["en"][col] != cases["uk"][col] for col in ("old_time", "new_time", "other_time")):
            raise ValueError("translations disagree on times")
        index = counts[mode]
        counts[mode] += 1
        for language, case in cases.items():
            initial, hour, room, accepted, discarded, request = LABELS[language]
            base = (case["old_time"], case["old_place"])
            patches = {
                "time": ((0, case["new_time"]), (0, case["other_time"])),
                "place": ((1, case["new_place"]), (1, case["other_place"])),
                "cross": ((0, case["new_time"]), (1, case["new_place"])),
            }[mode]
            if len(set(patches)) != 2 or any(base[field] == value for field, value in patches):
                raise ValueError("patch does not make a distinct update")
            order = (0, 1) if index % 2 else (1, 0)
            for arm in range(2):
                approved = (arm + index // 2) % 2
                status = [discarded, discarded]
                status[approved] = accepted
                notes = [f"{status[i]}. {(hour, room)[patches[i][0]]}: {patches[i][1]}."
                         for i in order]
                prompt = "\n".join((case["setting"], f"{initial}. {hour}: {base[0]}. {room}: {base[1]}.",
                                    *notes, case["fixed"], request))
                result = tuple(patches[approved][1] if field == patches[approved][0] else original
                               for field, original in enumerate(base))
                if oracle(prompt, language) != result:
                    raise ValueError(f"visible oracle disagrees in {group}")
                ident = digest(("field-correction/" + prompt).encode())
                inputs.append(dict(id=ident, prompt=prompt))
                key.append(dict(id=ident, group_id=group, language=language, arm="ab"[arm], mode=mode,
                                time=result[0], place=result[1],
                                criteria=[f"{hour}: {result[0]}", f"{room}: {result[1]}", case["fixed"]]))
                applied_both = list(base)
                for patch in order:
                    field, value = patches[patch]
                    applied_both[field] = value
                prior_shortcuts.update(
                    rows=1, always_first=approved == order[0], always_last=approved == order[1],
                    apply_both=tuple(applied_both) == result, ignore_corrections=base == result,
                )
    if counts != {"time": 4, "place": 4, "cross": 4} or len({r["id"] for r in inputs}) != 48:
        raise ValueError("unbalanced corpus")
    out.mkdir(parents=True, exist_ok=True)
    files = {"input.jsonl": write(out / "input.jsonl", inputs), "key.jsonl": write(out / "key.jsonl", key)}
    manifest = dict(license="CC0-1.0", split="public_development_eval_only",
                    source="Original matched Ukrainian and English corrections",
                    source_sha256=digest(source.read_bytes()), worlds=len(worlds), rows=len(inputs),
                    worlds_by_mode=counts, shortcuts=prior_shortcuts, files=files)
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "data")
    build(parser.parse_args().out)

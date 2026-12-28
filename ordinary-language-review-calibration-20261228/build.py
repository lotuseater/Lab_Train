"""Build blind rehearsal cards and review keys for original bilingual prose."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random


HERE = Path(__file__).resolve().parent
LANGS = {"en", "uk"}
FORMS = ("a", "b")
VARIANTS = {
    "grounded": ([True, True, True], False),
    "paraphrase": ([True, True, True], False),
    "omission": ([True, True, False], False),
    "contradiction": ([True, False, True], True),
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def render(data):
    return "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in data).encode()


def cases():
    seen = set()
    for line in (HERE / "cases.tsv").read_text().splitlines():
        case, family, lang, prompt, a, b, c, full, alternative, omitted, contradiction = line.split("|")
        if lang not in LANGS or (case, lang) in seen or len({full, alternative, omitted, contradiction}) != 4:
            raise ValueError("invalid or duplicated source")
        seen.add((case, lang))
        for variant, answer in zip(VARIANTS, (full, alternative, omitted, contradiction), strict=True):
            grades, critical = VARIANTS[variant]
            yield {
                "case": case, "family": family, "language": lang, "variant": variant,
                "prompt": prompt, "criteria": [a, b, c], "response": answer,
                "expected": {"criteria": grades, "critical_error": critical},
            }
    if len(seen) != 32 or not all((case, "en") in seen and (case, "uk") in seen for case, _ in seen):
        raise ValueError("incomplete independent cases")


def build(out):
    source = list(cases())
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    ids = set()
    for form in FORMS:
        cards = []
        keys = []
        for row in source:
            spelling = f"{form}/{row['case']}/{row['language']}/{row['variant']}"
            identifier = f"card-{digest(spelling.encode())[:20]}"
            if identifier in ids:
                raise ValueError("card collision")
            ids.add(identifier)
            cards.append({"id": identifier, **{k: row[k] for k in ("language", "prompt", "criteria", "response")}})
            keys.append({"id": identifier, "form": form,
                         **{k: row[k] for k in ("case", "family", "language", "variant", "expected")}})
        random.Random(738791 + ord(form)).shuffle(cards)
        for filename, records in ((f"cards-{form}.jsonl", cards), (f"key-{form}.jsonl", keys)):
            p = out / filename
            payload = render(records)
            p.write_bytes(payload)
            files[filename] = {"sha256": digest(payload), "rows": len(records)}
    manifest = {
        "source": "Original authored rehearsal prompts and controlled responses",
        "license": "CC0-1.0", "split": "review-calibration-only", "seed": 738791,
        "independent_situations": len({row["case"] for row in source}),
        "variants_per_language": Counter(row["variant"] for row in source if row["language"] == "en"),
        "files": files,
        "inputs": {p.name: digest(p.read_bytes()) for p in (HERE/"cases.tsv", Path(__file__))},
    }
    (out/"MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=HERE/"data")
    args = p.parse_args()
    build(args.out)

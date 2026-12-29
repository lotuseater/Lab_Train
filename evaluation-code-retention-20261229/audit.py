"""Screen the held panel against pinned CE and replay data and check token spans."""

import argparse
from collections import Counter
import importlib.util
import json
from pathlib import Path

from tokenizers import Tokenizer

HERE = Path(__file__).resolve().parent
PACKS = {
    "assembly-20261210T144211Z": "72c46db63fd7ee792403ccde8a6f34389fde2e9547e0a65d9fb3b54de2a98e82",
    "train-0654014ad3ab": "8407b08a16c0036806bca78b7381a9bb9671cf95b42bf4641accdc002b856705",
    "curriculum-2a086eb9b576": "81fe7844972ae76efb7259b492a48d5ebf0aeb9fae1b5b93766add7bc4b04d0f",
}


def audit(external, base, packs, tokenizer_path):
    pilot_root = HERE.parent / "mixed-topic-27b/candidates/ce-pilot-20261228"
    spec = importlib.util.spec_from_file_location("ce242_audit_rules", pilot_root / "build.py")
    pilot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pilot)
    config, sources = pilot.data_sources(external)
    base_pin = json.loads((pilot_root / "CENSUS.json").read_text())["files"]["train.jsonl.gz"]
    if pilot.digest(base) != base_pin or pilot.digest(tokenizer_path) != config["tokenizer_sha256"]:
        raise ValueError("unexpected frozen CE or tokenizer")
    sources["ce242"] = base
    for name, pin in PACKS.items():
        path = packs / f"{name}.jsonl.gz"
        if pilot.digest(path) != pin:
            raise ValueError(f"unexpected pack payload {name}")
        sources[name] = path
    held = HERE / "data/held.jsonl.gz"
    manifest = json.loads((held.parent / "MANIFEST.json").read_text())
    if pilot.digest(held) != manifest["files"][held.name]:
        raise ValueError("unexpected held payload")
    rows = list(pilot.read(held))
    index = pilot.HoldoutIndex({"held-code": held})
    counts = {}
    collisions = Counter()
    for name, path in sources.items():
        count = 0
        for count, row in enumerate(pilot.read(path), start=1):
            ident = row.get("id")
            if not isinstance(ident, str):
                ident = f"{name}/{count}"
            # Some historical rows have an appended answer in text.
            checks = (
                dict(row, id=ident, prompt=row.get("prompt", row.get("text", "")),
                     response=row.get("response", "")),
                dict(row, id=ident, prompt=row["text"], response="") if row.get("text") else None,
            )
            if any(index.collision(item) for item in checks if item is not None):
                collisions[name] += 1
        counts[name] = count

    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    context = {}
    straddles = Counter()
    for row in rows:
        text = row["text"]
        boundary = len(row["prompt"])
        encoded = tokenizer.encode(text, add_special_tokens=False)
        answer = sum(start >= boundary for start, _ in encoded.offsets)
        crossing = sum(start < boundary < end for start, end in encoded.offsets)
        straddles[row["topic"]] += crossing
        if not answer or len(encoded.ids) > 512:
            raise ValueError(f"answer mask or context cap failed: {row['id']}")
        values = context.setdefault(row["topic"], Counter())
        values.update(rows=1, answer_tokens=answer)
        values["max_full_tokens"] = max(values["max_full_tokens"], len(encoded.ids))
        values["min_answer_tokens"] = min(values.get("min_answer_tokens", answer), answer)

    return {
        "held_sha256": pilot.digest(held),
        "tokenizer_sha256": config["tokenizer_sha256"], "contexts": context,
        "boundary_straddling_tokens": straddles,
        "prior_sha256": {name: pilot.digest(path) for name, path in sources.items()},
        "screened_rows": counts, "screened_total": sum(counts.values()), "lexical_collisions": collisions,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("external", "base", "packs", "tokenizer"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(audit(args.external, args.base, args.packs, args.tokenizer), indent=2, sort_keys=True))

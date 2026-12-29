"""Screen candidate code against the frozen #324 audit inventory."""

import argparse
from collections import Counter
import importlib.util
import json
from pathlib import Path

from tokenizers import Tokenizer

HERE = Path(__file__).resolve().parent


def import_from(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def compare_rows(pilot, index, path):
    count, matches = 0, []
    for count, row in enumerate(pilot.read(path), 1):
        ident = row.get("id")
        ident = ident if isinstance(ident, str) else f"{path.name}/{count}"
        forms = [dict(row, id=ident, prompt=row.get("prompt", row.get("text", "")),
                      response=row.get("response", ""))]
        if row.get("text") and row["text"] != row.get("prompt"):
            forms.append(dict(row, id=ident, prompt=row["text"], response=""))
        if any(index.collision(form) for form in forms):
            matches.append(ident)
    return count, matches


def audit(external, base, packs, tokenizer_path):
    previous = HERE.parent / "evaluation-code-retention-20261229"
    old = import_from("retention_324_pins", previous / "audit.py")
    pilot_root = HERE.parent / "mixed-topic-27b/candidates/ce-pilot-20261228"
    pilot = import_from("ce242_screen", pilot_root / "build.py")
    config, paths = pilot.data_sources(external)
    frozen = json.loads((pilot_root / "CENSUS.json").read_text())["files"]["train.jsonl.gz"]
    if pilot.digest(base) != frozen or pilot.digest(tokenizer_path) != config["tokenizer_sha256"]:
        raise ValueError("unexpected CE or tokenizer")
    paths["ce242"] = base
    for name, pin in old.PACKS.items():
        path = packs / f"{name}.jsonl.gz"
        if pilot.digest(path) != pin:
            raise ValueError(f"unexpected replay input {name}")
        paths[name] = path
    paths["retention-324"] = previous / "data/held.jsonl.gz"
    old_pin = json.loads((previous / "data/MANIFEST.json").read_text())["files"]["held.jsonl.gz"]
    if pilot.digest(paths["retention-324"]) != old_pin:
        raise ValueError("changed held code fixture")

    held_paths = {
        name: path for name, path in paths.items()
        if name.startswith(("eval_", "lf1", "lfx", "retention-", "formal-dev", "formal-long"))
        or "held" in name
    }
    held_families = {
        row["family"] for path in held_paths.values() for row in pilot.read(path)
        if row.get("topic") in {"cpp", "python"} and row.get("family")
    }
    candidate = HERE / "data/train.jsonl.gz"
    manifest = json.loads((candidate.parent / "MANIFEST.json").read_text())
    if pilot.digest(candidate) != manifest["sha256"]:
        raise ValueError("unexpected candidate")
    if held_families & set(manifest["families"]):
        raise ValueError("code task family overlaps a held fixture")
    protected = pilot.HoldoutIndex(held_paths)
    _, hits = compare_rows(pilot, protected, candidate)
    if hits:
        raise ValueError(f"candidate overlaps protected evaluation: {hits[:12]}")
    index = pilot.HoldoutIndex({"candidate": candidate})
    rows, collisions = {}, {}
    for name, path in paths.items():
        count, matches = compare_rows(pilot, index, path)
        rows[name] = count
        if matches:
            collisions[name] = {"rows": len(matches), "first_three_ids": matches[:3]}
    if collisions.keys() & held_paths.keys():
        raise ValueError(f"reverse evaluation overlap {collisions.keys() & held_paths.keys()}")

    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    contexts = {}
    for row in pilot.read(candidate):
        prompt = len(tokenizer.encode(row["prompt"], add_special_tokens=False).ids)
        answer = len(tokenizer.encode("\n" + row["response"], add_special_tokens=False).ids)
        stats = contexts.setdefault(row["topic"], Counter())
        stats.update(rows=1, prompt_tokens=prompt, answer_tokens=answer)
        stats["max_complete"] = max(stats["max_complete"], prompt + answer)
        if prompt + answer > 512 or answer > 256:
            raise ValueError(f"truncated 512-token text reader budget {row['id']}")
    return dict(candidate_sha256=manifest["sha256"], tokenizer_sha256=config["tokenizer_sha256"],
                contexts=contexts, checked_prior_rows=rows, screened_total=sum(rows.values()),
                evaluation_inventory=sorted(held_paths), held_family_names=sorted(held_families),
                protected_evaluation_rows=sum(protected.counts.values()), protected_collisions=0,
                lexical_collisions=collisions,
                prior_sha256={name: pilot.digest(path) for name, path in paths.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("external", "base", "packs", "tokenizer"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(audit(args.external, args.base, args.packs, args.tokenizer), indent=2, sort_keys=True))

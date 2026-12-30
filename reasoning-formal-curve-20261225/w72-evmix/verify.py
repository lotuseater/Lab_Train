"""Verify source lineage, split boundaries and the legacy held readback."""
from collections import Counter
import json
from pathlib import Path
import re
import unicodedata

from build import SPLITS, digest, load, rows


def normalize(text):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text).casefold()).strip()


def worlds(row):
    if "source_worlds" in row:
        return set(row["source_worlds"])
    if "world_id" in row:
        return {row["world_id"]}
    return {f"w72/{row['seed']}/{row['split']}/{row['index']}"}


def wire(row):
    return json.dumps([row["statements"], row["question"]], sort_keys=True, ensure_ascii=False)


def verify(folder):
    source = load(folder.parent.parent)
    manifest = json.loads((folder / "MANIFEST.json").read_bytes())
    content = {}
    report = {}
    for split, inputs in SPLITS.items():
        name = f"{split}.jsonl.gz"
        payload = (folder / name).read_bytes()
        pin = manifest["files"][name]
        assert digest(payload) == pin["sha256"]
        selected = rows(payload)
        expected = [r for path in inputs for r in rows(source[path])]
        assert len(selected) == pin["rows"] and Counter(selected) == Counter(expected)
        if len(inputs) == 1:
            assert payload == source[inputs[0]], "held bytes changed"
        if split == "dev":
            assert selected == expected, "dev source order changed"
        parsed = list(map(json.loads, selected))
        ids = [r["id"] for r in parsed if "id" in r]
        assert len(ids) == len(set(ids)), f"repeated explicit ID in {split}"
        content[split] = {
            "world": set().union(*(worlds(r) for r in parsed)),
            "wire": {wire(r) for r in parsed},
            "prompt": {normalize(r["prompt"]) for r in parsed},
        }
        report[split] = {"rows": len(parsed), "unique_source_world_keys": len(content[split]["world"])}
    for split in SPLITS:
        if split == "train":
            continue
        for field in ("world", "wire", "prompt"):
            n = len(content["train"][field] & content[split][field])
            report[split][f"train_{field}_matches"] = n
            assert n == 0, (split, field, n)
        if split != "dev":
            report[split]["dev_world_matches"] = len(content["dev"]["world"] & content[split]["world"])
    return report


if __name__ == "__main__":
    p = Path(__file__).resolve().parent / "data"
    print(json.dumps(verify(p), sort_keys=True, indent=2))

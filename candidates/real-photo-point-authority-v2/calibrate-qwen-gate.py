"""Calibrate the predetermined #537 gates on the #543 calibration sources."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

import torch

HERE = Path(__file__).resolve().parent
CAL = HERE.parent / "photo-gate-risk-calibration-v1"
MANIFEST = "229bcb06bdcf4a883403e36014d526648e87dc542ae4158c451133061266193d"
ASSETS = "b8986cc7e8e26f9dd5805bd2c848ef3cd7f60efb7c65e3fbf699c8848ff95eef"


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


hard = load("hard_gate", "hard-edge-gate.py")
policy = load("risk_policy", "photo-risk-policy.py")
grid, held, cv = hard.grid, hard.held, hard.cv


def predict(input_pixels, edge_frames):
    torch.set_num_threads(2)
    old_paths, _, _, ids, photos, clean, marks, masks, _ = grid.transfer_panel(True)
    cp, cn, cr, cf, cm = input_pixels
    eif, ei, _, ep, en, er, ef, em = held.read_inputs(
        edge_frames, home=hard.EDGE, split="train", asset_pin=hard.EDGE_PIN, views=190, rows=1520)
    paths = old_paths | cp | ep
    grid.check(len(paths) == len(old_paths) + len(cp) + len(ep), "frame collision")
    features = grid.grid_caches(paths, "qwen-grid")["fine28"]
    training = grid.features(photos, clean, marks, ids, features)
    edge = grid.features(er, ef, em, en, features)
    calibration = grid.features(cr, cf, cm, cn, features)
    del features
    ek = {row["id"]: row for row in held.records(hard.EDGE / "data", eif, "train/key.jsonl.gz")}
    train_context, edge_context, cal_context = [grid.gate_features(value)
                                                for value in (training, edge, calibration)]
    target = masks.flatten(1).any(1).float()
    orig_worlds = sorted(set(ids), key=lambda value: (hard.rank(value), value))
    folds = {name: i % 5 for i, name in enumerate(orig_worlds)}
    groups = torch.tensor([folds[name] for name in ids])
    old = hard.group_context(train_context, target, ids, "a:")
    difficult = hard.group_context(edge_context, [ek[row["id"]]["answer"]["status"] == "outlined" for row in ei],
                                   [ek[row["id"]]["world"] for row in ei], "b:")
    selected = sorted(old, key=lambda name: (hard.rank(name), name))[:47]
    selected_edge = sorted(difficult, key=lambda name: (hard.rank(name), name))[:48]
    mixed = {name: old[name] for name in selected} | {name: difficult[name] for name in selected_edge}

    # Seed 17 was chosen before scoring. This defines one fixed policy, not an ensemble over seeds.
    head, _ = grid.train(training, masks.float(), hard.student.draws(len(training), 17), False, 17)
    _, base_members = cv.by_fold(train_context, target, groups, 17, external=cal_context)
    base_scores = base_members.mean(0)
    candidate = hard.fit_gate(mixed, cal_context, 17)
    with torch.no_grad():
        raw = head(calibration) > 0

    def binding(name, paths):
        sha = hashlib.sha256()
        sha.update(f"{name}:seed17".encode())
        for path in paths:
            sha.update(hashlib.sha256(path.read_bytes()).digest())
        return sha.hexdigest()

    extractor = [HERE / name for name in ("patch-memory-ablation.py", "qwen_photo_visibility.py", "background-held.py")]
    old_manifest = HERE.parent / "photo-history-diverse-v1/data/MANIFEST.json"
    edge_manifest = hard.EDGE / "data/MANIFEST.json"
    provenance = {
        "mask": binding("gold530", [*extractor, HERE / "mask-teacher.py", old_manifest]),
        "baseline": binding("original537", [*extractor, HERE / "background-gate-cv.py", old_manifest]),
        "candidate": binding("mixed95537", [*extractor, HERE / "hard-edge-gate.py", old_manifest, edge_manifest]),
        "preprocess": binding("coordinate-calibrated-grid", extractor),
    }

    return raw, base_scores, candidate, provenance


def main(cal_frames, edge_frames, packet_path):
    grid.check(not packet_path.exists(), "packet exists")
    grid.check(policy.digest((CAL / "data/MANIFEST.json").read_bytes()) == MANIFEST, "calibration pin")
    cif, ci, _, *input_pixels = held.read_inputs(
        cal_frames, home=CAL, split="calibration", asset_pin=ASSETS, views=96, rows=768)
    raw, base_scores, candidate, provenance = predict(input_pixels, edge_frames)
    nonempty = raw.flatten(1).any(1)
    # Load calibration labels only after all mask and gate scores are fixed.
    labels = {row["id"]: row for row in held.records(CAL / "data", cif, "calibration/key.jsonl.gz")}
    raw_manifest = (CAL / "assets/MANIFEST.json").read_bytes()
    sources_raw = (CAL / "assets/sources.jsonl").read_bytes()
    grid.check(policy.digest(raw_manifest) == ASSETS and
               policy.digest(sources_raw) == json.loads(raw_manifest)["files"]["sources.jsonl"], "source metadata pin")
    sources = {row["photo_id"]: row for row in map(json.loads, sources_raw.splitlines())}
    grid.check(len(sources) == 48 and all(row["split"] == "calibration" for row in sources.values()),
               "calibration sources")

    rows = []
    for i, row in enumerate(ci):
        target = labels[row["id"]]
        source = sources[target["world"]]
        creator = source["source_rights"]["creator_profile"].strip().rstrip("/").casefold()
        pii_free = lambda value: policy.digest(value.encode())
        rows.append({
            "id": row["id"], "pair": target["pair"], "source": pii_free(source["photo_id"]),
            "creator": pii_free(creator), "duplicate": pii_free(source["duplicate_family"]),
            "family": source["family"], "present": target["answer"]["status"] == "outlined",
            "raw_nonempty": bool(nonempty[i]), "baseline_logit": float(base_scores[i]),
            "candidate_logit": float(candidate[i]),
        })
    with packet_path.open("x", encoding="utf-8") as file:
        json.dump({"split": "calibration", "manifest_sha256": MANIFEST,
                   "provenance": provenance, "rows": rows}, file, sort_keys=True, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))

"""Rejoin a public calibration replay after the prompts-only runner exits."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

HOME = Path(__file__).resolve().parents[1] / "photo-gate-risk-calibration-v1"
PACKET = "889cfbc7a55012ebc33076c4ca8a04383c33dd133b3180a6950620e05a8de191"
MANIFEST = "229bcb06bdcf4a883403e36014d526648e87dc542ae4158c451133061266193d"
INPUT = "920e74923584c8d1b44c7c93d68853ab4e863a94edeec504118c5a825b08124d"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prediction", type=Path)
    args = parser.parse_args()
    prediction = json.loads(args.prediction.read_bytes())
    assert prediction["input_sha256"] == INPUT
    manifest_raw = (HOME / "data/MANIFEST.json").read_bytes()
    assert digest(manifest_raw) == MANIFEST
    splits = json.loads(manifest_raw)
    key = (HOME / "data/calibration/key.jsonl.gz").read_bytes()
    assert digest(key) == splits["files"]["calibration/key.jsonl.gz"]["sha256"]
    labels = {row["id"]: row for row in map(json.loads, gzip.decompress(key).splitlines())}
    source_raw = (HOME / "assets/sources.jsonl").read_bytes()
    asset_manifest = (HOME / "assets/MANIFEST.json").read_bytes()
    assert digest(asset_manifest) == splits["asset_manifest_sha256"]
    assert digest(source_raw) == json.loads(asset_manifest)["files"]["sources.jsonl"]
    sources = {row["photo_id"]: row for row in map(json.loads, source_raw.splitlines())}
    joined = []
    assert len(prediction["rows"]) == len(labels) == 768
    for output in prediction["rows"]:
        gold = labels.pop(output["id"])
        source = sources[gold["world"]]
        creator = source["source_rights"]["creator_profile"].strip().rstrip("/").casefold()
        runs = output["runs"]
        assert output["grid_size"] == 48 and bool(runs) == output["raw_nonempty"]
        if runs:
            assert len(runs) >= 2 and sum(runs) == 2304 and runs[0] >= 0 and min(runs[1:]) > 0
        joined.append({"id": output["id"], "pair": gold["pair"], "source": digest(source["photo_id"].encode()),
                       "creator": digest(creator.encode()), "duplicate": digest(source["duplicate_family"].encode()),
                       "family": source["family"], "present": gold["answer"]["status"] == "outlined",
                       "raw_nonempty": output["raw_nonempty"], "baseline_logit": output["baseline_logit"],
                       "candidate_logit": output["candidate_logit"]})
    assert not labels
    packet = {"split": "calibration", "manifest_sha256": MANIFEST, "provenance": prediction["provenance"], "rows": joined}
    raw = (json.dumps(packet, sort_keys=True, allow_nan=False) + "\n").encode()
    receipt = json.loads((Path(__file__).with_name("qwen-calibration-receipt.json")).read_bytes())
    assert packet["provenance"] == receipt["provenance"], "model/preprocess pin mismatch"
    exact = digest(raw) == PACKET
    foreground = [row for row in joined if row["present"]]
    baseline = sum(row["raw_nonempty"] and row["baseline_logit"] > receipt["baseline_threshold"] for row in foreground)
    candidate = sum(row["raw_nonempty"] and row["candidate_logit"] > receipt["candidate_threshold"] for row in foreground)
    print(json.dumps({"rows": len(joined), "replay_sha256": digest(raw), "exact": exact,
                      "baseline_accepted": baseline, "candidate_accepted": candidate,
                      "frozen_baseline_accepted": receipt["baseline_accepted"],
                      "frozen_candidate_accepted": receipt["candidate_accepted"]}, sort_keys=True))
    assert baseline == receipt["baseline_accepted"] and candidate == receipt["candidate_accepted"], "frozen coverage drift"


if __name__ == "__main__":
    main()

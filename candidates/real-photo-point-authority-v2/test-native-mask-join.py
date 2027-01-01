"""Codec-only proof of the protected native-mask join on #543."""
import importlib.util
import json
from pathlib import Path
import statistics

spec = importlib.util.spec_from_file_location("joiner", Path(__file__).with_name("join-photo-predictions.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
home = Path(__file__).resolve().parents[1] / "photo-gate-risk-calibration-v1"
data = home / "data"
manifest_sha = "229bcb06bdcf4a883403e36014d526648e87dc542ae4158c451133061266193d"
native_sha = "2ec7930ba847258e28f407662c8fedd83f29cdbd25718fa5beae4a1072148842"
manifest = json.loads(mod.pinned(data / "MANIFEST.json", manifest_sha))
prompts = mod.packet_rows(data, manifest["files"], "calibration/inputs.jsonl.gz")
keys = {r["id"]: r for r in mod.packet_rows(data, manifest["files"], "calibration/key.jsonl.gz")}
rows = []
for row in prompts:
    answer = keys[row["id"]]["answer"]
    runs = answer.get("runs", [])
    rows.append({"id": row["id"], "frame_sha256": row["frames"][-1], "grid_size": 48, "runs": runs,
                 "raw_nonempty": bool(runs), "baseline_logit": 1.0, "candidate_logit": 1.0})
prediction = {"input_sha256": manifest["files"]["calibration/inputs.jsonl.gz"]["sha256"],
              "rows": rows, "provenance": {field: mod.policy.digest(field.encode()) for field in
                                            ("mask", "baseline", "candidate", "preprocess")}}
joined = mod.join(home, "calibration", manifest_sha, native_sha, prediction)
positive = [r for r in joined["rows"] if r["present"]]
assert len(joined["rows"]) == 768 and len(positive) == 384
iou = statistics.mean(r["iou"] for r in positive)
f1 = statistics.mean(r["boundary_f1"] for r in positive)
assert iou > .80 and f1 > .30
try:
    rows[0]["frame_sha256"] = rows[8]["frame_sha256"]
    mod.join(home, "calibration", manifest_sha, native_sha, prediction)
except ValueError as error:
    assert "match ordered prompt" in str(error)
else:
    raise AssertionError("mismatched frame unexpectedly accepted")

print(json.dumps({"rows": len(joined["rows"]), "codec_only_iou": iou, "codec_only_f1": f1,
                  "native_manifest_sha256": native_sha}, sort_keys=True))

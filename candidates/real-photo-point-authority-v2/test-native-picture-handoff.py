"""Exercise the Native result handoff without any labels or model calls."""
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

CLI = Path(__file__).with_name("extract-native-picture.py")
spec = importlib.util.spec_from_file_location("extract", CLI)
ext = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ext)
manifest = "a" * 64
frame = {"sha256": "d" * 64, "side": 112, "size": [6, 4], "fitted_size": [112, 75],
         "offset": [0, 18], "source_anchor": [500, 500], "square_anchor": [46, 64]}


def row(name, text, stop, valid):
    return {"id": name, "image_frame": frame, "text": text, "stop": stop,
            "valid": valid, "complete_with_eos": valid and stop == "eos",
            "answer_nll": 0.1}


rows = [row("outlined", '{"status":"outlined","runs":[0,2,2302]}', "eos", True),
        row("absent", '{"status":"target_absent"}', "eos", True),
        row("ambiguity", '{"status":"ambiguous_target"}', "eos", True),
        row("truncated", '{"status":"target_absent"}', "token_cap", True),
        row("invalid", '{"status":"outlined","runs":[1,3]}', "eos", False)]
result = {"picture_stream": {"open_identity": {"grid": 48,
           "format": "rle-row-major-background-first-v1", "manifest_sha256": manifest}},
          "picture_open_rows": {"normal": rows, "none": rows}}
raw = json.dumps({"schema": "lab-native-receipt.v1", "source_revision": "declared:test",
                 "result": json.dumps(result)}).encode()
sha = hashlib.sha256(raw).hexdigest()
with TemporaryDirectory() as name:
    root = Path(name)
    (root / "receipt.json").write_bytes(raw)
    run = subprocess.run([sys.executable, str(CLI), str(root / "receipt.json"), str(root / "preds.json"),
                          "--result-sha256", sha, "--manifest-sha256", manifest],
                         capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    pack = json.loads((root / "preds.json").read_bytes())
    rr = pack["readings"]["normal"]
    assert [r["state"] for r in rr] == ["outlined","target_absent","ambiguous_target","incomplete","malformed"]
    assert rr[0]["point_px"] == [2,2]
    assert rr[0]["png_sha256"] == frame["sha256"]
    assert rr[3]["answer"] is None and rr[4]["answer"] is None
    assert pack["source_revision"] == "declared:test"


def rejects(value, reason):
    raw = json.dumps(value).encode()
    try:
        ext.extract(raw, hashlib.sha256(raw).hexdigest(), manifest)
    except ValueError as error:
        assert reason in str(error), str(error)
    else:
        raise AssertionError(reason)


bad = deepcopy(result)
bad["picture_open_rows"]["none"] = rows[:-1]
rejects(bad, "do not match")
bad = deepcopy(result)
bad["picture_open_rows"]["normal"][0]["image_frame"]["square_anchor"] = [45,64]
rejects(bad, "anchor disagrees")
bad = deepcopy(result)
bad["picture_stream"]["open_identity"]["manifest_sha256"] = "b" * 64
rejects(bad, "pack digest mismatch")
for size in (24,48,64):
    assert ext.checked_answer(json.dumps({"status":"outlined","runs":[0,size*size]}), size)
    assert ext.checked_answer(json.dumps({"status":"outlined","runs":[0,True,size*size-1]}), size) is None
assert ext.checked_answer('{"status":"target_absent","status":"outlined"}', 48) is None
print("native open-picture prediction handoff passed")

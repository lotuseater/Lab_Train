"""Exercise the risk policy CLI with synthetic reciprocal records."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

CLI = Path(__file__).with_name("photo-risk-policy.py")


def pin(value):
    return hashlib.sha256(value.encode()).hexdigest()


def packet(split):
    records = []
    for i in range(3):
        for present in (True, False):
            records.append({
                "id": f"{split}-{i}-{present}", "source": pin(f"{split}-source-{i}"),
                "creator": pin(f"{split}-creator-{i}"), "duplicate": pin(f"{split}-duplicate-{i}"),
                "family": ("animals", "buildings", "made objects")[i],
                "pair": f"{split}-{i}", "present": present, "raw_nonempty": True,
                "baseline_logit": (1 if i < 2 else -1) if present else 1,
                "candidate_logit": ([.8,.5,.5] if split == "calibration" else [.9,.6,.4])[i]
                                    if present else (.6 if i == 0 else .2),
                "iou": .6 if present else None, "boundary_f1": .4 if present else None,
            })
    return {"split": split, "manifest_sha256": pin(split), "rows": records,
            "provenance": {key: pin(key) for key in ("mask", "baseline", "candidate", "preprocess")}}


def call(*args, ok=True):
    result = subprocess.run([sys.executable, str(CLI), *(str(arg) for arg in args)],
                            capture_output=True, text=True)
    if ok:
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)
    assert result.returncode != 0, result.stdout
    return result.stderr


with TemporaryDirectory() as temp:
    root = Path(temp)
    c, t, p, curve = (root / x for x in ("cal.json", "test.json", "policy.json", "curve.json"))
    train, test = packet("calibration"), packet("test")
    c.write_text(json.dumps(train))
    t.write_text(json.dumps(test))
    fit = call("calibrate", c, p, "--curve", curve)
    sha = fit["policy_sha256"]
    assert fit["baseline_accepted"] == 2 and fit["candidate_accepted"] == 3
    # A tied score straddles the target. Select coverage above target on an equal deficit.
    assert json.loads(p.read_text())["candidate_threshold"] == -1000000001.0
    assert [r["foreground_accepted"] for r in json.loads(curve.read_text())] == [3,3,1,1,0]
    scores = call("evaluate", t, p, "--policy-sha256", sha)["results"]
    assert scores["baseline"]["all"]["background_false"] == 3
    assert scores["candidate"]["all"]["correct_masks"] == 3
    assert abs(scores["candidate"]["all"]["accepted_iou"] - .6) < 1e-9
    assert scores["baseline"]["all"]["all_foreground_iou"] == .4 or abs(
        scores["baseline"]["all"]["all_foreground_iou"] - .4) < 1e-9
    assert "frozen policy digest mismatch" in call("evaluate", t, p, "--policy-sha256", pin("wrong"), ok=False)
    assert "wrong split" in call("calibrate", t, root / "bad.json", ok=False)
    assert "FileExistsError" in call("calibrate", c, p, ok=False)
    for field in ("source", "creator", "duplicate"):
        bad = packet("test")
        for row in bad["rows"][:2]:
            row[field] = train["rows"][0][field]
        t.write_text(json.dumps(bad))
        assert f"calibration/test {field} overlap" in call("evaluate", t, p, "--policy-sha256", sha, ok=False)
    bad = packet("test")
    bad["provenance"]["candidate"] = pin("changed-model")
    t.write_text(json.dumps(bad))
    assert "model or preprocessing drift" in call("evaluate", t, p, "--policy-sha256", sha, ok=False)
    bad = packet("test")
    bad["rows"][1].update(present=True, iou=0., boundary_f1=0.)
    t.write_text(json.dumps(bad))
    assert "invalid reciprocal pair" in call("evaluate", t, p, "--policy-sha256", sha, ok=False)
    print("photo risk policy CLI passed")

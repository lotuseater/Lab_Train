"""Compare a completed direct27b output receipt with the selected 21-topic dose.

Read-only. Provide the original training-receipt.json and its sibling
training-manifest.json from the native job. Do not commit private output.
This checks delivered counters, not the authenticity of a job or model quality.
"""
import hashlib
import json
from pathlib import Path
import sys

PIN = "3f3a13f291345f53657d45ce76c2f61ff483d484a7324c4cc7464d528ae56bf9"
MASK = "b8f2a105c86be68d484e34baec78fb10b4c460ec67f98fb0b574e7c29ff72ad3"
# SHA-256 of the sorted JSON model lock, as computed by direct27b.verify_weights.
MODEL = "4c6d7cce6dbca656cdaa0063dfd8d499db5f7988812763f10c6bd9d322068890"
RELEASE = Path(__file__).resolve().parent / "release" / "manifest.json"


def check(ok, why):
    if not ok:
        raise ValueError(why)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def verify(output):
    raw = RELEASE.read_bytes()
    check(digest(raw) == PIN, "unexpected training selection")
    plan = json.loads(raw)["plan"]
    receipt = json.loads((output / "training-receipt.json").read_bytes())
    payload = (output / "training-manifest.json").read_bytes()
    check(receipt.pop("sha256") == digest(payload), "training manifest hash mismatch")
    check(receipt.pop("artifact") == dict(root="execution", path="outputs/training-manifest.json"),
          "unexpected receipt link")
    check(receipt == json.loads(payload), "receipt disagrees with the training manifest")
    check(receipt["verdict"]=="PASS" and receipt["completed_updates"]==plan["updates"],
          "training incomplete")
    identity = receipt["identity"]
    expected = dict(schema="direct27b-restart.v1", pack=PIN, model=MODEL, mask=MASK, topics=plan["topic_weights"],
                    topic_list=plan["topics"].split(","), seed=0, optimizer="native-adamw",
                    rate=2e-5, updates=plan["updates"])
    for key,value in expected.items():
        check(identity.get(key)==value, "different run setting: "+key)
    check(receipt["export"]["checkpoint"] == receipt["checkpoint"]["files"]["manifest.json"]["sha256"],
          "export and checkpoint differ")
    got = receipt["topics"]
    check(set(got)==set(plan["topic_weights"]), "missing or unexpected topic")
    total = 0
    for topic,stats in got.items():
        for actual, field in [("draws","projected_draws"),("distinct","projected_distinct"),
                              ("supervised_tokens","projected_assistant_tokens")]:
            n=stats[actual]
            check(type(n) is int and n>0 and n==plan[field][topic], f"{topic}: {actual} mismatch")
        total += stats["supervised_tokens"]
    start=receipt["resumed_at_update"]
    check(type(start) is int and 0<=start<=plan["updates"], "bad resume position")
    steps=receipt["steps"]
    check([s["step"] for s in steps]==list(range(start+1,plan["updates"]+1)),
          "missing or unordered update counters")
    if start==0:
        check(sum(s["targets"] for s in steps)==total, "update and topic target counts differ")
    return dict(completed_updates=plan["updates"], resumed_at_update=start,
                supervised_tokens=total, topics=got,
                scope="Reported topic counts match the pinned schedule. No model score or output hash verification.")


if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit("usage: python3 -IB verify_training.py NATIVE_OUTPUT_DIRECTORY")
    print(json.dumps(verify(Path(sys.argv[1])),indent=2))

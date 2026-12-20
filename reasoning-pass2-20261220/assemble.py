"""Derive a replacement for #130's supplement only. Never modify the parent release."""
from collections import Counter
import gzip
import json
from hashlib import sha256
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "reasoning-checked-20261220"
sys.path.insert(0, str(PREVIOUS))
import build as parent
from worked import normalize, prompt_hash, require
import boxes
import braids
import orders

NAME = "reasoning-pass2-20261220"
TRAIN, DEV = "train_candidate", "public_dev"


def inputs():
    report = (PREVIOUS / "REPORT.json").read_bytes()
    require(sha256(report).hexdigest() == "50aa1ca38a7882af4541aa6b995a79ec9968d5c9040fa0302826c193c13d457f",
            "wrong #130 report")
    for s in (TRAIN, DEV):
        data = gzip.decompress((PREVIOUS / "data" / (s + ".jsonl.gz")).read_bytes())
        require(parent.receipt(data) == json.loads(report)["controls"][s], "wrong #130 supplement")
        rows = list(map(json.loads, data.splitlines()))
        require(all(r["split"] == s for r in rows), "split mismatch")
        yield rows


def to_bank(r):
    prompt = r["problem"]+"\n"
    q = prompt_hash(prompt)
    family = r["family"]
    source = {"slot-orders": "orders.py", boxes.FAMILY: "boxes.py"}[family]
    return dict(id=r["id"], bank=NAME, kind=r["topic"], topic=r["topic"], family=family,
                cluster=r["group_id"], lang=r["language"], split=parent.CONTROLS[r["split"]],
                writer="program:"+family, licence="lab-generated", source=source, pack_row_id=q,
                question_sha256=q, prompt=prompt, answer=r["answer"])


def make(out, source):
    train, dev = inputs()
    drop, braid = braids.audit(train + dev)
    kept = [r for r in train if r["group_id"] not in drop and r["family"] != boxes.FAMILY]
    require(not braids.audit(kept + dev)[0], "remaining braid match")
    new_boxes = list(boxes.rows(dev))
    before, after = boxes.overlap(train, dev), boxes.overlap(new_boxes, dev)
    require(before["shift"] == after["shift"] and not after["same_or_swapped_value"], "box split or dose")
    new = new_boxes + list(orders.rows())
    controls = kept + dev + new
    held = [r for r in controls if r["split"] == DEV]
    require(held[:len(dev)] == dev, "changed legacy diagnostic")
    old = list(map(json.loads, (source / "supplement/rows-00000.jsonl").read_bytes().splitlines()))
    ids = {r["id"] for r in kept+dev}
    bank = [r for r in old if r["id"] in ids] + [to_bank(r) for r in new]
    require(len(bank) == len(controls), "lost control")
    require({r["id"]: (r["prompt"], r["answer"], r["split"]) for r in bank} ==
            {r["id"]: (r["problem"]+"\n", r["answer"], parent.CONTROLS[r["split"]]) for r in controls},
            "bad conversion")
    base = list(map(json.loads, (source / "checked/rows-00000.jsonl").read_bytes().splitlines()))
    parent.validate(base + bank)
    original, _ = parent.worked.load()
    blocked = {normalize(r["prompt"]) for r in original+old}
    require(not any(normalize(r["problem"]) in blocked for r in new), "new prompt repeats an original")
    bank.sort(key=lambda r: sha256(r["id"].encode()).digest())
    out.mkdir()
    attr = {"attribution": "Original Lab synthetic exercises. Rows inherited from #130 keep their bank and source."}
    result = parent.make_bank(NAME, bank, attr, out / "bank")
    files = {}
    for name, subset in (("train_candidate", [r for r in controls if r["split"] == TRAIN]),
                         ("orders_public_dev", [r for r in held if r["family"] == "slot-orders"])):
        raw = b"".join(map(parent.line, subset))
        (out / (name+".jsonl")).write_bytes(raw)
        files[name] = parent.receipt(raw)
    return dict(bank=result, controls=files, braid=braid, removed_braid_groups=sorted(drop),
                boxes_before=before, boxes_after=after, inherited_dev_rows=len(dev),
                family_split_counts=Counter(r["family"]+"/"+r["split"] for r in controls))


def run(out=None):
    if out is not None:
        if out.exists() or out.is_symlink():
            raise FileExistsError(out)
        out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent if out else None) as tmp:
        root = Path(tmp)
        parent.verified(root / "original")
        stage = root / "stage"
        result = make(stage, root / "original")
        require(result == json.loads((HERE / "REPORT.json").read_bytes()), "report drift")
        for stem in result["controls"]:
            payload = gzip.decompress((HERE / (stem + ".jsonl.gz")).read_bytes())
            require(payload == (stage / (stem+".jsonl")).read_bytes(), "wrong mirror: "+stem)
        if out:
            stage.rename(out)
    return result


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="New directory, including bank/ for bank_ids.py")
    print(parent.pretty(run(parser.parse_args().out)), end="")

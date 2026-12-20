"""Rebuild the specialist training bank, preserving both legacy evaluation splits."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import gzip
import json
import re
import sys
import tempfile

import evidence

HERE = Path(__file__).resolve().parent
BASE = HERE.parent/"reasoning-checked-20261220"
REVIEW = HERE.parent/"mixed-topic-27b/candidates/refined-20261220"
sys.path[:0] = [str(BASE), str(REVIEW)]
import build as previous
import bayes
import lamp_review
import worked
from worked import require

PIN = "50aa1ca38a7882af4541aa6b995a79ec9968d5c9040fa0302826c193c13d457f"
MIRRORS = ("excluded.jsonl", "edits.jsonl", "additions.jsonl", "public.jsonl")


def parent():
    raw = (BASE/"REPORT.json").read_bytes()
    require(sha256(raw).hexdigest() == PIN, "changed parent report")
    expected = json.loads(raw)
    source, credits = worked.load()
    blocked = previous.validate(source)
    bank, excluded, audit = worked.select(source)
    require(audit == expected["audit"] and previous.receipt(b"".join(map(previous.line, excluded)))
            == expected["exclusions"], "unexpected parent exclusions or audit")
    manifest = previous.make_bank(previous.CLEAN, bank, credits, None)
    require(manifest == expected["checked"], "unexpected parent selection")
    return bank, manifest, blocked


def filter_rows(bank):
    keys = {row["id"]:bayes.core_key(row["prompt"]) for row in bank if row["writer"] == bayes.WRITER}
    held = {keys[r["id"]] for r in bank if r["split"] != "train" and r["id"] in keys}
    closed = lamp_review.recodings(held)
    require(held <= closed and None not in closed, "bad state reversal")
    hits = {r["id"] for r in bank if r["split"] == "train" and keys.get(r["id"]) in closed}
    drop = {r["cluster"] for r in bank if r["id"] in hits}
    kept, log = [], []
    for row in bank:
        if row["cluster"] not in drop:
            kept.append(row)
            continue
        require(row["split"] == "train" and row["writer"] == bayes.WRITER, "unexpected sibling")
        log.append(dict(id=row["id"], source_id=row["parent_id"], cluster=row["cluster"],
                        reason="binary-recoding" if row["id"] in hits else "same-cluster"))
    remaining = {keys[r["id"]] for r in kept if r["id"] in keys and r["split"] == "train"}
    require(not remaining & closed, "repeated held calculation")
    labels = Counter(r["answer"].splitlines()[-1] for r in kept
                     if r["split"] == "train" and r["family"] == "bayes-deduction")
    return kept, log, dict(held_keys=len(held), expanded_keys=len(closed), matches=len(hits),
                           excluded_clusters=len(drop), excluded=len(log), retained_keys=len(remaining),
                           remaining_overlap=len(remaining & closed), retained_deduction_digits=labels)


VERB = re.compile(r"\bdoes not (happen|occur|take(?=s place\b))s\b")
SUFFIX = " You can take shortcuts in your thought."


def revise(r):
    if r["split"] != "train":
        return r
    p, a = r["prompt"], r["answer"]
    if r["writer"] == worked.SPATIAL:
        p = p.replace("Turn all the way around.", "Turn through half a circle (180°).")
    elif r["family"] == "fld":
        p = VERB.sub(r"does not \1", p.removesuffix(SUFFIX))
        a = VERB.sub(r"does not \1", a)
    if (p,a) == (r["prompt"],r["answer"]):
        return r
    q = worked.prompt_hash(p)
    new = dict(r, prompt=p, answer=a, revised_from=r["id"], question_sha256=q,
               id="rebalanced/"+q, revision_author="synthetic:codex-review-1220")
    if r["family"] == "fld":
        require(worked.check_fld(new) == worked.check_fld(r), "changed conclusion")
    return new


def prepare(dest):
    bank, original, blocked = parent()
    kept, log, audit = filter_rows(bank)
    edits = []
    for i, row in enumerate(kept):
        new = revise(row)
        if new is not row:
            kept[i] = new
            edits.append(dict(id=row["id"], new_id=new["id"], family=row["family"],
                              changed_answer=row["answer"] != new["answer"]))
    audit["edits"] = Counter(r["family"] for r in edits)
    audit["proof_wording"] = sum(r["changed_answer"] for r in edits)
    additions = sorted(evidence.rows(), key=lambda r:r["id"])
    require(not previous.validate(additions) & blocked, "new prompt repeats an original")
    require(all(x["split"] in ("train","dev-select") for x in additions), "unexpected split")
    previous.validate(bank + additions)
    train = [r for r in additions if r["split"] == "train"]
    public = [r for r in additions if r["split"] == "dev-select"]
    # Keep the extra checks separate. Never append them to either original development split.
    files = {"excluded.jsonl":log, "edits.jsonl":edits, "additions.jsonl":train, "public.jsonl":public}
    receipts = {}
    for name, rows in files.items():
        data = b"".join(map(previous.line, rows))
        (dest/name).write_bytes(data)
        receipts[name] = previous.receipt(data)
    previous.validate(kept + additions)
    manifest = previous.make_bank(evidence.NAME, kept+train, original["licence_evidence"], dest/"bank")
    for split in ("dev-select","dev-unseen"):
        require(manifest["split_sha256"][split] == original["split_sha256"][split], "changed "+split)
    return dict(parent_manifest=PIN, parent_rows=original["sha256"]["rows-00000.jsonl"],
                screen=audit, bank=manifest, files=receipts)


def run(out):
    require(__debug__, "do not disable input assertions")
    if out.exists() or out.is_symlink():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp)/"stage"
        stage.mkdir()
        result = prepare(stage)
        require(result == json.loads((HERE/"REPORT.json").read_bytes()), "report drift")
        for name in MIRRORS:
            require(gzip.decompress((HERE/(name+".gz")).read_bytes()) == (stage/name).read_bytes(),
                    "mirror drift: "+name)
        (stage/"REPORT.json").write_bytes((HERE/"REPORT.json").read_bytes())
        stage.rename(out)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    print(previous.pretty(run(cli.parse_args().out)), end="")

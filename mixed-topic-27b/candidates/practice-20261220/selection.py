"""Rebuild 21-topic candidates from the exact December 15 source and whole exercise groups."""
import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
from fractions import Fraction
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

import language
import programs
import sciences
import simulator

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "all-topics-20261215"
ROOT = HERE.parents[2]
SPECIALIST = ROOT / "reasoning-checked-20261220"
sys.path[:0] = [str(BASE), str(SPECIALIST)]
import build as old
from build import require, digest, dump, norm, hashtext
import worked
import bayes
import probability

PARENT = "9c1d5eda74f47f1d7180ea0ef8ca153e0b8c9f48c8e6c0c1472205710a8e378c"
CHECK = "dcf7dad0b2d61c0d895f68bf0e6d5eafe35c4df66f105e92c2bea9678c3d1f34"
WEIGHTS = "e249fa1f59ba2d1140892688fbd602a9ee4d7ffb441a9f40e510fbd0d3d3ba05"
AUTHOR = "synthetic:codex-practice-1220"
CORE = (language, sciences, simulator, programs)
# Sorted duplicate input [7, 7] reads nums[2] before checking the bound.
OMIT = {"68870fcc7410a3e0b86237af831c3ce095ddf6d1510a89aab8e301e2314bd37a": "unchecked-run-end"}


def historical_check(tmp):
    # Exactly replay the parent split rule. The historical check is never edited.
    path = tmp / "check.jsonl"
    with path.open("xb") as out:
        for r in old.supplements(tmp):
            if int(hashtext("review-v1|"+r["group_id"])[:8], 16) % 20 == 0:
                out.write((dump(dict(r, split="check"))+"\n").encode())
    return path


def unpack(tmp):
    files = sorted((BASE / "release").glob("train.jsonl.gz.part*"))
    require(len(files) == 16, "missing or extra train part")
    data = gzip.decompress(b"".join(f.read_bytes() for f in files))
    path = tmp / "parent.jsonl"
    path.write_bytes(data)
    return path


def symbolic(r):
    key = probability.core_key(r)
    if key[0] == "mt-P6" and key[2] == 2:
        family, n, q, k = key
        return family, n, q, min(k, n-k)
    if key[0] == "mt-P1":
        return key[0], Fraction(key[2], key[1])
    return key


def held_out(check):
    require(digest(check) == CHECK, "unexpected 1215 diagnostics")
    records = list(old.read(check))
    for file, pin in (("spatial", "d562a9b8193e69f5ca1bb83c330b69902e7de05c78fe70ad4e59a78d04a1e40b"),
                      ("ukrainian", "be475522d5cf4242049aecb3c5e2d3a3405af8c58ad3c6924e808c446fdb02d8")):
        records.extend(old.read(BASE / "diagnostics" / (file+".jsonl"), pin))
    questions = {norm(r["prompt"]) for r in records}
    require(len(questions) == 1570, "unexpected historical questions")
    groups = {r["group_id"] for r in records if "group_id" in r}
    other = {calc(r) for r in records if r.get("source") == "chance.py"}
    for file, pin in ((SPECIALIST / "data/public_dev.jsonl.gz",
                       "0ffe7a66deb867d0bc4d0e7cb3857707a63fcc6adb0f1da1cbd224313e42112b"),
                      (ROOT / "reasoning-pass2-20261220/orders_public_dev.jsonl.gz",
                       "78090a802393b256d17d64392ba35a51b397c3d53a85f1ad2a121d5c0c85e5c6")):
        data = gzip.decompress(file.read_bytes())
        require(sha256(data).hexdigest() == pin, "unexpected supplemental diagnostics")
        questions.update(norm(json.loads(line)["problem"]) for line in data.splitlines())
    excluded = gzip.decompress((SPECIALIST / "data/excluded.jsonl.gz").read_bytes())
    require(sha256(excluded).hexdigest() == "de272e96cee67f137e223465cb4e4f072e13e6bd3ec2fbef0df7e827ea4a0c04",
            "unexpected exclusion log")
    excluded_ids = {json.loads(line)["id"] for line in excluded.splitlines()}
    ids, keys, clusters = {}, set(), set()
    for r in worked.load()[0]:
        if r["split"] == "train" and r["id"] not in excluded_ids:
            continue
        ids[r["pack_row_id"]] = (r["split"], norm(r["prompt"]))
        questions.add(norm(r["prompt"]))
        if r["writer"] == bayes.WRITER:
            clusters.add(r["cluster"])
        if r["topic"] == "probability" and r["split"] != "train":
            keys.add(("lights", bayes.core_key(r["prompt"])) if r["writer"] == bayes.WRITER
                     else symbolic(r))
    require(len(ids) == 2867, "source identity mismatch")
    return questions, groups, other, ids, keys, clusters


def cluster(r):
    if r["source_id"].startswith("bw1-"):
        prefix, _, index = r["source_id"].replace("-train-", "-").rpartition("-")
        require(index.isdigit(), "invalid lights cluster")
        return prefix
    return r["group_id"]


def calc(r):
    if r["topic"] != "probability":
        return None
    if r["source_id"].startswith("bw1-"):
        return "lights", bayes.core_key(r["prompt"])
    if r["source"] == "chance.py":
        family = "chance-"+r["group_id"].split("/")[1]
    elif r.get("fact_group", "").startswith("P"):
        family = "mt-"+r["fact_group"]
    else:
        return None
    return symbolic(dict(r, lang=r["language"], family=family))


def screen(path, historical, omit):
    questions, groups, other, ids, keys, clusters = historical
    drop, reasons, audit = set(clusters), {}, Counter()
    for r in old.read(path, PARENT):
        key, i = calc(r), r["id"]
        reason = None
        if i in ids:
            own, prompt = ids[i]
            require(norm(r["prompt"]) == prompt, "worked prompt drift")
            reason = "excluded-130" if own == "train" else own
        elif norm(r["prompt"]) in questions or r["group_id"] in groups:
            reason = "other-public-match"
        elif key in keys:
            reason = "equivalent-specialist"
        elif key in other:
            reason = "equivalent-1215"
        elif i in omit:
            reason = omit[i]
        if key is not None:
            audit["checked"] += 1
            if key in keys:
                audit["lights-matches" if key[0] == "lights" else "other-matches"] += 1
        if reason:
            reasons[i] = reason
            drop.add(cluster(r))
    require(omit.keys() <= reasons.keys(), "unmatched exclusion")
    return drop, reasons, audit


def repair(r):
    result = language.repair(r)
    if result:
        return (*result, "agreement")
    if r["source"] == "chance.py" and r["prompt"].endswith(probability.OLD_QUESTION):
        p = r["prompt"].removesuffix(probability.OLD_QUESTION) + probability.NEW_QUESTION
        require(calc(dict(r, prompt=p)) == calc(r), "changed prior or likelihood")
        probability.verify(dict(r, lang="uk", family="chance-conditioning", prompt=p, answer=r["response"]))
        return p, r["response"], "conditioning"
    return None


def exercise_rows(modules):
    groups = defaultdict(set)
    material = []
    for mod in modules:
        for x in mod.rows():
            require(set(x) == {"topic", "group", "family", "lang", "variant", "prompt", "response"}
                    and all(isinstance(v, str) and v.strip() for v in x.values()), "invalid exercise")
            f = x["family"]
            key = "/".join(("practice-1220", mod.__name__, f, x["group"]))
            groups[f].add(key)
            material.append((mod.__name__, key, x))
    checks = set()
    for family, names in groups.items():
        require(len(names) >= 2, "need independent groups")
        checks.update(sorted(names, key=hashtext)[:max(1, len(names)//6)])
    for module, group, x in material:
        src = "/".join((group, x["variant"], x["lang"]))
        q = hashtext(norm(x["prompt"]))
        yield dict(source="practice-20261220/"+module+".py", source_id=src, author=AUTHOR,
                   group_id=group, family=x["family"], variant=x["variant"], language=x["lang"],
                   topic=x["topic"], prompt=x["prompt"], response=x["response"],
                   split="check" if group in checks else "train", question_sha256=q, id=hashtext(src+"|"+q))


def assemble(out, path, check, modules=CORE, omit=OMIT):
    out.mkdir()
    require(digest(BASE/"weights.json") == WEIGHTS, "unexpected topic weights")
    weights = json.loads((BASE/"weights.json").read_bytes())
    historical = held_out(check)
    blocked, prior_groups = historical[:2]
    drop, reasons, audit = screen(path, historical, omit)
    seen, ids, side = set(blocked), set(), {}
    counts, groups, languages = defaultdict(Counter), defaultdict(set), Counter()
    removed, edits = Counter(), Counter()
    def emit(row, raw=None):
        key, group, split, topic = norm(row["prompt"]), row["group_id"], row["split"], row["topic"]
        require(key and key not in seen and row["id"] not in ids, "repeated prompt or ID: "+row["id"])
        require(group not in prior_groups and side.setdefault(group, split) == split, "group crosses split")
        require(split in ("train", "check") and topic in weights and row["language"] in ("en", "uk"),
                "invalid topic, language or split")
        require(row["response"].strip() and row["author"].isascii() and row["author"].strip(),
                "invalid answer or source")
        if raw is None:
            require(not re.search(r"<\|im_(?:start|end)\|>", row["prompt"]+row["response"]), "chat delimiter")
        ids.add(row["id"])
        seen.add(key)
        counts[split][topic] += 1
        payload = raw if raw is not None else (dump(row)+"\n").encode()
        streams[split].write(payload)
        return payload

    with (out/"train.jsonl").open("xb") as train, (out/"check.jsonl").open("xb") as dev, \
         (out/"additions.jsonl").open("xb") as additions, (out/"changes.jsonl").open("xb") as changes:
        streams = {"train": train, "check": dev}
        with path.open("rb") as source:
            for raw in source:
                r = json.loads(raw)
                require(r["split"] == "train", "unexpected source split")
                if cluster(r) in drop:
                    why = reasons.get(r["id"], "group-sibling")
                    removed[why] += 1
                    record = dict(id=r["id"], group=cluster(r), action="exclude", reason=why)
                    changes.write((dump(record)+"\n").encode())
                    continue
                revision = repair(r)
                if revision:
                    p, a, reason = revision
                    q = hashtext(norm(p))
                    new_id = hashtext("revision-1220|"+r["id"]+"|"+q)
                    fixed = dict(r, prompt=p, response=a, id=new_id, parent_id=r["id"],
                                 parent_question_sha256=r["question_sha256"], question_sha256=q,
                                 revision_author=AUTHOR)
                    edits[reason] += 1
                    emit(fixed)
                    changes.write((dump(dict(id=r["id"], action="revise", reason=reason, new_id=new_id))+"\n").encode())
                else:
                    emit(r, raw)
        for r in sorted(exercise_rows(modules), key=lambda r: r["id"]):
            if r["split"] == "train":
                additions.write(emit(r))
            else:
                emit(r)
            groups[r["family"]+"/"+r["split"]].add(r["group_id"])
            languages[r["split"]+"/"+r["language"]] += 1
    require(set(counts["train"]) == weights.keys(), "lost a topic")
    require(sum(counts["train"].values()) >= 100000, "below historical floor")
    shutil.copyfile(BASE/"weights.json", out/"weights.json")
    return dict(status="candidate", parent_train=PARENT, parent_check=CHECK, excluded=removed,
                edited=edits, probability=audit, added_languages=languages, topic_rows=counts,
                groups={k:len(v) for k,v in groups.items()}, rows={k:sum(v.values()) for k,v in counts.items()},
                sha256={p.name:digest(p) for p in out.iterdir()})


def verify_mirrors(out, report):
    require(report == json.loads((HERE/"CORE.json").read_bytes()), "selection drift")
    for file in ("changes.jsonl", "check.jsonl", "additions.jsonl"):
        expected = gzip.decompress((HERE/(file+".gz")).read_bytes())
        require((out/file).read_bytes() == expected, "mirror mismatch: "+file)


def run(dest, train=None, check=None):
    require(__debug__, "parent replay needs Python assertions")
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(dest)
    dest.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        tmp = Path(temp)
        stage = tmp / "stage"
        report = assemble(stage, train or unpack(tmp), check or historical_check(tmp))
        verify_mirrors(stage, report)
        (stage/"selection.json").write_bytes((HERE/"CORE.json").read_bytes())
        stage.rename(dest)
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path, help="New output directory")
    cli.add_argument("--train", type=Path, help="Optional verified 1215 training JSONL")
    cli.add_argument("--check", type=Path, help="Optional verified 1215 check JSONL")
    args = cli.parse_args()
    print(json.dumps(run(args.out, args.train, args.check), indent=2, sort_keys=True))

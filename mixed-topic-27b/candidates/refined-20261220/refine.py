"""Rebuild the reasoning revision of the 21-topic selection from pinned inputs."""
import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import tempfile

import conditional
import inventory
import lamp_review as lamps
import quantifiers
import statements

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "practice-20261220"
sys.path.insert(0, str(OLD))
import complete as previous
import selection as core
from selection import require, hashtext, digest, dump, norm
import test_reason as legacy

PIN = "0c6717837edc757978454c98a3fa53e8029df6060786d6ab11d8375f8c5408da"
AUTHOR = "synthetic:codex-refined-1220"
LOCK = {"values": "0e8b53cd5617e4591a909678fbdf1128ad7001d9f68131bacd3cd66ab05f78f2",
        "politics": "b3d5ef412ae5401e83ac13380c2e6e08277640e68595482ee4f359c756ad5e98"}
MIRRORS = ("delta-train.jsonl", "delta-check.jsonl", "edits.jsonl")


def verify_parent(source, manifest, pin):
    require(digest(manifest) == pin, "wrong parent manifest")
    base = json.loads(manifest.read_bytes())
    for name, checksum in base["sha256"].items():
        require(digest(source/name) == checksum, "wrong input: "+name)
    return base


def protected(row):
    return row["topic"] in LOCK or row["source"] == "values-10x"


def check_lock(stage):
    state = {topic:sha256() for topic in LOCK}
    for split in ("train", "check"):
        with (stage/(split+".jsonl")).open("rb") as stream:
            for raw in stream:
                r = json.loads(raw)
                if protected(r):
                    require(split == "train" and r["topic"] in LOCK and r["source"] == "values-10x",
                            "protected row moved")
                    state[r["topic"]].update(raw)
    actual = {k:v.hexdigest() for k,v in state.items()}
    require(actual == LOCK, "protected bytes changed")
    return actual


def review_lights(path, history):
    held = {x[1] for x in history[4] if x[0] == "lights"}
    closed = lamps.recodings(held)
    require(held <= closed and None not in closed, "invalid binary recoding")
    sizes = {len(x) for x in held}
    audit = Counter(held_keys=len(held), recoded_keys=len(closed))
    drop, reasons = set(), {}
    for r in core.old.read(path):
        text = r["prompt"]
        if r["source_id"].startswith("bw1-"):
            family = "bw1"
            key = core.bayes.core_key(text)
            p = legacy.bw1(text.splitlines()[0])
            expected = str(int(8*p + lamps.F(1, 2)))
            require("Round exact ties up" in text, "wrong bw1 rounding")
        elif r["source_id"].startswith("reason-") and any(s in text for s in lamps.INTRO):
            family = "lamp"
            spec = lamps.parse(text)
            p, nodes, _ = lamps.solve(spec)
            key = lamps.key(spec, nodes) if len(nodes) in sizes else None
            uk = r["language"] == "uk"
            expected, mode = lamps.response(p, text, uk)
            # The historical test expects a digit even where #133 fixed the inflection.
            old = text.split(lamps.INTRO[int(uk)])[1].replace("в одному випадку з ", "у 1 випадках з ")
            require(legacy.solve(r, old.split(". "), uk) == expected, "independent lamp check")
            audit["lamp-"+mode] += 1
            if mode == "round" and (8*p).denominator == 2:
                audit["ties-to-even"] += 1
        else:
            continue
        require(r["response"] == expected, "invalid lamp answer: "+r["id"])
        audit[family] += 1
        if key in closed:
            drop.add(core.cluster(r))
            reasons[r["id"]] = family + ("-same-graph" if key in held else "-state-reversal")
    return drop, reasons, audit


def additions(modules):
    rows = list(core.exercise_rows(modules))
    # Keep one sixth of each preset stratum, including both zero-denominator cases.
    presets = defaultdict(set)
    for r in rows:
        if r["family"] == "preset-outcomes":
            i = int(r["group_id"].split("-")[-1])
            presets[i//12].add(r["group_id"])
    checks = {g for groups in presets.values() for g in sorted(groups, key=hashtext)[:len(groups)//6]}
    for r in rows:
        if r["family"] == "preset-outcomes":
            r["split"] = "check" if r["group_id"] in checks else "train"
        r["author"] = AUTHOR
        r["source"] = r["source"].replace("practice-", "refined-", 1)
        for k in ("source_id", "group_id"):
            r[k] = r[k].replace("practice-", "refined-", 1)
        r["id"] = hashtext(r["source_id"]+"|"+r["question_sha256"])
    return sorted(rows, key=lambda x:x["id"])


def revised(row, prompt, answer):
    require(not protected(row) and row["split"] == "train", "forbidden revision")
    require((prompt, answer) != (row["prompt"], row["response"]), "empty revision")
    q = hashtext(norm(prompt))
    rid = hashtext("|".join(("refined-1220", row["id"], q, hashtext(answer))))
    # Keep parent_id and parent_question_sha256 from the historical pack, if present.
    return dict(row, prompt=prompt, response=answer, question_sha256=q, id=rid,
                revised_from=row["id"], revision_author=AUTHOR)


def assemble(stage, source, check, manifest, pin, modules, editors, review=None):
    base = verify_parent(source, manifest, pin)
    history = core.held_out(check)
    blocked, past = history[:2]
    removed, edits, added = Counter(), Counter(), Counter()
    sides, seen, ids, old_text, new_text = {}, set(blocked), set(), set(), set()
    counts, groups = defaultdict(Counter), defaultdict(set)
    weights = json.loads((source/"weights.json").read_bytes())
    drop, reasons, audit = review(source/"train.jsonl", history) if review else (set(), {}, {})
    fresh = additions(modules)
    stage.mkdir()
    shutil.copyfile(source/"weights.json", stage/"weights.json")
    shutil.copyfile(source/"changes.jsonl", stage/"changes.jsonl")

    def register(row, split, changed, q):
        i, g = row["id"], row["group_id"]
        require(q and q not in seen and i not in ids, "duplicate or held prompt or ID: "+i)
        require(g not in past and row["split"] == split and sides.setdefault(g, split) == split,
                "invalid split or group")
        require(row["language"] in ("uk", "en") and row["topic"] in weights, "invalid topic or language")
        if changed:
            require(not protected(row) and row["response"].strip() and row["question_sha256"] == hashtext(q),
                    "invalid new or revised row")
            require(all(d not in row[k] for d in ("<|im_start|>", "<|im_end|>") for k in ("prompt","response")),
                    "chat delimiter")
        ids.add(i)
        seen.add(q)
        counts[split][row["topic"]] += 1

    with (stage/"edits.jsonl").open("xb") as log:
        for split in ("train", "check"):
            name = split+".jsonl"
            with (stage/name).open("xb") as out, (source/name).open("rb") as parent:
                for raw in parent:
                    row = json.loads(raw)
                    key = norm(row["prompt"])
                    old_text.add(key)
                    if split == "train" and not protected(row):
                        group = core.cluster(row)
                        if group in drop:
                            why = reasons.get(row["id"], "cluster-sibling")
                            removed[why] += 1
                            log.write(line(dict(id=row["id"], group=group, action="exclude", reason=why)))
                            continue
                        editor = editors.get(row["topic"])
                        change = editor(row) if editor else None
                        if change:
                            prompt, answer, why = change
                            fixed = revised(row, prompt, answer)
                            new_key = norm(prompt)
                            if new_key != key:
                                new_text.add(new_key)
                            edits[why] += 1
                            log.write(line(dict(id=row["id"], new_id=fixed["id"], action="revise", reason=why)))
                            register(fixed, split, True, new_key)
                            out.write(line(fixed))
                            continue
                    register(row, split, False, key)
                    out.write(raw)
                with (stage/("delta-"+name)).open("xb") as delta:
                    for row in fresh:
                        if row["split"] != split:
                            continue
                        key = norm(row["prompt"])
                        register(row, split, True, key)
                        new_text.add(key)
                        out.write(line(row))
                        delta.write(line(row))
                        added[split+"/"+row["language"]] += 1
                        groups[row["family"]+"/"+split].add(row["group_id"])
    with (stage/"changes.jsonl").open("ab") as history_log:
        history_log.write((stage/"edits.jsonl").read_bytes())
    require(not old_text & new_text, "reintroduced a parent prompt")
    require(counts["train"].keys() == weights.keys(), "lost a topic")
    require(sum(removed.values()) >= len(reasons), "missed a flagged training row")
    return dict(status="candidate", parent_manifest=pin, parent_train=base["sha256"]["train.jsonl"],
                lamp_audit=audit, excluded=removed, revised=edits, protected_sha256=check_lock(stage),
                added_languages=added, groups={k:len(v) for k,v in groups.items()}, topic_rows=counts,
                rows={k:sum(v.values()) for k,v in counts.items()},
                sha256={p.name:digest(p) for p in stage.iterdir()})


def line(row):
    return (dump(row)+"\n").encode()


def logic(row):
    return inventory.repair(row) or statements.repair(row)


def build(stage, source, check):
    return assemble(stage, source, check, OLD/"COMPLETE.json", PIN, (conditional, quantifiers),
                    {"logic":logic, "probability":statements.repair}, review_lights)


def export(out, source, check, builder, parent, report_file):
    require(__debug__, "run without -O")
    if out.exists() or out.is_symlink():
        raise FileExistsError(out)
    out.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        tmp = Path(tmp)
        check = check or core.historical_check(tmp)
        if source is None:
            source = tmp/"parent"
            parent(source, check=check)
        stage = tmp/"output"
        report = builder(stage, source, check)
        require(report == json.loads(report_file.read_bytes()), "report drift")
        for name in MIRRORS:
            mirror = report_file.parent / (name+".gz")
            require(gzip.decompress(mirror.read_bytes()) == (stage/name).read_bytes(), "mirror drift: "+name)
        shutil.copyfile(report_file, stage/"selection.json")
        stage.rename(out)
    return report


def run(out, source=None, check=None):
    return export(out, source, check, build, previous.run, HERE/"REFINED.json")


def cli(run, description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("out", type=Path, help="New destination directory")
    parser.add_argument("--source", type=Path, help="Optional verified immediate parent export")
    parser.add_argument("--check", type=Path, help="Optional verified original December 15 check.jsonl")
    args = parser.parse_args()
    print(json.dumps(run(args.out, args.source, args.check), indent=2, sort_keys=True))


if __name__ == "__main__":
    cli(run, __doc__)

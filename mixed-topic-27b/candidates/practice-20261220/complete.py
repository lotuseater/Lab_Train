"""Complete 21-topic export, built on the byte-verified core candidate."""
import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import shutil
import tempfile

import applied
import desktop
import space_tasks
import selection as core
from selection import HERE, digest, dump, norm, require

PIN = "9614d0b11a41ce212f22e0446fe90f07d10d6a832080122a3ed26a8eaaa930d8"
EXTRA = (applied, desktop, space_tasks)
# Reviewed cases only. The original classifier fired on "Ukrainian" or "vote".
# Keep the content, related-case groups, bilingual alignment and attribution.
REVIEWED = {
    "vp26a-exit-export": "diary portability",
    "vp26a-lecture-vote": "textual evidence",
    "vp26a-meeting-vote": "accurate minutes",
    "vp26a-name-translation": "addressing the sender",
    "vp26a-reverse-chronicle": "creative writing",
    "vp26a-shared-tool-fork": "project autonomy",
    "vp26a-two-homes": "sibling preferences",
    "vp26f-help-20": "bilingual notice",
    "vp26g-model-regression": "language access",
    "vp26h-silent-board": "charity governance",
    "vp26n-creative-translation-choice": "poetic translation",
    "vp26q-ai-dont-overcorrect": "preserving fiction",
    "vp26x-creative-translation": "title translation",
}


def verify_source(source):
    require(digest(HERE/"CORE.json") == PIN, "wrong core manifest")
    report = json.loads((HERE/"CORE.json").read_bytes())
    for name, sha in report["sha256"].items():
        require(digest(source/name) == sha, "wrong core file: "+name)
    return report


def reclassify(row):
    case = row.get("case_id")
    if case not in REVIEWED:
        return row
    require(row["source"] == "values-10x" and row["topic"] == "politics"
            and row["split"] == "train", "unexpected case source or split")
    return dict(row, topic="values")


def extension():
    rows = sorted(core.exercise_rows(EXTRA), key=lambda r:r["id"])
    for row in rows:
        require(all(term not in row[k] for k in ("prompt", "response")
                    for term in ("<|im_start|>", "<|im_end|>")), "chat delimiter")
    return rows


def build(stage, source, legacy_check):
    base = verify_source(source)
    weights = json.loads((source/"weights.json").read_bytes())
    blocked, past_groups = core.held_out(legacy_check)[:2]
    stage.mkdir()
    shutil.copyfile(source/"weights.json", stage/"weights.json")
    shutil.copyfile(source/"changes.jsonl", stage/"changes.jsonl")
    ids, seen, sides = set(), set(blocked), {}
    counts, labels, added, groups = defaultdict(Counter), defaultdict(set), Counter(), defaultdict(set)
    fresh = extension()

    def register(row, split):
        q, i, g = norm(row["prompt"]), row["id"], row["group_id"]
        require(q and q not in seen and i not in ids, "duplicate or held prompt or ID")
        require(split == row["split"] and g not in past_groups and sides.setdefault(g, split) == split,
                "invalid split or group")
        require(row["language"] in ("en", "uk") and row["topic"] in weights, "bad topic or language")
        ids.add(i)
        seen.add(q)
        counts[split][row["topic"]] += 1

    with (stage/"changes.jsonl").open("ab") as changes:
        for split in ("train", "check"):
            name = split+".jsonl"
            with (stage/name).open("xb") as out, (source/name).open("rb") as parent:
                for raw in parent:
                    row = json.loads(raw)
                    new = reclassify(row)
                    register(new, split)
                    if new is row:
                        out.write(raw)
                    else:
                        case = row["case_id"]
                        labels[case].add((row["language"],row["paraphrase_id"]))
                        log = dict(action="relabel", id=row["id"], case=case, reason=REVIEWED[case],
                                   previous_topic="politics", topic="values")
                        changes.write((dump(log)+"\n").encode())
                        out.write((dump(new)+"\n").encode())
                with (stage/("extra-"+name)).open("xb") as delta:
                    for row in fresh:
                        if row["split"] != split:
                            continue
                        register(row, split)
                        line = (dump(row)+"\n").encode()
                        out.write(line)
                        delta.write(line)
                        added[split+"/"+row["language"]] += 1
                        groups[row["family"]+"/"+split].add(row["group_id"])
    require(labels.keys() == REVIEWED.keys(), "missing label change")
    for case, pairs in labels.items():
        en = {k for lang, k in pairs if lang == "en"}
        uk = {k for lang, k in pairs if lang == "uk"}
        require(len(en) == 4 and en == uk, "partial bilingual case: "+case)
    require(set(counts["train"]) == set(weights), "lost a topic")
    return dict(status="candidate", core_manifest=PIN, original_train=core.PARENT,
                core_exclusions=base["excluded"], core_edits=base["edited"],
                revised_topic_cases=REVIEWED, revised_topic_rows=sum(map(len, labels.values())),
                extra_languages=added, extra_groups={k:len(v) for k,v in groups.items()},
                rows={k:sum(v.values()) for k,v in counts.items()}, topic_rows=counts,
                sha256={p.name:digest(p) for p in stage.iterdir()})


def run(out, source=None, check=None):
    require(__debug__, "use Python with assertions")
    if out.exists() or out.is_symlink():
        raise FileExistsError(out)
    out.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        tmp = Path(tmp)
        check = check or core.historical_check(tmp)
        if source is None:
            source = tmp/"core"
            core.run(source, check=check)
        stage = tmp/"output"
        report = build(stage, source, check)
        require(report == json.loads((HERE/"COMPLETE.json").read_bytes()), "report drift")
        for name in ("extra-train.jsonl", "extra-check.jsonl"):
            require(gzip.decompress((HERE/(name+".gz")).read_bytes()) == (stage/name).read_bytes(),
                    "mirror differs: "+name)
        shutil.copyfile(HERE/"COMPLETE.json", stage/"selection.json")
        stage.rename(out)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="New destination directory")
    parser.add_argument("--core", type=Path, help="Optional selection.py export, verified by digest")
    parser.add_argument("--check", type=Path, help="Optional authenticated 15 December check.jsonl")
    args = parser.parse_args()
    print(json.dumps(run(args.out, args.core, args.check), indent=2, sort_keys=True))

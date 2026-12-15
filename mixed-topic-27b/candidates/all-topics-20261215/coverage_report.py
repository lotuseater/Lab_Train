"""Project actual training draws down to source and family. Never launches a model."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from hashlib import sha256
from pathlib import Path
import argparse, json, sys, tempfile

HERE = Path(__file__).resolve().parent


def category(row):
    source, group = row["source"], row["group_id"].partition(":")[2]
    if source == "science.py" or source == "chance.py":
        return group.split("/")[1]
    if source == "pc.py":
        return group.rsplit("-",1)[0]
    if source == "flight.py":
        return group.rsplit("-",2)[0]
    if source == "skills.py":
        return "/".join(group.split("/")[1:3])
    if source == "concise.py":
        return group
    if source == "values-10x":
        return row["subtopic"]
    if source == "cpp-contract":
        return group.rsplit("-",1)[0]
    if source == "uk-authored":
        return "uk-authored"
    if "fact_group" in row:
        return "symbolic-" + row["fact_group"]
    if "reason-mix" in source:
        return row["source_id"].split("-")[0]
    return source


def audit(root, reader, pack, plan):
    ids, counts = {}, defaultdict(Counter)
    for line in (root / "train.jsonl").open(encoding="utf8"):
        row = json.loads(line)
        key = row["topic"], row["source"], category(row)
        ids[row["id"]] = (key,row["language"])
        counts[key]["available"] += 1
    index = {k:v[0][0] for k,v in ids.items()}
    ordered = sha256()
    seq = reader.RecordRows(pack.split("train"), index, plan["topics"].split(","),
                            plan["topic_weights"],seed=plan["seed"],count=2*plan["updates"])
    for logical_row in seq.rows:
        for ref in logical_row:
            key, lang = ids[ref.id]
            ordered.update((ref.id+"\n").encode())
            counts[key]["draws"] += 1
            counts[key]["draws_"+lang] += 1
            counts[key]["targets"] += ref.targets
    if ordered.hexdigest() != plan["ordered_draws_sha256"]:
        raise ValueError("sampler drift")
    for field, expected in [("draws","projected_draws"), ("targets","projected_assistant_tokens")]:
        totals = Counter()
        for (topic,_,_), metrics in counts.items():
            totals[topic] += metrics[field]
        if totals != plan[expected]:
            raise ValueError("topic accounting mismatch")
    print("topic\tsource\tfamily\tavailable\tdraws\tdraws_en\tdraws_uk\ttargets")
    for key, metrics in sorted(counts.items()):
        print(*key,*(metrics[k] for k in ("available","draws","draws_en","draws_uk","targets")),sep="\t")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    lab = args.lab.resolve()
    sys.path[:0] = [str(HERE),str(lab/"tools/ft-format/python"),
                    str(lab/"tools/lab-jobs/blocks/kinds/direct27b/code")]
    import handoff, pack_input, ftpack
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        with redirect_stdout(sys.stderr):
            doc = handoff.verify(lab, HERE/"release", root, args.sha256)
        audit(root,pack_input,ftpack.Pack(str(root/"packed")),doc["plan"])


if __name__ == "__main__":
    main()

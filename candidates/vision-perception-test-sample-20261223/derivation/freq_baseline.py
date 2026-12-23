# Adds freq_answer_id to each mc_question row: the option most often right for the same question text across the
# Perception Test validation split, the sample's own 60 videos left out (the benchmark's warning baseline).
import collections, json, sys, zipfile
ann = json.loads(zipfile.ZipFile(sys.argv[1]).read("all_valid.json"))   # valid_annotations.zip
rows = [json.loads(l) for l in open(sys.argv[2])]                        # rows.jsonl, rewritten in place
chosen = {r["video"] for r in rows}
cnt = collections.defaultdict(collections.Counter)
for v, a in ann.items():
    if v in chosen: continue
    for q in a.get("mc_question", []): cnt[q["question"]][q["options"][q["answer_id"]]] += 1
for r in rows:
    if r["task"] == "mc_question":
        c = cnt[r["question"]]
        r["freq_answer_id"] = max(range(3), key=lambda i: (c[r["options"][i]], -i))
with open(sys.argv[2], "w") as f:
    for r in rows: f.write(json.dumps(r) + "\n")

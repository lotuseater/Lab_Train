"""The glue-net panel (seed 20261209, the PANEL_SEED of every reasoning row) as data, so native C++ readers and
specialists use the same 2592 items without importing panel.py. Each line: id, subject, cell, prompt, answer, and the
gold problem in slot notation (formal.serialize). Built from probabilistic-learning-lab's glue-net code at the revision
given on the command line; the README records which.

    python build.py LAB_TREE OUT_DIR
"""
import gzip
import json
import sys
from pathlib import Path

PANEL_SEED = 20261209


def main():
    lab, out = Path(sys.argv[1]), Path(sys.argv[2])
    sys.path.insert(0, str(lab / "tools/lab-jobs/kinds/glue-net/code"))
    import formal
    import panel
    rows = []
    for it in panel.items(seed=PANEL_SEED):
        w = it["world"]
        statements = [(s, dict(f)) for s, f in w["statements"]]
        question = (w["question"][0], dict(w["question"][1]))
        rows.append({"id": it["id"], "subject": it["subject"], "cell": it["cell"], "prompt": it["prompt"],
                     "answer": str(it["answer"]), "formal": formal.serialize(statements, question)})
    out.mkdir(parents=True, exist_ok=True)
    with gzip.GzipFile(out / "panel.jsonl.gz", "wb", mtime=0) as f:
        f.write("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows).encode())
    print(f"{len(rows)} items")


if __name__ == "__main__":
    main()

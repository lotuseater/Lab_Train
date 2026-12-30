"""Construct a label-token-matched concise replay slot manifest."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def make(layout, excluded):
    candidates = {"rare": [], "control": []}
    for r in layout:
        if r["id"] in excluded or not r.get("answer") or r["answer"] != r["full_answer"] or r["prompt"] != r["full_prompt"]:
            continue
        topic = r["topic"]
        side = ("rare" if topic == "concise" else "control"
                if topic in ("analysis", "planning", "recall", "english-evidence", "ukrainian") else None)
        if side:
            candidates[side].append(r)
    def ordering(r):
        return hashlib.sha256(f'11566/rare/{r["id"]}'.encode()).digest()
    pools = defaultdict(list)
    for row in sorted(candidates["control"], key=ordering):
        pools[row["lang"], row["answer"]].append(row)
    used = set()
    matched = defaultdict(list)
    # Alternate language target so one bilingual family can never count twice.
    for i in range(40):
        lang = ("en", "uk")[i % 2]
        for treatment in sorted(candidates["rare"], key=ordering):
            if treatment["group"] in used or treatment["lang"] != lang:
                continue
            control = next((c for c in pools[lang, treatment["answer"]]
                            if c["group"] not in used and c["group"] != treatment["group"]), None)
            if control is None:
                continue
            used.update((treatment["group"], control["group"]))
            matched[lang].append({"control": control, "treatment": treatment})
            break
        else:
            raise ValueError(f"unable to match pair {i} for {lang}")
    return [pair for en, uk in zip(matched["en"], matched["uk"], strict=True) for pair in (en, uk)]


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("layout", type=Path)
    cli.add_argument("exclusions", type=Path)
    args = cli.parse_args()
    excluded = {json.loads(line)["id"] for line in args.exclusions.read_bytes().splitlines()}
    with args.layout.open() as stream:
        pairs = make(map(json.loads, stream), excluded)
    assert len({p[k]["group"] for p in pairs for k in ("control", "treatment")}) == 80
    report = {
        "source": "topics21/e1f581b6414609e22545a4e96d912ccf56dbbcd826d7aee1de07bc2e4c775f24",
        "tokenizer_sha256": "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42",
        "cap": 512, "layout_sha256": digest(args.layout), "exclusions_sha256": digest(args.exclusions),
        "language_pairs": Counter(p["control"]["lang"] for p in pairs),
        "answer_tokens_each": sum(p["control"]["answer"] for p in pairs),
        "prompt_tokens": {k: sum(p[k]["prompt"] for p in pairs) for k in ("control", "treatment")},
        "slots": [dict(attempt=i * 5, replay_slot=0, **pair) for i, pair in enumerate(pairs)],
    }
    assert all(p["control"]["answer"] == p["treatment"]["answer"]
               and p["control"]["lang"] == p["treatment"]["lang"] for p in pairs)
    print(json.dumps(report, indent=2, sort_keys=True))

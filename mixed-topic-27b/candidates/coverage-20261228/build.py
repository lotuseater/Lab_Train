"""Build the bilingual CE coverage extension with separate held prompts and keys."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path

from graph import CELL, LANGS, closure, generate, oracle, parse


HERE = Path(__file__).resolve().parent
TASKS = {
    "evidence": ("Explain what the observation supports and what it cannot settle. Suggest one informative follow-up.",
                 "Поясніть, який висновок підтримує спостереження і чого воно не встановлює. Запропонуйте одну доречну перевірку."),
    "tradeoff": ("Explain the trade-off and how someone could choose in this situation.",
                 "Поясніть, що дає кожен варіант і як у цій ситуації зробити вибір."),
    "editorial": ("Give a short editorial note describing the issue and a specific revision.",
                  "Дайте коротку редакторську пораду. Назвіть проблему й запропонуйте конкретну правку."),
    "sequence": ("Outline a short demonstration and explain why the order or setup matters.",
                 "Запропонуйте коротку демонстрацію й поясніть, чому важливі послідовність або умови."),
    "coordination": ("Write a short suggestion that respects both needs and works with the resources described.",
                     "Коротко запропонуйте рішення, яке враховує обидві потреби й використовує описані ресурси."),
    "plain": ("Give a brief explanation for the newcomer, using the stated example.",
              "Коротко поясніть це новачкові, використавши наведений приклад."),
}


def prose(split):
    seen = set()
    path = HERE / f"prose-{split}.tsv"
    for line in path.read_text().splitlines():
        family, case, en, uk, en_gold, uk_gold = line.split("|")
        if case in seen:
            raise ValueError(f"duplicate case: {case}")
        seen.add(case)
        group = f"coverage-prose-{split}-{case}"
        for i, (lang, text, gold) in enumerate(zip(LANGS, (en, uk), (en_gold, uk_gold), strict=True)):
            ident = f"{group}-{lang}"
            query = text if split == "train" else text + "\n\n" + TASKS[family][i]
            key = {"id": ident, "group_id": group, "family": family, "language": lang}
            if split == "held":
                key["criteria"] = gold.split("; ")
                if len(key["criteria"]) != 3:
                    raise ValueError(f"expected three prose criteria for {ident}")
            yield {"id": ident, "prompt": query}, gold, key


def write(path, rows):
    with path.open("wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", filename="", mtime=0) as stream:
        for row in rows:
            stream.write((json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n").encode())


def normalize(text):
    return " ".join(text.casefold().split())


def graph_audit(rows):
    counts, groups, equivalence = Counter(), defaultdict(dict), defaultdict(Counter)
    for row, key in rows:
        facts, rules, query, lang = parse(row["prompt"])
        checked = oracle(facts, rules, query)
        depths, _ = closure(facts, rules)
        wanted = query if checked == "true" else "-" + query
        if checked != key["verdict"] or depths.get(wanted) != key["depth"] or lang != key["language"]:
            raise ValueError("rendered graph disagrees with sidecar")
        cell = tuple(key["cell"])
        grp = key["group_id"]
        world = groups[grp, lang]
        if cell in world:
            raise ValueError("duplicate graph cell")
        world[cell] = (facts, rules, query, checked)
        counts.update({"rows": 1, checked: 1})
        counts[f"depth/{key['depth']}"] += 1
        if checked != "unknown":
            [joined] = [premises for premises, result in rules
                        if len(premises) > 1 and result in depths and result.lstrip("-") != query]
            for arm in joined:
                weakened = [(premises, result) for premises, result in rules if result != arm]
                if oracle(facts, weakened, query) != "unknown":
                    raise ValueError("a reachable join arm is dispensable")
            counts["essential_arm_removals"] += len(joined)
        unary, _ = closure(facts, [(premises[:1], result) for premises, result in rules])
        unary_label = ("true" if query in unary else "false" if "-" + query in unary else "unknown")
        counts["unary_correct"] += unary_label == checked
        # Grant the shortcut the entire fixed world/locale and the observed starting facts.
        equivalence[grp, lang, facts][checked] += 1
    counts["fixed_evidence_ceiling"] = sum(max(cell.values()) for cell in equivalence.values())
    counts["worlds"] = len({grp for grp, _ in groups})
    counts["unary_complete_worlds"] = 0
    for (grp, lang), grid in groups.items():
        if set(grid) != set(CELL):
            raise ValueError("incomplete graph world")
        if lang == "en" and grid != groups[grp, "uk"]:
            raise ValueError("translations differ structurally")
        for branch, guard, swap, sign in CELL:
            facts, rules, query, _ = grid[branch, guard, swap, sign]
            _, swapped_rules, swapped_query, flipped = grid[branch, guard, 1-swap, sign]
            if not all(a[0][0] == b[0][0] and a[1] == b[1] for a, b in zip(rules, swapped_rules, strict=True)):
                raise ValueError("binding edit changed first-antecedent graph")
            if swapped_query != query or (grid[branch, guard, swap, sign][-1] == "unknown") == (flipped == "unknown"):
                raise ValueError("binding edit did not change entailment")
        if all(oracle(f, [(p[:1], r) for p, r in rules], q) == result
               for f, rules, q, result in grid.values()):
            counts["unary_complete_worlds"] += lang == "en"
    return counts


def build(out):
    banks = defaultdict(list)
    reports = {}
    all_prompts = set()
    graphs = defaultdict(list)
    for split, prompt, response, key in generate():
        graphs[split].append((prompt, response, key))
    for topic in ("graph", "prose"):
        for split in ("train", "held"):
            rows = graphs[split] if topic == "graph" else list(prose(split))
            for prompt, answer, key in rows:
                text = normalize(prompt["prompt"])
                if text in all_prompts:
                    raise ValueError("duplicate prompt")
                all_prompts.add(text)
                if split == "train":
                    banks[f"{topic}-train"].append({**prompt, "response": answer, "topic": f"coverage-{topic}",
                                                    "group_id": key["group_id"], "language": key["language"],
                                                    "source_family": key["family"]})
                else:
                    banks[f"{topic}-held-input"].append(prompt)
                    banks[f"{topic}-held-key"].append(key)
            reports[f"{topic}/{split}"] = (graph_audit([(p, k) for p, _, k in rows]) if topic == "graph" else {
                "rows": len(rows), "worlds": len({k["group_id"] for _, _, k in rows}),
                "families": Counter(k["family"] for _, _, k in rows),
            })
    out.mkdir(parents=True, exist_ok=True)
    outputs = {}
    for name, rows in sorted(banks.items()):
        path = out / f"{name}.jsonl.gz"
        write(path, rows)
        outputs[path.name] = {"rows": len(rows), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    inputs = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in
              (HERE/"graph.py", HERE/"build.py", HERE/"prose-train.tsv", HERE/"prose-held.tsv")}
    manifest = {"id": "bilingual-coverage-20261228", "license": "CC0-1.0", "reports": reports,
                "files": outputs, "inputs": inputs, "source": "Original synthetic graphs and authored prose"}
    (out / "MANIFEST.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "data")
    build(parser.parse_args().out)

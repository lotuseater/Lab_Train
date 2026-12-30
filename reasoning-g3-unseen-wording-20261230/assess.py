"""Score two aligned endpoint exports with paired world-level intervals."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import random

from verify import load

FLAGS = ("focus_exact", "problem_exact", "answer_exact")


def predictions(file, expected):
    output = {}
    for line in file.read_text().splitlines():
        row = json.loads(line)
        identity = row["id"]
        if identity in output or identity not in expected:
            raise ValueError(f"unknown or repeated ID: {identity}")
        if any(type(row.get(k)) is not bool for k in FLAGS):
            raise ValueError(f"{identity}: use actual boolean scores {FLAGS}")
        output[identity] = row
    if output.keys() != expected:
        raise ValueError(f"missing rows: expected {len(expected)}, got {len(output)}")
    return output


def delta(groups):
    values = [sum(b - a for a, b in group) / len(group) for group in groups.values()]
    if not values or len({len(group) for group in groups.values()}) != 1:
        raise ValueError("expected balanced, nonempty world clusters")
    rng = random.Random(124961)
    draws = sorted(sum(rng.choices(values, k=len(values))) / len(values) for _ in range(4000))
    return {"worlds": len(values), "rows": sum(map(len, groups.values())),
            "fix": sum(not a and b for group in groups.values() for a, b in group),
            "break": sum(a and not b for group in groups.values() for a, b in group),
            "delta": sum(values) / len(values), "world_bootstrap_95": [draws[99], draws[3899]]}


def compare(keys, plain, crossed):
    scores = defaultdict(lambda: defaultdict(list))
    triples = defaultdict(list)
    for row in keys:
        identity = row["id"]
        lang, sign, style = row["wording"]["language"], row["sign"], row["style"]
        world = row["world_id"]
        for metric in FLAGS:
            pair = (plain[identity][metric], crossed[identity][metric])
            scores[f"{metric}/{lang}/{sign}/{style}"][world].append(pair)
            if style != "neutral":
                scores[f"{metric}/targeted"][world].append(pair)
        triples[world, lang, sign].append((plain[identity]["problem_exact"], crossed[identity]["problem_exact"]))
    for (world, lang, sign), flags in triples.items():
        scores[f"problem_exact/all_three/{lang}/{sign}"][world].append(
            (all(a for a, _ in flags), all(b for _, b in flags))
        )
    result = {name: delta(groups) for name, groups in sorted(scores.items())}
    result["screen"] = {
        "targeted_focus_improvement": result["focus_exact/targeted"]["world_bootstrap_95"][0] > 0,
        "neutral_focus_no_harm_established": all(
            result[f"focus_exact/{lang}/{sign}/neutral"]["world_bootstrap_95"][0] >= -0.03
            for lang in ("en", "uk") for sign in (0, 1)
        ),
    }
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("plain", type=Path)
    cli.add_argument("crossed", type=Path)
    cli.add_argument("--data", type=Path, default=Path(__file__).resolve().parent / "data")
    args = cli.parse_args()
    keys = sum([load(args.data / f"held_{lang}.jsonl.gz") for lang in ("en", "uk")], [])
    ids = {r["id"] for r in keys}
    print(json.dumps(compare(keys, predictions(args.plain, ids), predictions(args.crossed, ids)),
                     indent=2, sort_keys=True))

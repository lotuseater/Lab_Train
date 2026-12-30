"""Project the first grouped epoch from accepted Stage C text layout records."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path

UPDATES = (200, 500, 2000)


def no_group_draw(groups, touched, draws):
    if not draws or not touched:
        return 1.0
    if draws > groups - touched:
        return 0.0
    return math.exp(sum(math.log1p(-draws / (groups - i)) for i in range(touched)))


def audit(rows, exclusions, per_update):
    sizes = Counter()
    strata = defaultdict(list)
    excluded = omitted = 0
    for row in rows:
        if row["id"] in exclusions:
            excluded += 1
            continue
        if "answer" not in row:
            omitted += 1
            continue
        group = row["group"] or row["id"]
        sizes[group] += 1
        tags = (
            "all", f'language/{row["lang"]}', f'topic/{row["topic"]}',
            f'topic-language/{row["topic"]}/{row["lang"]}',
            "full-length/" + ("over-256" if row["full_prompt"] + row["full_answer"] > 256
                              else "129–256" if row["full_prompt"] + row["full_answer"] > 128 else "up-to-128"),
        )
        for tag in tags:
            strata[tag].append((group, row))
    groups = len(sizes)
    if not groups or max(UPDATES) * per_update > groups:
        raise ValueError("projection requires a nonempty initial grouped epoch")
    result = {}
    for label, members in sorted(strata.items()):
        counts = Counter(g for g, _ in members)
        group_mass = sum(n / sizes[g] for g, n in counts.items())
        prompt_mass = sum(r["prompt"] / sizes[g] for g, r in members)
        answer_mass = sum(r["answer"] / sizes[g] for g, r in members)
        projection = {}
        for steps in UPDATES:
            draw_count = per_update * steps
            scale = draw_count / groups
            # A touched group need not produce a row in a mixed stratum.
            # This zero-exposure probability is exact only for whole-group strata.
            probability = (no_group_draw(groups, len(counts), draw_count)
                           if all(n == sizes[g] for g, n in counts.items()) else None)
            projection[str(steps)] = {
                "expected_rows": round(scale * group_mass, 4),
                "expected_prompt_tokens": round(scale * prompt_mass, 2),
                "expected_answer_tokens": round(scale * answer_mass, 2),
                "probability_zero": probability,
            }
        result[label] = {
            "rows": len(members), "groups": len(counts),
            "prompt_tokens": sum(r["prompt"] for _, r in members),
            "answer_tokens": sum(r["answer"] for _, r in members),
            "prompt_clipped_rows": sum(r["prompt"] != r["full_prompt"] for _, r in members),
            "answer_clipped_rows": sum(r["answer"] != r["full_answer"] for _, r in members),
            "projected": projection,
        }
    return {"excluded": excluded, "omitted": omitted, "eligible_groups": groups,
            "draws_per_attempt": per_update, "strata": result}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("layout", type=Path)
    cli.add_argument("exclusions", type=Path)
    cli.add_argument("--rows-per-update", type=int, default=8)
    args = cli.parse_args()
    exclusion_bytes = args.exclusions.read_bytes()
    exclusions = {json.loads(line)["id"] for line in exclusion_bytes.splitlines()}
    with args.layout.open() as stream:
        result = audit(map(json.loads, stream), exclusions, args.rows_per_update)
    result["exclusion_sha256"] = hashlib.sha256(exclusion_bytes).hexdigest()
    print(json.dumps(result, indent=2, ensure_ascii=False, sort_keys=True))

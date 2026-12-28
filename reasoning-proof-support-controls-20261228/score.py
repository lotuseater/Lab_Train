"""Score answer stability and offline proof support on the matched contexts."""

import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import unicodedata

from build import ARMS, LANGUAGES

PAIRS = (("proof_only", "plus4"), ("plus4", "plus8"), ("plus8", "alternate"))


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        rows = [json.loads(line) for line in stream]
    result = {row["id"]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError("duplicate IDs")
    return result


def normalized(label):
    return unicodedata.normalize("NFC", label.strip()).casefold().strip(' «»"!.')


def proposed_supports(sets, count):
    if not isinstance(sets, list):
        raise ValueError("supports must be an array of position arrays")
    supports = set()
    for support in sets:
        if not isinstance(support, list) or any(
            type(i) is not int or not 0 <= i < count for i in support
        ):
            raise ValueError("invalid support position")
        index = tuple(sorted(support))
        if not index or len(set(index)) != len(index) or index in supports:
            raise ValueError("empty or repeated support")
        supports.add(index)
    return supports


def score(keys, outputs):
    if keys.keys() != outputs.keys():
        raise ValueError("prediction IDs do not match the complete held panel")
    strata, pairs, groups = (
        defaultdict(Counter),
        defaultdict(Counter),
        defaultdict(dict),
    )
    for ident, key in keys.items():
        output = outputs[ident]
        label = normalized(output["answer"])
        correct = label == key["answer"]
        world, language, arm = (key[name] for name in ("world_id", "language", "arm"))
        for bucket in (
            "all",
            arm,
            f"{arm}/{language}",
            f"{arm}/depth-{key['scheduled_depth']}",
            f"{arm}/{key['verdict']}",
        ):
            strata[bucket].update(rows=1, correct=correct)
        if "supports" in output:
            expected = {tuple(indices) for indices in key["minimal_supports"]}
            observed = proposed_supports(output["supports"], key["statement_count"])
            strata[arm].update(
                support_rows=1,
                supports_all_exact=observed == expected,
                determined_support_rows=bool(expected),
                supports_any_minimal_exact=bool(observed & expected),
            )
        grid = groups[world, language]
        if arm in grid:
            raise ValueError("duplicate context arm")
        grid[arm] = label, correct
    fully_correct_worlds = defaultdict(list)
    for (world, language), grid in groups.items():
        if grid.keys() != set(ARMS):
            raise ValueError("incomplete context grid")
        fully_correct_worlds[world].extend(correct for _, correct in grid.values())
        for left, right in PAIRS:
            a, b = grid[left], grid[right]
            for key in (f"{left}/{right}", f"{left}/{right}/{language}"):
                pairs[key].update(
                    pairs=1,
                    both_correct=a[1] and b[1],
                    retained_answer=a[0] == b[0],
                    wins=b[1] and not a[1],
                    losses=a[1] and not b[1],
                )
    if any(
        len(results) != len(LANGUAGES) * len(ARMS)
        for results in fully_correct_worlds.values()
    ):
        raise ValueError("incomplete bilingual world")
    return {
        "worlds": len(fully_correct_worlds),
        "complete_worlds": sum(
            all(results) for results in fully_correct_worlds.values()
        ),
        "rows": strata,
        "pairs": pairs,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--key", type=Path, required=True)
    cli.add_argument("--predictions", type=Path, required=True)
    args = cli.parse_args()
    print(
        json.dumps(
            score(read(args.key), read(args.predictions)), indent=2, sort_keys=True
        )
    )

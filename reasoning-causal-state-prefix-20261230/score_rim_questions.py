"""Score exact base/edit question pairs from a RiM --prefix-pack held run."""

import argparse
import gzip
import hashlib
import json
import random
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from score_rim import PACKS, tsv


@dataclass(frozen=True)
class Question:
    split: str
    world: str
    domain: str
    condition: str
    lang: str
    variant: str
    position: int
    text: str
    answer: str


def load_pack(data, cap):
    """Reconstruct native held row ordinals, capped per native split."""
    manifest = json.loads((data / "MANIFEST.json").read_bytes())

    def pinned(part):
        name = f"held-{part}.jsonl.gz"
        payload = (data / name).read_bytes()
        pin = manifest["files"][name]
        if hashlib.sha256(payload).hexdigest() != pin["sha256"]:
            raise ValueError(f"digest mismatch: {data / name}")
        lines = gzip.decompress(payload).splitlines()
        if len(lines) != pin["rows"]:
            raise ValueError(f"row count mismatch: {data / name}")
        return map(json.loads, lines)

    counts, seen, indexed = Counter(), set(), []
    for writer, query, key in zip(
        pinned("writer-input"), pinned("queries"), pinned("key"), strict=True
    ):
        row_id = writer["id"]
        if row_id in seen or any(
            writer[field] != record[field]
            for record in (query, key) for field in ("id", "world_id", "lang")
        ):
            raise ValueError(f"duplicate or misaligned pack row: {row_id}")
        seen.add(row_id)
        domain = key.get("domain", "count")
        condition = key.get("condition", "persistent")
        variant = key.get("variant", key.get("edit"))
        if variant not in ("base", "edit"):
            raise ValueError(f"invalid variant for {row_id}: {variant}")
        lang = writer["lang"]
        split = f"held-{domain}-{condition}-{lang}"
        answers = {entry["id"]: entry["answer"] for entry in key["query_answers"]}
        query_ids = {entry["id"] for entry in query["queries"]}
        if (
            answers.keys() != query_ids
            or len(answers) != len(query["queries"])
            or len(answers) != len(key["query_answers"])
        ):
            raise ValueError(f"duplicate or unmatched question for {row_id}")
        for position, entry in enumerate(query["queries"]):
            query_id = entry["id"]
            if query_id != f"{row_id}/q{position}":
                raise ValueError(f"unexpected question index: {query_id}")
            if cap and counts[split] >= cap:
                continue
            counts[split] += 1
            indexed.append(Question(split, writer["world_id"], domain, condition, lang,
                                    variant, position, entry["text"], answers[query_id]))
    if not indexed:
        raise ValueError("no held questions")
    return indexed


def load_scores(records, indexed, arms):
    scores = {arm: {} for arm in arms}
    for record in records:
        arm = record["arm"]
        if arm not in scores:
            continue
        ordinal = int(record["row"])
        if not 0 <= ordinal < len(indexed) or record["split"] != indexed[ordinal].split:
            raise ValueError(f"unexpected row for {arm}: {record['split']}/{ordinal}")
        if ordinal in scores[arm] or record["result_exact"] not in ("0", "1"):
            raise ValueError(f"duplicate or invalid result_exact for {arm}/{ordinal}")
        scores[arm][ordinal] = int(record["result_exact"])
    for arm in arms:
        if len(scores[arm]) != len(indexed):
            raise ValueError(f"incomplete {arm} coverage: {len(scores[arm])}/{len(indexed)}")
    return scores


def complete_pairs(indexed):
    by_question = defaultdict(dict)
    for ordinal, question in enumerate(indexed):
        identity = question.split, question.world, question.position, question.text
        variants = by_question[identity]
        if question.variant in variants:
            raise ValueError(f"duplicate {question.variant} for {identity}")
        variants[question.variant] = ordinal
    return [
        (variants["base"], variants["edit"])
        for variants in by_question.values() if len(variants) == 2
    ]


def summarize(pairs, indexed, scores, draws, seed):
    both_correct = Counter({arm: 0 for arm in scores})
    clusters = defaultdict(Counter)
    for base, edit in pairs:
        cluster = clusters[indexed[base].world]
        cluster["pairs"] += 1
        hits = {arm: values[base] * values[edit] for arm, values in scores.items()}
        both_correct.update(hits)
        cluster["delta"] += hits["loop"] - hits["direct"]
    n = len(pairs)
    interval = None
    if len(clusters) > 1:
        rng = random.Random(seed)
        population = [clusters[world] for world in sorted(clusters)]
        differences = []
        for _ in range(draws):
            sample = rng.choices(population, k=len(population))
            differences.append(sum(c["delta"] for c in sample) / sum(c["pairs"] for c in sample))
        differences.sort()
        interval = [differences[int((draws - 1) * q)] for q in (0.025, 0.975)]
    return {
        "pairs": n,
        "worlds": len(clusters),
        "both_correct": {arm: {"n": hits, "rate": hits / n if n else None}
                         for arm, hits in both_correct.items()},
        "loop_minus_direct": (both_correct["loop"] - both_correct["direct"]) / n if n else None,
        "world_bootstrap_95": interval,
    }


def report(indexed, scores, draws=2000, seed=11407):
    pairs = complete_pairs(indexed)
    groups = {"all": pairs, "changed": [], "equal": []}
    for base, edit in pairs:
        first, second = indexed[base], indexed[edit]
        gold = "equal" if first.answer == second.answer else "changed"
        groups[gold].append((base, edit))
        for group in (first.split, f"{first.split}/{gold}",
                      f"domain-condition/{first.domain}/{first.condition}", f"lang/{first.lang}"):
            groups.setdefault(group, []).append((base, edit))
    paired = Counter(indexed[base].split for base, _ in pairs)
    coverage = Counter(question.split for question in indexed)
    return {
        "rows": len(indexed),
        "unpaired_rows": len(indexed) - 2 * len(pairs),
        "coverage_by_split": {
            split: {"rows": n, "unpaired_rows": n - 2 * paired[split]}
            for split, n in sorted(coverage.items())
        },
        "groups": {
            group: summarize(rows, indexed, scores, draws, seed)
            for group, rows in groups.items()
        },
    }


def run_rows(path, cap):
    if path.suffix == ".json":
        result = json.loads(path.read_bytes())
        if result.get("status") != "pass":
            raise ValueError(f"expected a passing memory result: {path}")
        command = dict(zip(result["rim_command"][1::2], result["rim_command"][2::2], strict=True))
        if "--prefix-pack" not in command or command.get("--test") != "held":
            raise ValueError("expected a --prefix-pack held run")
        if int(command["--tests"]) != cap:
            raise ValueError("--tests disagrees with the native run's recorded cap")
        return result["rim_rows"]
    return tsv(path)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("results", type=Path, help="experiment .rows.tsv or native memory RESULT.json")
    cli.add_argument("--pack", choices=("state", "counts"), required=True)
    cli.add_argument("--tests", type=int, required=True, help="original --tests cap (0 for all)")
    cli.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent,
                     help="Lab_Train checkout containing the original pack")
    cli.add_argument("--steps-long", action="store_true", help="also score the steps-long arm")
    cli.add_argument("--draws", type=int, default=2000)
    cli.add_argument("--seed", type=int, default=11407)
    args = cli.parse_args()
    if args.tests < 0 or args.draws < 2:
        cli.error("--tests must be nonnegative and --draws must be at least 2")
    arms = ("direct", "loop", "steps-long") if args.steps_long else ("direct", "loop")
    try:
        indexed = load_pack(args.root / PACKS[f"{args.pack}-held"] / "data", args.tests)
        scores = load_scores(run_rows(args.results, args.tests), indexed, arms)
        result = report(indexed, scores, args.draws, args.seed)
    except (KeyError, OSError, ValueError, TypeError) as error:
        cli.exit(1, f"{cli.prog}: {error}\n")
    result.update(metric="result_exact", pack=args.pack, tests_per_split=args.tests,
                  bootstrap_draws=args.draws, bootstrap_seed=args.seed)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

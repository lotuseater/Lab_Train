"""Count pinned frame-question evidence and exact shared-final ambiguities."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import subprocess

PIN = "75ea5dd5643222ba9aefadda2d3406df7c7cde4d"
PATH = "candidates/vision-perception-test-frame-questions-20261225"


def audit(repo):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args])

    assets = {}
    for line in git("ls-tree", "-r", "--full-tree", PIN, "--", "candidates/vision-perception-test-train-20261223",
                    "candidates/vision-perception-test-sample-20261223").decode().splitlines():
        info, path = line.split("\t", 1)
        assets[path.removeprefix("candidates/")] = info.split()[2]

    report = {"commit": PIN, "splits": {}}
    for split in ("train", "valid"):
        blob = git("show", f"{PIN}:{PATH}/{split}.jsonl")
        rows = [json.loads(line) for line in blob.splitlines()]
        group, full = defaultdict(list), defaultdict(set)
        hist, by_kind = Counter(), Counter()
        for row in rows:
            frames = tuple(assets[path] for path in row["frames"])
            question = " ".join(row["question"].casefold().split())
            options = tuple(str(v) for v in row["options"])
            answer = options[row["answer"]]
            group[frames[-1], question, options].append((frames[:-1], answer))
            full[frames, question, options].add(answer)
            hist[len(frames)] += 1
            by_kind[row["kind"], len(frames)] += 1
        ambiguous = [g for g in group.values() if len({answer for _, answer in g}) > 1]
        conflict = sum(len(a) > 1 for a in full.values())
        report["splits"][split] = {
            "bytes_sha256": sha256(blob).hexdigest(),
            "rows": len(rows), "videos": len({r["video"] for r in rows}),
            "rows_by_frame_count": dict(hist),
            "rows_by_kind_and_frame_count": {f"{kind}/{count}": n for (kind, count), n in by_kind.items()},
            "exact_final_frame_question_options_groups": len(group),
            "exact_final_frame_ambiguous_groups": len(ambiguous),
            "rows_in_ambiguous_groups": sum(len(g) for g in ambiguous),
            "ambiguous_groups_with_distinct_earlier_frames": sum(len({earlier for earlier, _ in g}) > 1 for g in ambiguous),
            "same_full_input_conflict_groups": conflict,
            "deterministic_final_only_majority_ceiling": sum(
                max(Counter(a for _, a in g).values()) for g in group.values()),
        }
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--repo", type=Path, required=True)
    args = cli.parse_args()
    print(json.dumps(audit(args.repo), indent=2, sort_keys=True))

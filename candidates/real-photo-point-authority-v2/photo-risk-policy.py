"""Calibrate one fixed photo gate and score an independent test packet."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import re
import random

HEX = re.compile(r"[0-9a-f]{64}")
FAMILIES = ("animals", "buildings", "made objects")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    raw = path.read_bytes()
    return json.loads(raw), digest(raw)


def pin(value):
    require(isinstance(value, str) and HEX.fullmatch(value), "expected SHA-256 digest")
    return value


def number(value):
    require(type(value) in (float, int) and abs(value) <= 1e9 and math.isfinite(value),
            "invalid finite score")
    return float(value)


def validate(packet, split, with_metrics):
    require(packet["split"] == split, "wrong split")
    provenance = packet["provenance"]
    require(set(provenance) == {"mask", "baseline", "candidate", "preprocess"}, "provenance fields")
    for value in provenance.values():
        pin(value)
    manifest = pin(packet["manifest_sha256"])
    rows = packet["rows"]
    require(rows, "empty packet")
    seen, people, duplicates, worlds, pairs = set(), {}, {}, {}, defaultdict(list)
    for row in rows:
        ri, source, creator, duplicate = (row[k] for k in ("id", "source", "creator", "duplicate"))
        require(isinstance(ri, str) and ri and ri not in seen, "duplicate or missing ID")
        seen.add(ri)
        for value in (source, creator, duplicate):
            pin(value)
        family = row["family"]
        require(family in FAMILIES, "unknown photo family")
        require(people.setdefault(creator, source) == source, "creator crosses sources")
        require(duplicates.setdefault(duplicate, source) == source, "duplicate family crosses sources")
        require(worlds.setdefault(source, (creator, duplicate, family)) == (creator, duplicate, family),
                "source metadata mismatch")
        require(type(row["present"]) is bool and type(row["raw_nonempty"]) is bool, "status type")
        require(isinstance(row["pair"], str) and row["pair"], "empty pair")
        for field in ("baseline_logit", "candidate_logit"):
            number(row[field])
        if with_metrics and row["present"]:
            for field in ("iou", "boundary_f1"):
                value = number(row[field])
                require(0 <= value <= 1 and (row["raw_nonempty"] or value == 0),
                        "invalid raw foreground metric")
        pairs[row["pair"]].append(row)
    for pair in pairs.values():
        require(len(pair) == 2 and pair[0]["source"] == pair[1]["source"]
                and pair[0]["present"] != pair[1]["present"], "invalid reciprocal pair")
    identities = {"source": sorted(worlds), "creator": sorted(people), "duplicate": sorted(duplicates)}
    return rows, identities, manifest


def accepted(row, field, threshold):
    return row["raw_nonempty"] and row[field] > threshold


def sweep(rows):
    eligible = [r for r in rows if r["raw_nonempty"]]
    foreground = Counter(r["candidate_logit"] for r in eligible if r["present"])
    background = Counter(r["candidate_logit"] for r in eligible if not r["present"])
    result = [{"threshold": -1000000001.0, "foreground_accepted": sum(foreground.values()),
               "background_false": sum(background.values())}]
    for score in sorted(foreground.keys() | background.keys()):
        result.append({"threshold": float(score),
                       "foreground_accepted": result[-1]["foreground_accepted"] - foreground[score],
                       "background_false": result[-1]["background_false"] - background[score]})
    return result


def calibrate(packet, packet_sha):
    rows, identities, manifest = validate(packet, "calibration", False)
    foreground = [row for row in rows if row["present"]]
    target = sum(accepted(row, "baseline_logit", 0) for row in foreground)
    # With strict >, a threshold at a tied score rejects that entire tied group.
    # Use foreground values alone, so a tie in coverage cannot steer on background.
    counts = Counter(row["candidate_logit"] for row in foreground if row["raw_nonempty"])
    possible = [(-1000000001.0, sum(counts.values()))]
    for score in sorted(counts):
        possible.append((float(score), possible[-1][1] - counts[score]))
    threshold, attained = min(possible, key=lambda p: (abs(p[1] - target), p[1] < target, -p[0]))
    return {
        "version": 1,
        "policy": "closest_foreground_coverage_prefer_no_undershoot",
        "provenance": packet["provenance"],
        "calibration_manifest_sha256": manifest,
        "calibration_packet_sha256": pin(packet_sha),
        "calibration_identities": identities,
        "candidate_threshold": threshold,
        "baseline_threshold": 0.0,
        "calibration_sources": len(identities["source"]),
        "calibration_foreground": len(foreground),
        "baseline_accepted": target,
        "candidate_accepted": attained,
    }


def average(items):
    return sum(items) / len(items) if items else None


def group_metrics(rows, field, threshold):
    groups = defaultdict(list)
    fg, bg, accepts, false, eligible = 0, 0, 0, 0, 0
    iou, f1, accepted_iou, accepted_f1 = [], [], [], []
    for row in rows:
        accept = accepted(row, field, threshold)
        if row["present"]:
            fg += 1
            iou.append(row["iou"] if accept else 0.0)
            f1.append(row["boundary_f1"] if accept else 0.0)
            if accept:
                accepts += 1
                accepted_iou.append(row["iou"])
                accepted_f1.append(row["boundary_f1"])
            correct = accept and row["iou"] >= .5
            eligible += correct
        else:
            bg += 1
            false += accept
            correct = not accept
        groups[row["pair"]].append(correct)
    return {"sources": len({row["source"] for row in rows}), "foreground": fg, "background": bg,
            "foreground_accepted": accepts, "correct_masks": eligible, "background_false": false,
            "pairs": len(groups), "both_correct": sum(all(pair) for pair in groups.values()),
            "all_foreground_iou": average(iou), "all_foreground_f1": average(f1),
            "accepted_iou": average(accepted_iou), "accepted_f1": average(accepted_f1)}


def paired_intervals(rows, threshold):
    by_source = defaultdict(list)
    for row in rows:
        by_source[row["source"]].append(row)
    sources = []
    for source in sorted(by_source):
        group = by_source[source]
        previous = group_metrics(group, "baseline_logit", 0)
        candidate = group_metrics(group, "candidate_logit", threshold)
        sources.append([(candidate[key] - previous[key], previous[total])
                        for key, total in (("foreground_accepted", "foreground"),
                                           ("background_false", "background"),
                                           ("both_correct", "pairs"))])
    rng = random.Random(17)
    changes = [[], [], []]
    for _ in range(10000):
        selected = rng.choices(sources, k=len(sources))
        for index in range(len(changes)):
            num = sum(source[index][0] for source in selected)
            den = sum(source[index][1] for source in selected)
            changes[index].append(100 * num / den)
    result = {}
    for field, values in zip(("foreground_accepted", "background_false", "both_correct"), changes, strict=True):
        values.sort()
        result[field] = [values[250], values[9749]]
    return result


def evaluate(packet, policy):
    rows, identities, manifest = validate(packet, "test", True)
    require(policy["version"] == 1 and policy["policy"] == "closest_foreground_coverage_prefer_no_undershoot",
            "wrong policy")
    require(packet["provenance"] == policy["provenance"], "model or preprocessing drift")
    require(manifest != policy["calibration_manifest_sha256"], "same manifest")
    for field in ("source", "creator", "duplicate"):
        require(not (set(identities[field]) & set(policy["calibration_identities"][field])),
                f"calibration/test {field} overlap")
    require(policy["baseline_threshold"] == 0, "changed baseline threshold")
    threshold = policy["candidate_threshold"]
    require(threshold == -1000000001.0 or number(threshold) == threshold, "invalid frozen threshold")
    outcomes = {}
    for arm, field, cutoff in (("baseline", "baseline_logit", 0), ("candidate", "candidate_logit", threshold)):
        outcomes[arm] = {"all": group_metrics(rows, field, cutoff)}
        for family in FAMILIES:
            subset = [row for row in rows if row["family"] == family]
            outcomes[arm][family] = group_metrics(subset, field, cutoff)
    outcomes["paired_95_percent_intervals_pp"] = paired_intervals(rows, threshold)
    return outcomes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    fit = commands.add_parser("calibrate")
    fit.add_argument("packet", type=Path)
    fit.add_argument("output", type=Path)
    fit.add_argument("--curve", type=Path)
    score = commands.add_parser("evaluate")
    score.add_argument("packet", type=Path)
    score.add_argument("policy", type=Path)
    score.add_argument("--policy-sha256", required=True)
    args = parser.parse_args()
    packet, packet_sha = read(args.packet)
    if args.command == "calibrate":
        policy = calibrate(packet, packet_sha)
        raw = (json.dumps(policy, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
        with args.output.open("xb") as output:
            output.write(raw)
        if args.curve is not None:
            with args.curve.open("x", encoding="utf-8") as output:
                json.dump(sweep(packet["rows"]), output, allow_nan=False)
                output.write("\\n")
        print(json.dumps({"policy_sha256": digest(raw),
                          "baseline_accepted": policy["baseline_accepted"],
                          "candidate_accepted": policy["candidate_accepted"],
                          "calibration_foreground": policy["calibration_foreground"]}, sort_keys=True))
    else:
        policy, policy_sha = read(args.policy)
        require(policy_sha == pin(args.policy_sha256), "frozen policy digest mismatch")
        print(json.dumps({"test_packet_sha256": packet_sha, "policy_sha256": policy_sha,
                          "results": evaluate(packet, policy)}, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()

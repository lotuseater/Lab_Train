"""Score complete three-line responses against the held volunteer assignment key."""

import argparse
from collections import Counter, defaultdict
import gzip
import json
import re


def read(path):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as handle:
        yield from map(json.loads, handle)


def fields(answer, gold):
    lines = answer.strip().splitlines()
    if len(lines) != 3:
        return False, False, False
    count, candidates, certificate = (line.strip() for line in lines)
    count_ok = count == str(gold["count"])
    codes = candidates.split() if candidates != "-" else []
    candidates_ok = (
        bool(candidates)
        and len(codes) == len(set(codes))
        and set(codes) == set(gold["candidates"])
    )
    graph = gold["stations"]
    tokens = certificate.split()
    if gold["count"]:
        matches = [re.fullmatch(r"(S[0-9]{3})=(V[0-9]{3})", token) for token in tokens]
        if len(matches) != len(graph) or not all(matches):
            return count_ok, candidates_ok, False
        assignment = {match[1]: match[2] for match in matches}
        proof_ok = (
            assignment.keys() == graph.keys()
            and len(set(assignment.values())) == len(graph)
            and all(person in graph[station] for station, person in assignment.items())
        )
    else:
        subset = set(tokens)
        proof_ok = (
            bool(subset)
            and len(tokens) == len(subset)
            and subset <= graph.keys()
            and len({person for station in subset for person in graph[station]})
            < len(subset)
        )
    return count_ok, candidates_ok, proof_ok


def score(keys, predictions):
    answers = {}
    for row in predictions:
        if row["id"] in answers or not isinstance(row["answer"], str):
            raise ValueError("predictions must contain unique ids and string answers")
        answers[row["id"]] = row["answer"]
    expected = {row["id"] for row in keys}
    if answers.keys() - expected:
        raise ValueError("unknown prediction ids")
    results = defaultdict(Counter)
    pairs = defaultdict(list)
    for row in keys:
        answer = answers.get(row["id"], "")
        count, candidates, certificate = fields(answer, row)
        both = count and candidates and certificate
        pairs[row["world_id"], row["language"], row["stratum"]].append(both)
        group = results[row["language"], row["stratum"]]
        group.update(
            {
                "rows": 1,
                "missing": row["id"] not in answers,
                "count_correct": count,
                "candidates_correct": candidates,
                "certificate_correct": certificate,
                "complete_correct": both,
            }
        )
    worlds = defaultdict(list)
    for (world, language, stratum), members in pairs.items():
        if len(members) != 2:
            raise ValueError("incomplete key pair")
        results[language, stratum].update({"pairs": 1, "pairs_complete": all(members)})
        worlds[world, stratum].append(all(members))
    bilingual = defaultdict(Counter)
    for (_, stratum), members in worlds.items():
        if len(members) != 2:
            raise ValueError("incomplete bilingual world")
        bilingual[stratum].update({"worlds": 1, "worlds_complete": all(members)})
    return {
        "by_language_and_stratum": {
            "/".join(group): result for group, result in sorted(results.items())
        },
        "bilingual_by_stratum": dict(bilingual),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--key", required=True)
    cli.add_argument("--predictions", required=True)
    args = cli.parse_args()
    print(
        json.dumps(
            score(list(read(args.key)), read(args.predictions)),
            indent=2,
            sort_keys=True,
        )
    )

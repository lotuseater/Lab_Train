"""Independent truth-table, isolation, and pair checks on the published files."""
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import product
import json
from pathlib import Path
import re

from build import NAMES, VOCAB, WORDS, digest, read_gzip

WIRE = re.compile(r"(r_if|r_fact|r_not|q_logic)\(([a-z]+),([a-z]+)\)")


def parse(wire):
    problem, answer = wire.split(" => ")
    result = []
    for clause in problem.split("; "):
        match = WIRE.fullmatch(clause)
        if not match:
            raise ValueError(f"invalid statement {clause!r}")
        result.append(match.groups())
    assert result[-1][0] == "q_logic" and all(r[0] != "q_logic" for r in result[:-1])
    return result[:-1], result[-1][1:], answer.rstrip(".")


@lru_cache
def truth_table(edges, traits):
    # Every bit stands for one complete valuation. Implications filter models.
    size = 1 << len(traits)
    full = (1 << size) - 1
    masks = {}
    for pos, name in enumerate(traits):
        step = 1 << pos
        pattern = (1 << step) - 1
        masks[name] = full // ((1 << (2 * step)) - 1) * (pattern << step)
    allowed = full
    for a, b in edges:
        allowed &= (full ^ masks[a]) | masks[b]
    return full, masks, allowed


def oracle(stmts, query):
    who, goal = query
    edges = tuple(sorted((a, b) for op, a, b in stmts if op == "r_if"))
    traits = tuple(sorted({goal} | {b for _, _, b in stmts} | {a for a, _ in edges}))
    full, masks, allowed = truth_table(edges, traits)
    models = {who: allowed}
    for op, a, b in stmts:
        if op != "r_if":
            models[a] = models.get(a, allowed) & (masks[b] if op == "r_fact" else full ^ masks[b])
    assert all(models.values()), "inconsistent world"
    positive = bool(models[who] & masks[goal])
    negative = bool(models[who] & (full ^ masks[goal]))
    return "unknown" if positive and negative else "true" if positive else "false"


def cyclic_vertices(stmts):
    outgoing = defaultdict(set)
    for op, a, b in stmts:
        if op == "r_if":
            outgoing[a].add(b)
    result = set()
    for start in tuple(outgoing):
        pending, seen = list(outgoing[start]), set()
        while pending:
            node = pending.pop()
            if node not in seen:
                seen.add(node)
                pending.extend(outgoing.get(node, ()))
        if start in seen:
            result.add(start)
    return result


def verify(path):
    manifest = json.loads((path / "MANIFEST.json").read_text())
    files = {}
    for name, expected in manifest["files"].items():
        blob = (path / name).read_bytes()
        rows = read_gzip(blob)
        assert digest(blob) == expected["sha256"] and len(rows) == expected["rows"]
        files[name] = rows
    stats, graph_owners, prompts, formal_tasks = {}, {}, set(), set()
    questions = {}
    for split, formal_name in (("train", "train/formal"), ("held", "held/formal-key")):
        rows = files[f"{formal_name}.jsonl.gz"]
        groups, counts = defaultdict(dict), Counter()
        formal_answers = {}
        allowed_traits = {en for en, _ in VOCAB[split]}
        allowed_names = {en.lower() for en, _ in NAMES[split]}
        for row in rows:
            assert row["split"] == split and row["id"] not in formal_answers
            stmts, query, answer = parse(row["formal"])
            assert row["answer"] == answer == oracle(stmts, query), row["id"]
            assert query[0] in allowed_names and query[1] in allowed_traits
            assert all(b in allowed_traits and a in (allowed_traits if op == "r_if" else allowed_names)
                       for op, a, b in stmts)
            task = tuple(sorted(stmts)), query
            assert task not in formal_tasks
            formal_tasks.add(task)
            vertices = cyclic_vertices(stmts)
            form, direction, evidence = (row[k] for k in ("topology", "direction", "evidence"))
            assert len(vertices) == (row["cycle_length"] if form == "ring" else 0)
            graph = row["graph_key"]
            owner = row["world_id"], form
            assert graph_owners.setdefault(graph, owner) == owner
            assert (form, direction, evidence) not in groups[row["world_id"]]
            groups[row["world_id"]][form, direction, evidence] = row, stmts, query
            formal_answers[row["id"]] = answer
            if query[1] in vertices:
                counts["query_on_cycle"] += 1
                counts["unknown_with_query_on_cycle"] += answer == "unknown"
        assert len(groups) == manifest[split]["worlds"]
        depth_counts = Counter()
        for worlds in groups.values():
            depth_counts[worlds["ring", "forward", "seeded"][0]["cycle_length"]] += 1
            assert len(worlds) == 12
            for direction, evidence in product(("forward", "backward"), ("seeded", "off_person", "branch")):
                ring, left, lq = worlds["ring", direction, evidence]
                cut, right, rq = worlds["cut", direction, evidence]
                edits = [(a, b) for a, b in zip(left, right, strict=True) if a != b]
                assert lq == rq and len(edits) == 1
                a, b = edits[0]
                assert a[:2] == b[:2] and a[0] == "r_if" and a[2] in cyclic_vertices(left)
                assert (ring["answer"] != cut["answer"]) == (evidence == "seeded")
                if evidence == "off_person":
                    seeded, originals, sq = worlds["ring", direction, "seeded"]
                    fact_edits = [(a, b) for a, b in zip(originals, left, strict=True) if a != b]
                    assert lq == sq and len(fact_edits) == 1 and seeded["answer"] != ring["answer"]
                    a, b = fact_edits[0]
                    assert a[0] == b[0] and a[2] == b[2] and a[1] != b[1]
        assert set(depth_counts) == {2, 3, 4, 5} and len(set(depth_counts.values())) == 1
        labels = Counter(formal_answers.values())
        assert labels == {"true": len(rows)//4, "false": len(rows)//4, "unknown": len(rows)//2}
        if split == "train":
            natural = files["train/bilingual.jsonl.gz"]
        else:
            inputs, key = files["held/input.jsonl.gz"], files["held/key.jsonl.gz"]
            assert all(set(p) == {"id", "prompt"} for p in inputs)
            assert [p["id"] for p in inputs] == [k["id"] for k in key]
            natural = [p | k for p, k in zip(inputs, key, strict=True)]
        joined = {}
        questions[split] = set()
        for row in natural:
            ident, lang = row["id"].rsplit("/", 1)
            assert lang == row["language"] and ident.startswith(row["world_id"] + "/")
            assert WORDS[lang][formal_answers[ident]] == row["answer"]
            assert row["id"] not in joined and row["prompt"] not in prompts
            lines = row["prompt"].splitlines()
            joined[row["id"]] = lines
            questions[split].add(lines[-1])
            prompts.add(row["prompt"])
        assert joined.keys() == {f"{ident}/{lang}" for ident in formal_answers for lang in ("en", "uk")}
        for world, direction, lang in product(groups, ("forward", "backward"), ("en", "uk")):
            ring = f"{world}/ring/{direction}"
            cut = f"{world}/cut/{direction}"
            for evidence in ("seeded", "off_person", "branch"):
                left = joined[f"{ring}/{evidence}/{lang}"]
                right = joined[f"{cut}/{evidence}/{lang}"]
                assert left[-1] == right[-1]
                assert sum(a != b for a, b in zip(left, right, strict=True)) == 1
            left = joined[f"{ring}/seeded/{lang}"]
            right = joined[f"{ring}/off_person/{lang}"]
            assert left[-1] == right[-1]
            assert sum(a != b for a, b in zip(left, right, strict=True)) == 1
        stats[split] = {"worlds": len(groups), "formal": len(rows), "bilingual": len(natural),
                        "formal_labels": dict(labels), "worlds_by_depth": dict(depth_counts), **counts}
    assert not questions["train"] & questions["held"]
    return {"oracle": "exhaustive complete Boolean valuations", "splits": stats,
            "distinct_world_topologies": len(graph_owners), "distinct_prompts": len(prompts)}


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.data), indent=2, sort_keys=True))

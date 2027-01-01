"""Independently check reachability, source probabilities and matched edits."""
from collections import Counter, defaultdict, deque
from fractions import Fraction
from itertools import product
import argparse
import gzip
import hashlib
import json
from pathlib import Path

from build import CASES, TOPOLOGIES


def bfs(adj, starting_points):
    seen = set()
    pending = deque(starting_points)
    while pending:
        node = pending.popleft()
        if node not in seen:
            seen.add(node)
            pending.extend(adj[node] - seen)
    return seen


def simple_paths(adj, start, target, visited=frozenset()):
    if start == target:
        return 1
    return sum(simple_paths(adj, nxt, target, visited | {start})
               for nxt in adj[start] - visited)


def source_oracle(adj, slots, target, activation):
    ids = sorted({source for source, _ in slots})
    support, probability = set(), Fraction(0)
    for state in product((False, True), repeat=len(ids)):
        active = {source for source, on in zip(ids, state, strict=True) if on}
        roots = [at for source, at in slots if source in active]
        if target in bfs(adj, roots):
            if len(active) == 1:
                support.update(active)
            weight = Fraction(1)
            for on in state:
                weight *= activation if on else 1 - activation
            probability += weight
    return sorted(support), probability * 100


def read(path, name, pins):
    blob = (path / name).read_bytes()
    rows = [json.loads(line) for line in gzip.decompress(blob).splitlines()]
    assert pins[name] == {"rows": len(rows), "sha256": hashlib.sha256(blob).hexdigest()}
    return rows


def changed(left, right):
    return sum(a != b for a, b in zip(left.splitlines(), right.splitlines(), strict=True))


def verify(path):
    meta = json.loads((path / "MANIFEST.json").read_text())
    assert meta["split"] == "held-only"
    inputs, key, native = [read(path, f"held-{file}.jsonl.gz", meta["files"])
                           for file in ("input", "key", "native-witness")]
    assert all(set(row) == {"id", "prompt"} for row in inputs)
    prompts = {row["id"]: row["prompt"] for row in inputs}
    assert len(prompts) == len(inputs) == len(set(prompts.values()))
    assert prompts.keys() == {f"{row['id']}/{lang}" for row in key for lang in ("en", "uk")}
    grouped = defaultdict(dict)
    labels = Counter()
    for row in key:
        world, kind, case = (row[k] for k in ("world_id", "topology", "case"))
        assert (kind, case) not in grouped[world]
        grouped[world][kind, case] = row
        adj = {i: set() for i in range(len(row["tags"]))}
        for left, right in row["rules"]:
            adj[left].add(right)
        assert sum(map(len, adj.values())) == len(row["rules"])
        goal = row["goal"]
        cycle = any(left in bfs(adj, [right]) for left, right in row["rules"])
        assert cycle == (kind == "cycle")
        expected_paths = 1 if kind == "single" else 2
        assert [simple_paths(adj, root, goal) for root in range(4)] == [expected_paths] * 2 + [0, 0]
        sources, probability = source_oracle(adj, row["slots"], goal, Fraction(row["activation_percent"], 100))
        assert sources == row["source_ids"] and probability == row["probability_percent"]
        assert len(sources) == row["source_count"] == {
            "unreachable": 0, "alias": 1, "one_reachable": 1, "independent": 2, "renamed": 2
        }[case]
        labels[str(len(sources))] += 1

    vertices = {}
    for world, rows in grouped.items():
        assert set(rows) == set(product(TOPOLOGIES, CASES))
        baseline = rows["single", "independent"]
        for kind in TOPOLOGIES:
            row = rows[kind, "independent"]
            assert row["graph_key"] not in vertices
            vertices[row["graph_key"]] = world
            adj = {i: set() for i in range(len(row["tags"]))}
            base_adj = {i: set() for i in adj}
            for a, b in baseline["rules"]:
                base_adj[a].add(b)
            for a, b in row["rules"]:
                adj[a].add(b)
            assert all(bfs(adj, [root]) == bfs(base_adj, [root]) for root in range(4))
            for case in CASES:
                actual = rows[kind, case]
                base_case = rows["single", case]
                assert (actual["slots"], actual["source_ids"], actual["probability_percent"]) == (
                    base_case["slots"], base_case["source_ids"], base_case["probability_percent"])
                assert actual["rules"] == row["rules"]
        for lang, case in product(("en", "uk"), CASES):
            single, diamond, cycle = [prompts[f"{rows[kind, case]['id']}/{lang}"] for kind in TOPOLOGIES]
            assert changed(single, diamond) == changed(diamond, cycle) == 1
        for lang, kind in product(("en", "uk"), TOPOLOGIES):
            original = rows[kind, "independent"]
            renamed = rows[kind, "renamed"]
            assert original["probability_percent"] == renamed["probability_percent"]
            assert [r for _, r in original["slots"]] == [r for _, r in renamed["slots"]]
            assert not set(original["source_ids"]) & set(renamed["source_ids"])
            assert changed(prompts[f"{original['id']}/{lang}"], prompts[f"{renamed['id']}/{lang}"]) == 2
    assert len(grouped) == meta["worlds"]
    assert len(native) == len(grouped) * 3 * 4 * 2
    assert all(row["split"] == "held" for row in native)
    assert len({row["id"] for row in native}) == len(native)
    return {"worlds": len(grouped), "cases": len(key), "bilingual_prompts": len(prompts),
            "native_witness_rows": len(native), "cases_by_independent_reachable_sources": labels,
            "whole_world_reachability_matches": len(grouped),
            "number_of_distinct_topologies_across_worlds": len(vertices),
            "probability_oracle": "enumeration over independent source activations, BFS per assignment"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("data", type=Path)
    args = cli.parse_args()
    print(json.dumps(verify(args.data), indent=2, sort_keys=True))

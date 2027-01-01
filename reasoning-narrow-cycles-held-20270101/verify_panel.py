"""Verify narrow fan-out, matched contrasts and exact labels on held artifacts."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import product
import json
from pathlib import Path

from build_panel import DEPTHS, DIRECTIONS, EVIDENCE, FORMS
from build import digest, graph_key, read_gzip
from verify import cyclic_vertices, oracle, parse


def load(data, files, filename):
    blob = (data / filename).read_bytes()
    rows = read_gzip(blob)
    assert files[filename] == {"rows": len(rows), "sha256": digest(blob)}
    return rows


def degrees(stmts, slot):
    return Counter(args[slot] for args in stmts if args[0] == "r_if")


def verify(data):
    manifest = json.loads((data / "MANIFEST.json").read_text())
    assert manifest["split"] == "held-only"
    files = manifest["files"]
    formal, natural, key = [load(data, files, f"{name}.jsonl.gz")
                            for name in ("held_narrow", "held-input", "held-key")]
    assert all(set(row) == {"id", "prompt"} for row in natural)
    prompts = {row["id"]: row["prompt"] for row in natural}
    assert len(prompts) == len(natural) == len(set(prompts.values()))
    assert [row["id"] for row in key] == [row["id"] for row in formal]
    assert set(prompts) == {row["id"] + "/" + lang for row, lang in product(formal, ("en", "uk"))}
    groups, owners, tasks = defaultdict(dict), {}, set()
    evidence_labels, query_cycle_labels, cyclic_rows = Counter(), Counter(), 0
    max_out, max_in = 0, 0
    for row, gold in zip(formal, key, strict=True):
        assert row["split"] == "held" and row["subject"] == "logic"
        assert gold == {field: row[field] for field in (
            "id", "world_id", "topology", "evidence", "direction", "cycle_length", "answer")}
        stmts, query, answer = parse(row["formal"])
        assert row["answer"] == answer == oracle(stmts, query)
        identity = tuple(sorted(stmts)), query
        assert identity not in tasks
        tasks.add(identity)
        world, form, direction, evidence = (row[k] for k in ("world_id", "topology", "direction", "evidence"))
        edges = [(a, b) for op, a, b in stmts if op == "r_if"]
        assert len(edges) == len(set(edges)) and graph_key(edges) == row["graph_key"]
        assert owners.setdefault(row["graph_key"], (world, form)) == (world, form)
        cycle = cyclic_vertices(stmts)
        assert len(cycle) == (row["cycle_length"] if form == "ring" else 0)
        cyclic_rows += bool(cycle)
        if query[1] in cycle:
            query_cycle_labels[answer] += 1
        out, inc = max(degrees(stmts, 1).values()), max(degrees(stmts, 2).values())
        assert out == 2 and inc <= 2
        max_out, max_in = max(out, max_out), max(inc, max_in)
        assert (form, direction, evidence) not in groups[world]
        groups[world][form, direction, evidence] = row, stmts, query
        evidence_labels[evidence, answer] += 1
    assert len(groups) == manifest["worlds"] and len(owners) == 2 * len(groups)
    by_depth, answer_flips = Counter(), Counter()
    for pairs in groups.values():
        assert set(pairs) == set(product(FORMS, DIRECTIONS, EVIDENCE))
        by_depth[pairs["ring", "forward", "seeded"][0]["cycle_length"]] += 1
        for direction, evidence in product(DIRECTIONS, EVIDENCE):
            ring, left, query = pairs["ring", direction, evidence]
            cut, right, cut_query = pairs["cut", direction, evidence]
            edits = [(a, b) for a, b in zip(left, right, strict=True) if a != b]
            assert query == cut_query and len(edits) == 1
            a, b = edits[0]
            assert a[0] == "r_if" and a[:2] == b[:2] and degrees(left, 1) == degrees(right, 1)
            change = ring["answer"] != cut["answer"]
            assert change == (evidence == "seeded")
            answer_flips[evidence] += change
            for lang in ("en", "uk"):
                p, q = [prompts[row["id"] + "/" + lang].splitlines() for row in (ring, cut)]
                assert p[-1] == q[-1]
                assert sum(a != b for a, b in zip(p, q, strict=True)) == 1
        for form, direction in product(FORMS, DIRECTIONS):
            seed, originals, goal = pairs[form, direction, "seeded"]
            for evidence in ("off_person", "detached"):
                foil, changed, foil_goal = pairs[form, direction, evidence]
                edits = [(a, b) for a, b in zip(originals, changed, strict=True) if a != b]
                assert goal == foil_goal and len(edits) == 1 and foil["answer"] == "unknown"
                a, b = edits[0]
                assert a[0] == b[0] == ("r_fact" if direction == "forward" else "r_not")
                assert (a[1] != b[1], a[2] != b[2]) == (evidence == "off_person", evidence == "detached")
                for lang in ("en", "uk"):
                    p, q = [prompts[row["id"] + "/" + lang].splitlines() for row in (seed, foil)]
                    assert p[-1] == q[-1]
                    assert sum(a != b for a, b in zip(p, q, strict=True)) == 1
    assert set(by_depth) == set(DEPTHS) and len(set(by_depth.values())) == 1
    return dict(worlds_by_cycle_length=by_depth, formal_rows=len(formal), bilingual_prompts=len(natural),
                max_implication_outdegree=max_out, max_implication_indegree=max_in,
                cyclic_rows=cyclic_rows, query_on_cycle_labels=query_cycle_labels,
                labels=Counter(row["answer"] for row in formal),
                labels_by_evidence={f"{kind}/{label}": count for (kind, label), count in evidence_labels.items()},
                ring_to_cut_answer_flips=answer_flips,
                oracle="exhaustive truth-table filtering over complete Boolean valuations")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("data", type=Path)
    args = cli.parse_args()
    print(json.dumps(verify(args.data), indent=2, sort_keys=True))

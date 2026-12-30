"""Verify changed query spans and decide both polarities via Horn satisfiability."""
from collections import Counter
import gzip
import json
from pathlib import Path
import runpy

from build import SOURCE_COMMIT, SOURCE_MANIFEST, digest, load_source

HOME = Path(__file__).resolve().parent
BASE = HOME.parent / "reasoning-g3-unseen-wording-20261230"
parse = runpy.run_path(str(BASE / "verify.py"))["parse"]


def sat(statements, who, goal, query_positive):
    """Separate positive implications from negative constraints."""
    facts = set()
    positive, forbidden = [], []
    for op, args in statements:
        if op == "r_fact" and args["who"] == who:
            facts.add(args["trait"])
        elif op == "r_if":
            positive.append((args["trait"], args["trait2"]))
        elif op == "r_ifnot":
            forbidden.append((args["trait"], args["trait2"]))
        elif op != "r_fact":
            raise ValueError(f"unsupported slot {op}")
    if query_positive:
        facts.add(goal)
    while True:
        reached = facts | {b for a, b in positive if a in facts}
        if reached == facts:
            break
        facts = reached
    if not query_positive and goal in facts:
        return False
    return not any(a in facts and b in facts for a, b in forbidden)


def verify(directory):
    manifest = json.loads((directory / "MANIFEST.json").read_bytes())
    assert manifest["source_commit"] == SOURCE_COMMIT and manifest["source_manifest_sha256"] == SOURCE_MANIFEST
    assert manifest["eval_only"] and manifest["new_worlds"] == 0
    def checked(name):
        blob = (directory / name).read_bytes()
        pin = manifest["files"][name]
        assert digest(blob) == pin["sha256"]
        records = list(map(json.loads, gzip.decompress(blob).splitlines()))
        assert len(records) == pin["rows"] == len({r["id"] for r in records})
        return records

    originals = load_source(BASE / "data")
    cells, worlds, all_ids = Counter(), set(), set()
    for name, prior in originals.items():
        rows = checked(name)
        model = checked(name.replace(".jsonl.gz", "-input.jsonl.gz"))
        assert model == [{k: r[k] for k in ("id", "prompt")} for r in rows]
        assert manifest["files"][name]["source_order_sha256"] == digest(
            "".join(r["id"] + "\n" for r in prior).encode()
        )
        for old, new in zip(prior, rows, strict=True):
            assert new["id"] == old["id"] + "/swap" and new["pair_id"] == new["original_id"] == old["id"]
            assert new["id"] not in all_ids
            all_ids.add(new["id"])
            changes = {"id", "prompt", "question", "question_end", "formal", "answer", "proof_depth"}
            assert all(old[k] == new[k] for k in old.keys() - changes)
            assert new["original_proof_depth"] == old["proof_depth"] and new["proof_depth"] is None
            assert new["answer"] == "unknown" and old["answer"] in ("true", "false")
            start, old_end, new_end = old["statement_ends"][-1], old["question_end"], new["question_end"]
            a, b = old["prompt"].encode(), new["prompt"].encode()
            assert a[:start] == b[:start] and a[old_end:] == b[new_end:]
            old_st, old_who, old_goal, _ = parse(old)
            new_st, new_who, new_goal, _ = parse(new)
            assert old_st == new_st and old_goal == new_goal and old_who != new_who
            original_name, alternate_name = old_who.encode(), new_who.encode()
            assert a[start:old_end].count(original_name) == 1
            assert a[start:old_end].replace(original_name, alternate_name, 1) == b[start:new_end]
            assert new["question"] == ["q_logic", {"who": new_who, "trait": old_goal}]
            assert old["formal"].rsplit("; ", 1)[0] == new["formal"].rsplit("; ", 1)[0]
            assert new["formal"].rsplit("; ", 1)[1] == f"q_logic({new_who}, {old_goal}) => unknown."
            assert {f["who"] for op, f in new_st if op == "r_fact"} == {old_who, new_who}
            assert tuple(sat(old_st, old_who, old_goal, pos) for pos in (True, False)) == (
                old["answer"] == "true", old["answer"] == "false"
            )
            assert all(sat(new_st, new_who, new_goal, pos) for pos in (True, False))
            worlds.add(old["world_id"])
            cells[old["wording"]["language"], old["sign"], old["style"]] += 1
    assert len(cells) == 12 and set(cells.values()) == {192}
    return {"worlds": len(worlds), "pairs": len(all_ids), "swapped_unknown": len(all_ids),
            "unchanged_premise_pairs": len(all_ids),
            "query_blind_focus_sign_original_hits": len(all_ids),
            "query_blind_focus_sign_swapped_hits": 0,
            "query_blind_focus_sign_complete_pairs": 0}


if __name__ == "__main__":
    print(json.dumps(verify(HOME / "data"), indent=2, sort_keys=True))

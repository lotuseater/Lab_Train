from collections import defaultdict
from pathlib import Path
import random
import re
import tempfile
import unittest

from build import CATALOG_FILES, HERE, build_catalog, build, models, read, score


class TollensTest(unittest.TestCase):
    def test_catalog_payloads(self):
        data = HERE / "data"
        with tempfile.TemporaryDirectory() as temporary:
            out = Path(temporary)
            build_catalog(out)
            for path in out.iterdir():
                self.assertEqual(path.read_bytes(), (data / path.name).read_bytes(), path.name)
            for alias, original in CATALOG_FILES.items():
                self.assertEqual((out / alias).read_bytes(), (data / original).read_bytes())
        dev = list(read(data / "dev.jsonl.gz"))
        frozen = [r for name in CATALOG_FILES.values() for r in read(data / name)]
        self.assertFalse({r["id"] for r in dev} & {r["id"] for r in frozen})
        groups = defaultdict(list)
        for row in dev:
            groups[row["group_id"]].append(row)
        self.assertEqual(len(dev), 1302)
        self.assertFalse({r["world_id"] for r in dev} & {r["world_id"] for r in frozen})
        self.assertEqual({r["depth"] for r in dev}, {1, 2, 3, 4, 5})
        self.assertTrue(all(len(g) == 2 and {r["answer"] for r in g} == {"false", "unknown"}
                            for g in groups.values()))

    def test_independent_cnf(self):
        rng = random.Random(5051)
        literals = [(a, b) for a in "ABC" for b in (False, True)]
        for _ in range(128):
            clauses = [tuple(rng.sample(literals, rng.randint(1, 3))) for _ in range(rng.randrange(10))]
            brute = any(all(any(bool(bits & (1 << "ABC".index(a))) == b for a, b in clause)
                            for clause in clauses) for bits in range(8))
            self.assertEqual(models(clauses), brute)

    def test_exact_rebuild(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            build(out)
            for file in out.iterdir():
                self.assertEqual(file.read_bytes(), (HERE / "data" / file.name).read_bytes(), file.name)

    def test_pairs_and_path_control_shortcut(self):
        held = list(read(HERE / "data/held-key.jsonl.gz"))
        controls = list(read(HERE / "data/path-control-key.jsonl.gz"))
        groups = defaultdict(set)
        by_id = {r["id"]: r for r in held}
        for row in held:
            groups[row["group_id"]].add(row["answer"])
        self.assertEqual(len(groups), 240)
        self.assertTrue(all(v == {"false", "unknown"} for v in groups.values()))
        self.assertEqual(len(controls), 97)
        for row in controls:
            denial = by_id[row["matched_denial_id"]]
            self.assertEqual(denial["question"], row["question"])
            self.assertEqual(denial["statements"][-1], row["statements"][-1])
            self.assertEqual(len(denial["statements"]), len(row["statements"]))
            self.assertEqual(sorted(re.findall(r"\w+|[^\w\s]", denial["prompt"])),
                             sorted(re.findall(r"\w+|[^\w\s]", row["prompt"])))
        all_rows = held + controls
        shortcut = [dict(id=r["id"], answer="unknown" if r["family"] == "affirmed" else "false")
                    for r in all_rows]
        report = score(all_rows, shortcut)
        self.assertEqual(report["sign_pairs"]["complete"], 240)
        self.assertEqual(report["path_pairs"]["complete"], 0)
        exact = [dict(id=r["id"], answer=r["answer"]) for r in all_rows]
        self.assertEqual(score(all_rows, exact)["path_pairs"]["complete"], 97)

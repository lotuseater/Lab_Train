from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
import tempfile
import unittest

from build import CATALOG_FILES, HERE, build_catalog, MARGIN, build, distance, read, score


class ChanceEvidenceBankTest(unittest.TestCase):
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
        self.assertEqual(len(dev), 1596)
        self.assertFalse({w for r in dev for w in r["source_worlds"]}
                         & {w for r in frozen for w in r["source_worlds"]})
        for group in groups.values():
            self.assertEqual(len(group), 8 if group[0]["family"] == "independent-roots" else 2)
            self.assertTrue(all(distance(Fraction(r["exact"])) >= MARGIN for r in group))

    def test_deterministic_sources_and_payloads(self):
        with tempfile.TemporaryDirectory() as temporary:
            out = Path(temporary)
            build(out)
            for file in out.iterdir():
                self.assertEqual(file.read_bytes(), (HERE / "data" / file.name).read_bytes(), file.name)

    def test_source_split_balance_and_observation_clamps(self):
        data = HERE / "data"
        seen = defaultdict(set)
        paired = defaultdict(list)
        for split, name in (("train", "train.jsonl.gz"), ("held", "held-key.jsonl.gz")):
            counts = Counter()
            for row in read(data / name):
                seen[split].update(row["source_worlds"])
                self.assertGreaterEqual(distance(Fraction(row["exact"])), MARGIN)
                prompt = row["prompt"].encode()
                self.assertEqual(prompt[row["question_end"]:], b"\nAnswer:")
                self.assertEqual(len(row["statement_ends"]), len(row["statements"]))
                self.assertEqual(len(row["wording"]["templates"]), len(row["statements"]))
                counts[row["family"], row["depth"]] += 1
                if row["family"] == "independent-roots":
                    asked = row["question"][1]["x"]
                    paired[split, row["group_id"], asked].append(row)
            for family in ("backward", "causal", "independent-roots"):
                self.assertEqual(len({counts[family, d] for d in (1, 2, 3)}), 1)
        self.assertFalse(seen["train"] & seen["held"])
        for rows in paired.values():
            self.assertEqual(len(rows), 4)
            ask = rows[0]["question"][1]["x"]
            second_base = [v["x"] for slot, v in rows[0]["statements"] if slot == "ch_base"][1]
            branch = int(ask == second_base)
            relevant = defaultdict(set)
            for row in rows:
                relevant[row["state_polarities"][branch]].add(row["exact"])
            self.assertEqual(len(relevant), 2)
            self.assertTrue(all(len(x) == 1 for x in relevant.values()))

    def test_whole_response(self):
        rows = list(read(HERE / "data/held-key.jsonl.gz"))
        predictions = [dict(id=r["id"], answer=r["answer"].replace(" percent", "%")) for r in rows]
        good = score(rows, predictions)
        self.assertEqual(good["rows"]["all"]["correct"], 684)
        self.assertEqual(good["groups"]["independent-roots"]["complete"], 30)
        predictions[0]["answer"] += " extra claim"
        self.assertEqual(score(rows, predictions)["rows"]["all"]["correct"], 683)
        with self.assertRaises(ValueError):
            score(rows, predictions + [predictions[0]])

from collections import Counter, defaultdict
from itertools import combinations, product
from pathlib import Path
import re
import tempfile
import unittest

from build import build
from score import fields, read, score

DATA = Path(__file__).resolve().parent / "data"


def answers(keys):
    for row in keys:
        graph = row["stations"]
        if row["count"]:
            assignment = next(
                choice
                for choice in product(*graph.values())
                if len(set(choice)) == len(graph)
            )
            proof = " ".join(f"{s}={v}" for s, v in zip(graph, assignment))
        else:
            proof = next(
                " ".join(subset)
                for size in range(1, len(graph) + 1)
                for subset in combinations(graph, size)
                if len({v for station in subset for v in graph[station]}) < size
            )
        yield {
            "id": row["id"],
            "answer": f'{row["count"]}\n{" ".join(row["candidates"]) or "-"}\n{proof}',
        }


class VolunteerAssignmentTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keys = list(read(DATA / "held-key.jsonl.gz"))
        cls.inputs = {row["id"]: row for row in read(DATA / "held-input.jsonl.gz")}

    def test_frozen_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            build(Path(tmp))
            for artifact in DATA.iterdir():
                self.assertEqual(
                    artifact.read_bytes(), (Path(tmp) / artifact.name).read_bytes()
                )

    def test_matched_shortcut_control(self):
        pairs = defaultdict(list)
        for key in self.keys:
            pairs[key["world_id"], key["language"]].append(key)
            self.assertEqual(self.inputs[key["id"]].keys(), {"id", "prompt"})
        self.assertEqual(len(pairs), 192)
        strata = Counter()
        for a, b in pairs.values():
            self.assertEqual(a["stratum"], b["stratum"])
            strata[a["stratum"], a["language"]] += 1
            left, right = a["stations"], b["stations"]
            self.assertEqual(
                {s: len(v) for s, v in left.items()},
                {s: len(v) for s, v in right.items()},
            )
            self.assertEqual(
                Counter(sum(left.values(), [])), Counter(sum(right.values(), []))
            )
            self.assertEqual(sum(len(set(left[s]) ^ set(right[s])) for s in left), 4)
            for key in (a, b):
                self.assertIn(key["id"], self.inputs)
            self.assertEqual(
                *(
                    Counter(
                        re.findall(r"\w+|[^\w\s]", self.inputs[row["id"]]["prompt"])
                    )
                    for row in (a, b)
                )
            )
            self.assertNotEqual(
                (a["count"], a["candidates"]), (b["count"], b["candidates"])
            )
            if a["stratum"] == "feasibility":
                self.assertNotEqual(bool(a["count"]), bool(b["count"]))
            elif a["stratum"] == "count_only":
                self.assertEqual(a["candidates"], b["candidates"])
            else:
                self.assertTrue(a["count"] and b["count"])
                self.assertNotEqual(a["candidates"], b["candidates"])
        self.assertEqual(sorted(strata.values()), [32] * 6)

    def test_whole_response(self):
        predictions = list(answers(self.keys))
        report = score(self.keys, predictions)
        for group in report["by_language_and_stratum"].values():
            self.assertEqual(group["complete_correct"], 64)
            self.assertEqual(group["pairs_complete"], 32)
        for group in report["bilingual_by_stratum"].values():
            self.assertEqual(group["worlds_complete"], 32)
        for key, prediction in zip(self.keys, predictions):
            response = prediction["answer"]
            spoiled = response.rsplit("\n", 1)[0] + "\nS999"
            self.assertEqual(fields(spoiled, key), (True, True, False))
            self.assertEqual(
                fields(response + "\nIgnore the answer above", key),
                (False, False, False),
            )


if __name__ == "__main__":
    unittest.main()

from collections import defaultdict
from pathlib import Path
import re
import tempfile
import unittest

from build import HERE, build, read


class CorrectionPanelTest(unittest.TestCase):
    def test_rebuild_and_pair_invariants(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            build(out)
            for file in out.iterdir():
                self.assertEqual(file.read_bytes(), (HERE / "data" / file.name).read_bytes())
        inputs = {r["id"]: r["prompt"] for r in read(HERE / "data/input.jsonl")}
        pairs = defaultdict(list)
        for key in read(HERE / "data/key.jsonl"):
            pairs[key["group_id"], key["language"]].append(key)
        self.assertEqual(len(pairs), 24)
        for first, second in pairs.values():
            self.assertEqual(
                sorted(re.findall(r"\w+|[^\w\s]", inputs[first["id"]])),
                sorted(re.findall(r"\w+|[^\w\s]", inputs[second["id"]])),
            )
            self.assertEqual(first["time"] == second["time"], first["mode"] == "place")
            self.assertEqual(first["place"] == second["place"], first["mode"] == "time")
            self.assertEqual(first["criteria"][2], second["criteria"][2])

from collections import Counter, defaultdict
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from build import HERE, build, data
from score import score


class SecondDrawTest(unittest.TestCase):
    def test_matching_and_shortcuts(self):
        pairs = defaultdict(dict)
        for p, k in data():
            terms = Counter(re.findall(r"\w+|[^\w\s]", p["prompt"].casefold()))
            pairs[k["world_id"], k["language"], k["direction"]][k["procedure"]] = (
                terms,
                k,
            )
        self.assertEqual(len(pairs), 576)
        for pair in pairs.values():
            a, b = pair["with"], pair["without"]
            self.assertEqual(a[0], b[0])
            self.assertNotEqual(a[1]["answer"], b[1]["answer"])
        keys = {k["id"]: k for _, k in data()}
        for field, expected in (
            ("answer", 1152),
            ("always_replace", 576),
            ("same_ticket", 0),
        ):
            report = score(keys, {i: {"answer": k[field]} for i, k in keys.items()})
            self.assertEqual(report["rows"]["all"]["correct"], expected)
            self.assertEqual(report["complete_worlds"], 144 if field == "answer" else 0)

    def test_rebuild(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            build(out)
            for f in (HERE / "data").iterdir():
                self.assertEqual(f.read_bytes(), (out / f.name).read_bytes())

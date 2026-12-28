from collections import Counter, defaultdict
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from build import HERE, build, rows
from score import score


class InvarianceTest(unittest.TestCase):
    def test_orthogonal_pairs_and_controls(self):
        keys, pairs = {}, defaultdict(dict)
        for p, k in rows():
            keys[k["id"]] = k
            cell = tuple(
                k[f] for f in ("world_id", "language", "direction", "condition")
            )
            bag = Counter(re.findall(r"\w+|[^\w\s]", p["prompt"].casefold()))
            pairs[cell][k["keep"]] = bag, k["answer"]
        self.assertEqual(len(keys), 2048)
        for (_, _, _, condition), group in pairs.items():
            a, b = group[0], group[1]
            self.assertEqual(a[0], b[0])
            self.assertEqual(a[1] != b[1], condition == "changed")
        for field, same, changed in (
            ("answer", 512, 512),
            ("always_replace", 512, 0),
            ("forced_flip", 0, 512),
        ):
            report = score(keys, {i: {"answer": k[field]} for i, k in keys.items()})
            self.assertEqual(report["metrics"]["invariant"]["both_correct"], same)
            self.assertEqual(report["metrics"]["changed"]["both_correct"], changed)

    def test_rebuild(self):
        with TemporaryDirectory() as out:
            target = Path(out)
            build(target)
            for f in (HERE / "data").iterdir():
                self.assertEqual(f.read_bytes(), (target / f.name).read_bytes())

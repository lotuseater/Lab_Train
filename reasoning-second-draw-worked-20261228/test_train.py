from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import HERE, build, enumerate_prompt, examples


class WorkedSecondDrawTest(unittest.TestCase):
    def test_worlds_and_exact_explanations(self):
        groups = defaultdict(list)
        all_rows = list(examples())
        self.assertEqual(len(all_rows), 576)
        for row in all_rows:
            groups[row["group_id"]].append(row)
            first, *_ = row["response"].splitlines()
            matches, total = enumerate_prompt(row["prompt"], row["language"])
            self.assertEqual(Fraction(first), Fraction(matches, total))
            self.assertIn(str(matches), row["response"].splitlines()[-1])
            self.assertIn(str(total), row["response"].splitlines()[-1])
        self.assertEqual(len(groups), 144)
        for rows in groups.values():
            self.assertEqual(Counter(r["language"] for r in rows), {"uk": 2, "en": 2})
            self.assertEqual(len({r["response"].splitlines()[0] for r in rows}), 2)

    def test_manifest_and_training_rebuild(self):
        with TemporaryDirectory() as out:
            target = Path(out)
            build(target)
            for source in (HERE / "data").iterdir():
                self.assertEqual(
                    source.read_bytes(), (target / source.name).read_bytes()
                )

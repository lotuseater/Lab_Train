from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import Schedule, build, event_oracle, minute_oracle, series
from score import minutes, read, score


DATA = Path(__file__).parent/"data"


class ScheduleTests(unittest.TestCase):
    def test_break_end_and_window_end_independently(self):
        x = Schedule(1, 6, 1, 12, 1, 25, ((1, 13),), True)
        self.assertEqual(event_oracle(x), ([1, 13, 25], [13, 25]))
        self.assertEqual(minute_oracle(x, closed_breaks=True), ([1, 13, 25], [25]))
        y = Schedule(1, 6, 1, 12, 1, 25, ((1, 13),), False)
        self.assertEqual(event_oracle(y), ([1, 13], [13]))

    def test_frozen_rebuild(self):
        with TemporaryDirectory() as temp:
            out = Path(temp)
            build(out)
            for path in DATA.iterdir():
                self.assertEqual(path.read_bytes(), (out/path.name).read_bytes())

    def test_invalid_minutes(self):
        self.assertEqual(minutes("—"), [])
        self.assertIsNone(minutes("20 11"))
        self.assertIsNone(minutes("11 11"))
        self.assertIsNone(minutes("08:11"))

    def test_reference_and_missing(self):
        keys = read(DATA/"held-key.jsonl.gz")
        preds = [{"id": k["id"], "answer": "\n".join((str(len(k["allowed"])), series(k["allowed"]), series(k["joint"])))}
                 for k in keys]
        report = score(keys, preds)
        self.assertEqual(report["worlds"]["complete"], 96)
        self.assertTrue(all(result["both_complete"] == 384 for result in report["pairs"].values()))
        self.assertEqual(score(keys, preds[1:])["worlds"]["complete"], 95)


if __name__ == "__main__":
    unittest.main()

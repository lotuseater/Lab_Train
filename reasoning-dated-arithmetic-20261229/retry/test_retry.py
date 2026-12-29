from collections import Counter
import json
import os
from pathlib import Path
import tempfile
import unittest

from build import ARMS, HERE, HELD_PINS, TEXT, build, read, sha


class RetryArmsTest(unittest.TestCase):
    def test_matched_arms_and_unchanged_held(self):
        data = HERE / "data"
        manifest = json.loads((data / "MANIFEST.json").read_text())
        for name, checksum in HELD_PINS.items():
            self.assertEqual(sha(HERE.parent / "data" / name), checksum)
        baseline = list(read(data / "p00.jsonl.gz"))
        active = {}
        for name, (mode, tenths) in ARMS.items():
            path = data / f"{name}.jsonl.gz"
            self.assertEqual(sha(path), manifest["files"][path.name]["sha256"])
            selected = set()
            selected_modes = Counter()
            for original, row in zip(baseline, read(path), strict=True):
                self.assertEqual({k: v for k, v in row.items() if k not in {"response", "treatment"}},
                                 {k: v for k, v in original.items() if k not in {"response", "treatment"}})
                a, b = original["response"].splitlines(), row["response"].splitlines()
                self.assertEqual(a[2], b[2])
                self.assertEqual(a[5:], b[5:])
                if row["treatment"] == "control":
                    self.assertEqual(a, b)
                else:
                    self.assertEqual(mode, row["treatment"])
                    changed = [i for i, (first, second) in enumerate(zip(a, b, strict=True)) if first != second]
                    self.assertEqual(changed, [0, 1] if mode == "stale" else [3, 4])
                    self.assertEqual(b[changed[1]], TEXT[row["language"]][-3] + ".")
                    if mode == "stale":
                        self.assertIn(f"[{row['stale_id']}]", b[0])
                    else:
                        self.assertGreater(row["later_step"], 1)
                    selected.add(row["group_id"])
                    selected_modes[row["mode"]] += 1
            self.assertEqual(len(selected), manifest["matched_worlds"] * tenths // 10)
            self.assertTrue(all(v == 8 * manifest["worlds_per_mode"] * tenths // 10
                                for v in selected_modes.values()))
            active[name] = selected
        self.assertEqual(active["stale-p20"], active["order-p20"])
        self.assertEqual(active["stale-p50"], active["order-p50"])
        self.assertLess(active["stale-p20"], active["stale-p50"])

    @unittest.skipUnless(os.environ.get("RETRY_TOKENIZER"), "set RETRY_TOKENIZER for the frozen rebuild")
    def test_regenerates_exact_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            build(Path(os.environ["RETRY_TOKENIZER"]), out)
            for file in out.iterdir():
                self.assertEqual(sha(file), sha(HERE / "data" / file.name), file.name)


if __name__ == "__main__":
    unittest.main()

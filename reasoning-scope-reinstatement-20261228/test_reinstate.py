import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build, read_facts
from score import encode, read, score, stale_veto

HERE = Path(__file__).parent
DATA = HERE / "data"


class ReinstatementTests(unittest.TestCase):
    def test_frozen_export(self):
        with TemporaryDirectory() as scratch:
            build(Path(scratch))
            for fact in DATA.iterdir():
                self.assertEqual(
                    fact.read_bytes(), (Path(scratch) / fact.name).read_bytes()
                )

    def test_latest_support_and_stale_veto(self):
        keys = read(DATA / "held-key.jsonl.gz")
        perfect = [
            {"id": k["id"], "answer": encode(k["included"], k["total"], k["support"])}
            for k in keys
        ]
        self.assertEqual(score(keys, perfect)["complete_worlds"], 12)
        shortcut = stale_veto(keys, read(DATA / "held-input.jsonl.gz"))
        self.assertEqual(shortcut["rows"]["all"]["support"], 288)
        self.assertEqual(shortcut["rows"]["all"]["complete"], 240)
        self.assertEqual(
            shortcut["middle_late_pairs"]["reinstatement"]["both_correct"], 0
        )
        self.assertEqual(
            shortcut["middle_late_pairs"]["no_reinstatement"]["both_correct"], 48
        )

    def test_span_roles_and_disjoint_positions(self):
        artifact = HERE / "spans" / "held-spans.jsonl.gz"
        manifest = json.loads((HERE / "spans" / "MANIFEST.json").read_text())
        self.assertEqual(
            hashlib.sha256(artifact.read_bytes()).hexdigest(), manifest["spans_sha256"]
        )
        prompts = {r["id"]: r for r in read(DATA / "held-input.jsonl.gz")}
        keys = {r["id"]: r for r in read(DATA / "held-key.jsonl.gz")}
        spans = read(artifact)
        self.assertEqual({r["id"] for r in spans}, set(prompts))
        for row in spans:
            key = keys[row["id"]]
            _, notices, cutoff, ids = read_facts(
                prompts[row["id"]]["prompt"], "held", key["language"]
            )
            notice_table = {n[2]: n for n in notices}
            spans_by_id = {s["directive"]: s for s in row["spans"]}
            self.assertEqual(set(notice_table), set(spans_by_id))
            locations = []
            for directive, element in spans_by_id.items():
                a, b = element["token_span"]
                self.assertTrue(0 <= a < b <= row["prompt_tokens"])
                locations.append((a, b))
                owner, issue, *_ = notice_table[directive]
                expected = (
                    "unrelated"
                    if owner not in ids
                    else (
                        "future"
                        if issue > cutoff
                        else ("current" if directive in key["support"] else "stale")
                    )
                )
                self.assertEqual(element["role"], expected)
            ordered = sorted(locations)
            self.assertTrue(all(l[1] <= r[0] for l, r in zip(ordered, ordered[1:])))


if __name__ == "__main__":
    unittest.main()

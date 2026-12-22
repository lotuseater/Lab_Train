"""Checks of vision-question-evidence-v1: bytes, answers, evidence and splits. Standard library only."""
import hashlib
import json
import unittest
from pathlib import Path

import generator as g

HERE = Path(__file__).resolve().parent


def rows():
    return [json.loads(line) for line in (HERE / "train.jsonl").read_text().splitlines()]


class Candidate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = rows()
        cls.manifest = json.loads((HERE / "manifest.json").read_text())

    def test_manifest_pins_payload_and_generator(self):
        self.assertEqual(self.manifest["files"]["train.jsonl"], hashlib.sha256((HERE / "train.jsonl").read_bytes()).hexdigest())
        self.assertEqual(self.manifest["generator_sha256"], hashlib.sha256((HERE / "generator.py").read_bytes()).hexdigest())
        self.assertEqual(self.manifest["rows"], len(self.rows))

    def test_sample_renders_to_stored_digests(self):
        for r in self.rows[::97]:
            m = r["input"]["media"]
            data = g.render_image(m) if m["kind"] == "image" else b"".join(g.render_clip(m))
            self.assertEqual(hashlib.sha256(data).hexdigest(), r["input"]["media_sha256"], r["id"])

    def test_answers_follow_the_scene(self):
        for r in self.rows:
            m, a = r["input"]["media"], r["target"]["answer"]
            if r["task"] == "colour":
                self.assertEqual(a, m["square_colour"])
            elif r["task"] == "presence":
                asked = r["audit"]["asked"]
                self.assertIn(asked, r["input"]["question"])
                self.assertEqual(a, "yes" if m["square"] is not None and m["square_colour"] == asked else "no")
                if a == "no" and m["square"] is not None:
                    self.assertNotEqual(m["square_colour"], asked)
            elif r["task"] == "side":
                self.assertEqual(a, "left" if m["square"][0] + g.SQUARE / 2 < g.IMAGE / 2 else "right")
            elif r["task"] == "clip_colour":
                self.assertEqual(a, m["colour"])
            elif r["task"] == "clip_when":
                self.assertEqual(a, g.WHEN[m["event_shot"]])
                b = m["shot_bounds"]
                shot = 0 if m["event_frame"] < b[0] else 1 if m["event_frame"] < b[1] else 2
                self.assertEqual(shot, m["event_shot"])
                self.assertLess(m["event_frame"] + 2, b[shot] if shot < 2 else g.FRAMES, "the event stays in its shot")

    def test_presence_is_balanced_with_look_alikes(self):
        p = [r for r in self.rows if r["task"] == "presence"]
        kinds = {}
        for r in p:
            kinds[r["audit"]["absent_kind"]] = kinds.get(r["audit"]["absent_kind"], 0) + 1
        self.assertEqual(kinds, {None: 600, "other_colour": 300, "no_square": 300})

    def test_evidence_cells_hold_the_square(self):
        for r in self.rows[::61]:
            m, e = r["input"]["media"], r["evidence"]
            if not e["cells"]:
                self.assertIsNone(e["square_xywh"]); continue
            side = m["side"]
            if m["kind"] == "image":
                pix, rgb = g.render_image(m), g.COLOURS[m["square_colour"]]
            else:
                pix, rgb = g.render_clip(m)[e["frames"][0]], g.COLOURS[m["colour"]]
            grid, colour, found = side // g.CELL, bytes(rgb), set()
            for y in range(side):
                for x in range(side):
                    if pix[(y * side + x) * 3:(y * side + x) * 3 + 3] == colour:
                        found.add((y // g.CELL) * grid + x // g.CELL)
            self.assertEqual(found, set(e["cells"]), r["id"])

    def test_splits_are_group_disjoint_and_held_out_wording_is_unseen(self):
        by_group = {}
        for r in self.rows:
            by_group.setdefault(r["group"], set()).add(r["split"])
        self.assertTrue(all(len(s) == 1 for s in by_group.values()))
        train_questions = {r["input"]["question"] for r in self.rows if r["split"] == "train"}
        for r in self.rows:
            if r["split"] == "check_wording":
                self.assertEqual(r["audit"]["wording"], 3)
                self.assertNotIn(r["input"]["question"], train_questions)

    def test_no_duplicate_media_across_groups(self):
        seen = {}
        for r in self.rows:
            seen.setdefault(r["input"]["media_sha256"], set()).add(r["group"])
        self.assertTrue(all(len(v) == 1 for v in seen.values()))


if __name__ == "__main__":
    unittest.main()

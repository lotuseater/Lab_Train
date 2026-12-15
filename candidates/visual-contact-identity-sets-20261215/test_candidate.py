#!/usr/bin/env python3
import hashlib
import json
from pathlib import Path
import unittest

import generator


class Candidate(unittest.TestCase):
    def test_exact_payload_and_manifest(self):
        manifest = json.loads(Path("manifest.json").read_bytes())
        data = Path("train.jsonl").read_bytes()
        self.assertEqual(data, generator.serialized())
        self.assertEqual(hashlib.sha256(data).hexdigest(), manifest["files"]["train.jsonl"])
        self.assertEqual(hashlib.sha256(Path("generator.py").read_bytes()).hexdigest(),
                         manifest["generator_sha256"])

    def test_unique_set_supervision(self):
        rows = generator.build()
        self.assertEqual(len(rows), 480)
        self.assertEqual(len({row["id"] for row in rows}), 480)
        self.assertEqual(len({row["audit"]["pixel_sha256"] for row in rows}), 480)
        symmetric = [row for row in rows if row["audit"]["cue_family"] == "symmetric"]
        cued = [row for row in rows if row["audit"]["cue_family"] == "size"]
        self.assertEqual((len(symmetric), len(cued)), (160, 320))
        self.assertTrue(all(row["target"]["acceptable_identity_transitions"]
                            == ["bounce", "pass"] for row in symmetric))
        self.assertTrue(all(len(row["target"]["acceptable_identity_transitions"]) == 1
                            for row in cued))

    def test_pixels_and_contact(self):
        for row in generator.build():
            raw = generator.decode(row["input"]["pixels"])
            self.assertEqual(hashlib.sha256(raw).hexdigest(), row["audit"]["pixel_sha256"])
            frames = []
            stride = generator.WIDTH*generator.HEIGHT
            for tick in range(generator.FRAMES):
                plane = raw[tick*stride:(tick+1)*stride]
                frames.append({(i % generator.WIDTH, i // generator.WIDTH)
                               for i, value in enumerate(plane) if value})
            counts = [len(generator.components(frame)) for frame in frames]
            self.assertEqual(counts.count(1), row["audit"]["contact_frames"])
            self.assertEqual((counts[0], counts[-1]), (2, 2))


if __name__ == "__main__":
    unittest.main()

"""Full-bank checks use the authenticated repository mirror. No model or network required."""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

import build
import worked


class BuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.out = Path(cls.tmp.name) / "export"
        cls.report = build.verified(cls.out)

    def test_refuse_existing_output(self):
        with self.assertRaises(FileExistsError):
            build.verified(self.out)

    def test_replay_and_compressed_mirrors(self):
        self.assertEqual(self.report, json.loads((build.HERE / "REPORT.json").read_bytes()))
        build.check_mirror(self.report)
        for name in ("supplement", "checked"):
            bank = self.out / name
            rows = (bank / "rows-00000.jsonl").read_bytes()
            manifest = json.loads((bank / "MANIFEST.json").read_bytes())
            self.assertEqual(sha256(rows).hexdigest(), manifest["sha256"]["rows-00000.jsonl"])
            self.assertEqual(manifest, self.report[name])
        self.assertEqual(self.report["checked"]["split_counts"],
                         {"train": 33442, "dev-select": 1200, "dev-unseen": 413})

    def test_selection_and_provenance(self):
        with gzip.open(worked.SOURCE / "rows-00000.jsonl.gz", "rb") as f:
            source = {r["id"]: (r, raw) for raw in f for r in (json.loads(raw),)}
        removed = list(map(json.loads, (self.out / "excluded.jsonl").read_bytes().splitlines()))
        clusters = {r["cluster"] for r in removed}
        self.assertEqual(Counter(x["reason"] for x in removed), {"matching_calculation": 1210, "same_cluster": 44})
        self.assertEqual({x["id"] for x in removed}, {k for k, (r, _) in source.items() if r["cluster"] in clusters})
        self.assertTrue(all(source[x["id"]][0]["split"] == "train" for x in removed))
        ids = []
        rewrites = 0
        with (self.out / "checked" / "rows-00000.jsonl").open("rb") as rows:
            for raw in rows:
                row = json.loads(raw)
                key = row.get("parent_id", row["id"])
                old, original = source[key]
                ids.append(key)
                if "parent_id" not in row:
                    self.assertEqual(raw, original)
                    continue
                rewrites += 1
                self.assertEqual(old["split"], "train")
                self.assertEqual(row["parent_question_sha256"], old["question_sha256"])
                self.assertEqual(row["question_sha256"], worked.prompt_hash(row["prompt"]))
                self.assertEqual(row["id"], "checked/" + row["question_sha256"])
                for field in old.keys() - {"id", "prompt", "question_sha256"}:
                    self.assertEqual(row[field], old[field])
                self.assertNotEqual(row["prompt"], old["prompt"])
                if old["family"] == "chance-conditioning":
                    self.assertIn("Відомо, що", row["prompt"])
                else:
                    self.assertRegex(row["prompt"], "last line|останньому рядку")
            self.assertEqual(rewrites, 7822)
            self.assertEqual(ids, [k for k, (r, _) in source.items() if r["cluster"] not in clusters])

    def test_controls_split_and_model_boundary(self):
        control = {}
        for split, dest in build.CONTROLS.items():
            with (self.out / (split + ".jsonl")).open("rb") as rows:
                for r in map(json.loads, rows):
                    self.assertEqual(r["split"], split)
                    self.assertNotIn(r["id"], control)
                    control[r["id"]] = r["problem"], r["answer"], dest, r["group_id"]
        with (self.out / "supplement" / "rows-00000.jsonl").open("rb") as rows:
            for r in map(json.loads, rows):
                self.assertFalse(r.keys() & {"answer_exact", "problem", "variant", "group_id"})
                self.assertEqual(control.pop(r["id"]), (r["prompt"].rstrip("\n"), r["answer"], r["split"], r["cluster"]))
        self.assertFalse(control)

    def test_corruptions_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "MANIFEST.json").write_bytes((worked.SOURCE / "MANIFEST.json").read_bytes())
            (root / "rows-00000.jsonl.gz").write_bytes(gzip.compress(b""))
            with self.assertRaisesRegex(ValueError, "payload"):
                worked.load(root)
        r = dict(id="a", split="train", cluster="x", lang="uk", prompt=" Ї ", answer="A")
        for other in (dict(r, id="b", prompt="і\u0308"), dict(r, id="b", split="public_dev"),
                      dict(r, id="b", split="dev-select", prompt="B"), dict(r, prompt="B")):
            with self.assertRaises(ValueError):
                build.validate([r, other])
        with self.assertRaisesRegex(ValueError, "reference"):
            worked.check_fld(dict(prompt="fact1: X", answer="fact2 -> hypothesis; __PROVED__"))

    def test_answer_format_does_not_depend_on_target(self):
        row = dict(prompt="What is the distance? Give only the number as your answer.",
                   writer=worked.SPATIAL, family="sp-distance", answer="4 + 5 = 9\n9", lang="en")
        self.assertEqual(worked.format_prompt(row), worked.format_prompt(dict(row, answer="3\nnorth")))
        self.assertEqual(worked.format_prompt(row), "What is the distance? Show your steps. On the last line write only the number.\n")

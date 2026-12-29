from pathlib import Path
import tempfile
import unittest

from build import HERE, build, read


class TwinProjectionTest(unittest.TestCase):
    def test_frozen_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            build(out)
            for path in out.iterdir():
                self.assertEqual(path.read_bytes(), (HERE / "data" / path.name).read_bytes())

    def test_alias_and_ambiguity_are_separate(self):
        data = HERE / "data"
        inputs = {row["id"]: row for row in read(data / "held-input.jsonl.gz")}
        keys = {row["id"]: row for row in read(data / "held-key.jsonl.gz")}
        for split in ("resolved", "unresolved"):
            for row in read(data / f"b2-held-{split}.jsonl.gz"):
                identity = row["id"]
                raw = row["prompt"].encode()
                self.assertEqual(inputs[identity], {"id": identity, "prompt": row["prompt"]})
                key = keys[identity]
                mention = key["mention_entity"][0]
                start = mention["start_byte"]
                end = mention["end_byte"]
                self.assertEqual(raw[start:end].decode(), mention["text"])
                self.assertEqual(raw[row["question_end"]:], b"\nAnswer:")
                self.assertEqual(raw[row["statement_ends"][-2]:start], b"\n")
                if row["arm"] in {"same_name_alias", "qualified_role"}:
                    expected = [mention["text"], len(row["statement_ends"]) - 1,
                                key["entities"][mention["entity_id"]]]
                    self.assertEqual(row["alias"], [expected])
                    self.assertEqual(row["formal"], key["possible_records"][0]["formal"])
                else:
                    self.assertEqual(row["alias"], [])
                if split == "unresolved":
                    self.assertIsNone(mention["entity_id"])
                    self.assertEqual(row["answer"], "unknown")
                    self.assertEqual(len({r["answer"] for r in key["possible_records"]}), 2)

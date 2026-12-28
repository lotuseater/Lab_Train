import json
import tempfile
import unittest
from pathlib import Path

from panel import build, check_overlap, load, make_rows, score


class RetentionTests(unittest.TestCase):
    def test_split_artifacts_and_rebuild(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            build(out / "one")
            build(out / "two")
            for file in (out / "one").iterdir():
                self.assertEqual(file.read_bytes(), (out / "two" / file.name).read_bytes())
            inputs = list(load(out / "one" / "input.jsonl"))
            keys = list(load(out / "one" / "key.jsonl"))
            self.assertEqual([row["id"] for row in inputs], [row["id"] for row in keys])
            self.assertEqual(len(inputs), 96)
            self.assertEqual(len({row["group_id"] for row in keys}), 24)
            self.assertTrue(all(set(row) == {"id", "prompt"} for row in inputs))

    def test_scoring(self):
        _, keys = make_rows(Path("cases.tsv"))
        complete = [{"id": row["id"], "answer": "\n“" + row["answer"] + "”."} for row in keys]
        scorecards = score(keys, complete)
        self.assertEqual(scorecards["rows"]["overall"]["right"], 96)
        self.assertEqual(scorecards["both_variants_and_languages"], 24)
        base = {(row["group_id"], row["language"]): row["answer"] for row in keys if row["variant"] == "a"}
        copies = [{"id": row["id"], "answer": base[row["group_id"], row["language"]]} for row in keys]
        scorecards = score(keys, copies)
        self.assertEqual(scorecards["rows"]["overall"]["right"], 48)
        self.assertEqual(scorecards["both_variants_and_languages"], 0)
        self.assertEqual(score(keys, complete[:-1])["missing"], 1)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            score(keys, complete + complete[:1])

    def test_overlap_finds_an_exact_and_a_copied_span(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            build(out)
            first = next(load(out / "input.jsonl"))
            (out / "source.jsonl").write_text(json.dumps({"prompt": first["prompt"]}) + "\n")
            result = check_overlap(out / "input.jsonl", [("example", out / "source.jsonl")])
            self.assertEqual(result["example"]["exact_prompt_matches"], 1)
            self.assertEqual(result["example"]["rows_sharing_a_13_word_window"], 1)


if __name__ == "__main__":
    unittest.main()

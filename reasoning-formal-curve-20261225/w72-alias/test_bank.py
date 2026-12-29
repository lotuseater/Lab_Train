"""Verify alias links from exported byte offsets and recover the exact control."""

from collections import Counter
import re
import tempfile
import unittest
from pathlib import Path

from build import FIXED, HERE, SOURCE, W72, run

ROLE = r"(?:the [a-z]+)"
ALIAS = r"(?:called [A-Z][a-z]+|" + ROLE + r")"
ANCHOR = re.compile(r"\b([A-Za-z]+) \((" + ALIAS + r")\)")


def segments(row):
    cuts = [0, *row["statement_ends"], row["question_end"]]
    raw = row["prompt"].encode("utf-8")
    expected = [""] + [" "] * (len(cuts) - 3) + ["\n"]
    assert raw[cuts[-1] :] == b"\nAnswer:"
    result = []
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        value = raw[a:b].decode("utf-8")
        assert value.startswith(expected[i])
        result.append(value[len(expected[i]) :])
    return result


def unbind(row, original):
    by_index = {}
    for mention, index, person in row["alias"]:
        if index in by_index:
            raise ValueError("more than one replaced mention for a statement")
        by_index[index] = mention, person
    restored = []
    called = {}
    links = set()
    for i, sentence in enumerate(segments(row)[:-1]):
        if i in by_index:
            mention, person = by_index[i]
            normalized = (
                mention if not mention.startswith("The ") else "t" + mention[1:]
            )
            if called.get(normalized) != person:
                raise ValueError("mention has no unique earlier anchor")
            pattern = r"(?<!\w)" + re.escape(mention) + r"(?!\w)"
            sentence, n = re.subn(pattern, person, sentence)
            if n != 1:
                raise ValueError("target surface not unique")
            links.add(normalized)
        for match in ANCHOR.finditer(sentence):
            who, full = match.groups()
            alias = full.removeprefix("called ")
            if alias in called or who in called.values():
                raise ValueError("duplicate anchor")
            called[alias] = who
        restored.append(ANCHOR.sub(r"\1", sentence))
    if set(called) != links or len(by_index) != len(row["alias"]):
        raise ValueError("unused or invalid alias anchors")
    question = segments(row)[-1]
    expected = segments(original)
    return restored + [question], expected


class AliasBank(unittest.TestCase):
    def test_full_alias_round_trip_and_control(self):
        stats = Counter()
        count = 0
        for row, original in zip(
            W72.read(HERE / "train.jsonl.gz"),
            W72.read(SOURCE / "train.jsonl.gz"),
            strict=True,
        ):
            self.assertEqual(set(row) - set(original), {"alias"})
            self.assertEqual(set(original) - set(row), set())
            for k in set(original) - {"prompt", "statement_ends", "question_end"}:
                self.assertEqual(row[k], original[k])
            if row["subject"] == "ahead":
                self.assertEqual(
                    {k: v for k, v in row.items() if k != "alias"}, original
                )
            actual, expected = unbind(row, original)
            self.assertEqual(actual, expected)
            stats[row["subject"]] += len(row["alias"])
            count += 1
        self.assertEqual(count, 20_000)
        self.assertEqual(stats, Counter(logic=7867, counts=15610, ahead=0))
        self.assertEqual(
            W72.digest(HERE / "train-control.jsonl.gz"),
            W72.digest(SOURCE / "train.jsonl.gz"),
        )
        for split in FIXED:
            name = split + ".jsonl.gz"
            self.assertEqual(W72.digest(HERE / name), W72.digest(SOURCE / name))

    def test_additional_aliased_held_pairs(self):
        train_forms = {r["formal"] for r in W72.read(SOURCE / "train.jsonl.gz")}
        held_control = list(W72.read(HERE / "alias-held-control.jsonl.gz"))
        held_treatment = list(W72.read(HERE / "alias-held.jsonl.gz"))
        # This selection is a subset of the untouched, held-wording w72 baseline.
        original = {r["formal"]: r for r in W72.read(SOURCE / "held_all.jsonl.gz")}
        self.assertGreater(len(held_control), 400)
        for alias, control in zip(held_treatment, held_control, strict=True):
            self.assertEqual(control, original[control["formal"]])
            self.assertNotIn(control["formal"], train_forms)
            for k in set(control) - {"prompt", "statement_ends", "question_end"}:
                self.assertEqual(alias[k], control[k])
            self.assertIn(len(alias["alias"]), (1, 2))
            reverted, expected = unbind(alias, control)
            self.assertEqual(reverted, expected)

    def test_byte_identical_rebuild(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run(root)
            for artifact in list(W72.load(HERE / "WORDINGS.json")["files"]) + [
                "WORDINGS.json"
            ]:
                self.assertEqual(
                    W72.digest(root / artifact), W72.digest(HERE / artifact)
                )


if __name__ == "__main__":
    unittest.main()

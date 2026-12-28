from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import build
from score import grade_form, read_bytes, score


DATA = Path(__file__).parent/"data"


def expected(form):
    return [{"id": row["id"], **row["expected"]}
            for row in read_bytes((DATA/f"key-{form}.jsonl").read_bytes())]


class RehearsalTests(unittest.TestCase):
    def test_rebuild_is_byte_identical(self):
        with TemporaryDirectory() as directory:
            out = Path(directory)
            build(out)
            for path in DATA.iterdir():
                self.assertEqual(path.read_bytes(), (out/path.name).read_bytes())

    def test_cards_blind_and_forms_disjoint(self):
        a, b = (read_bytes((DATA/f"cards-{form}.jsonl").read_bytes()) for form in ("a", "b"))
        self.assertEqual(len(a), 128)
        self.assertFalse({r["id"] for r in a} & {r["id"] for r in b})
        self.assertTrue(all(set(r) == {"id", "language", "prompt", "criteria", "response"} for r in a+b))

    def test_perfect_pair_and_one_perturbation(self):
        a, b = expected("a"), expected("b")
        perfect = score(DATA, a, b)
        self.assertEqual(perfect["reviewer_a"]["all"]["exact_annotation"], 128)
        self.assertEqual(perfect["reviewer_a"]["worlds"]["all_annotations_correct"], 16)
        self.assertEqual(perfect["between_reviewers"]["worlds_with_all_marks_in_agreement"], 16)
        b[0]["critical_error"] = not b[0]["critical_error"]
        imperfect = score(DATA, a, b)
        self.assertEqual(imperfect["reviewer_b"]["all"]["false_fail"], 1)
        self.assertEqual(imperfect["between_reviewers"]["worlds_with_all_marks_in_agreement"], 15)

    def test_catches_cross_packet_missing_and_wrong_types(self):
        a, b = expected("a"), expected("b")
        for rows in (a[:-1], a+[a[0]], [*a[:-1], b[0]]):
            with self.assertRaises(ValueError):
                grade_form(DATA, "a", rows)
        a[0]["criteria"][0] = 1
        with self.assertRaises(ValueError):
            grade_form(DATA, "a", a)

    def test_rejects_tampering(self):
        from shutil import copytree
        with TemporaryDirectory() as directory:
            target = Path(directory)/"tamper"
            copytree(DATA, target)
            path = target/"cards-a.jsonl"
            path.write_bytes(path.read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError, "changed"):
                grade_form(target, "a", expected("a"))


if __name__ == "__main__":
    unittest.main()

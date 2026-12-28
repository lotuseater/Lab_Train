from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from receipts import (
    CONTRACT,
    CROSSED_CONTRACT,
    CYCLE,
    DATA,
    PINNED,
    digest,
    evaluate,
    export,
    gold_rows,
    read,
)

FORMAL = DATA.parent / "trace" / "formal-records.jsonl.gz"


def fixture():
    keys = {row["id"]: row for row in read(DATA / "dev-key.jsonl.gz")}
    observations = []
    for row in gold_rows():
        verdict = keys[row["id"]]["verdict"]
        answer = keys[row["id"]]["label"]
        observations.append(
            {
                "id": row["id"],
                "prompt_sha256": row["prompt_sha256"],
                "arms": {
                    "natural": {
                        "record": deepcopy(row["record"]),
                        "specialist": verdict,
                        "answer": answer,
                    },
                    "gold_record": {"specialist": verdict, "answer": answer},
                    "gold_verdict": {"specialist": verdict, "answer": answer},
                },
            }
        )
    return {
        "binding": {
            "contract": CONTRACT,
            "input_sha256": PINNED["dev-input.jsonl.gz"],
            "key_sha256": PINNED["dev-key.jsonl.gz"],
            "formal_sha256": digest(FORMAL.read_bytes()),
        },
        "rows": observations,
    }


def crossed_fixture():
    receipt = fixture()
    receipt["binding"]["contract"] = CROSSED_CONTRACT
    for row in receipt["rows"]:
        arms = row["arms"]
        natural = arms["natural"]
        verdict = natural["specialist"]
        row["normal_path"] = dict(natural, choice=verdict)
        for item in arms.values():
            item.update(raw_specialist=verdict, choice=verdict)
        arms["gold_both"] = dict(arms["gold_verdict"])
        for arm in ("wrong_verdict", "gold_record_wrong_verdict"):
            arms[arm] = dict(arms["gold_verdict"], specialist=CYCLE[verdict])
    return receipt


class TestReceipts(unittest.TestCase):
    def test_frozen_export_and_pass(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "records.jsonl.gz"
            export(path)
            self.assertEqual(path.read_bytes(), FORMAL.read_bytes())
        result = evaluate(fixture(), FORMAL)
        self.assertEqual(result["stage_triplets"]["exact_record"], 288)
        self.assertEqual(result["stage_rows"]["all"]["first/all_exact"], 864)
        self.assertEqual(result["end_to_end"]["natural"]["complete_worlds"], 72)

    def test_first_divergence_and_observed_recovery(self):
        receipt = fixture()
        one, two, three = [row["arms"]["natural"] for row in receipt["rows"][:3]]
        one["record"]["target"] = next(
            target for target in "ABC" if target != one["record"]["target"]
        )
        one["answer"] = "invalid"
        two["specialist"] = None
        two["answer"] = "invalid"
        three["answer"] = "invalid"
        result = evaluate(receipt, FORMAL)
        for field in ("formal_record", "specialist", "surface"):
            self.assertEqual(result["stage_rows"]["all"][f"first/{field}"], 1)
        self.assertEqual(
            result["paired_response_effects"]["gold_record"]["recovered"], 3
        )
        self.assertEqual(
            result["paired_response_effects"]["gold_verdict"]["recovered"], 3
        )
        self.assertEqual(result["stage_triplets"]["exact_record"], 287)
        self.assertEqual(result["end_to_end"]["natural"]["complete_worlds"], 71)

    def test_missing_prompt_mismatch_and_wrong_clamp_rejected(self):
        receipt = fixture()
        row = receipt["rows"].pop()
        with self.assertRaisesRegex(ValueError, "receipt IDs"):
            evaluate(receipt, FORMAL)
        receipt["rows"].append(row)
        sha = row["prompt_sha256"]
        row["prompt_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "prompt SHA"):
            evaluate(receipt, FORMAL)
        row["prompt_sha256"] = sha
        row["arms"]["gold_verdict"]["specialist"] = None
        with self.assertRaisesRegex(ValueError, "injected verdict"):
            evaluate(receipt, FORMAL)

    def test_crossed_interaction_and_first_choice(self):
        receipt = crossed_fixture()
        row = receipt["rows"][0]
        for arm in ("natural", "gold_record", "gold_verdict"):
            row["arms"][arm]["answer"] = "invalid"
        row["normal_path"]["answer"] = "invalid"
        report = evaluate(receipt, FORMAL)
        result = report["factorial"]
        self.assertEqual(result["normal_path_parity_rows"], 864)
        self.assertEqual(result["interactions"]["answer"]["correct"]["effect_sum"], 1)
        self.assertEqual(result["interactions"]["choice"]["correct"]["effect_sum"], 0)
        self.assertEqual(
            result["interactions"]["answer"]["both_correct_single_arms_wrong"]["count"],
            1,
        )
        self.assertEqual(
            result["paired_effects"]["answer"]["gold_record/gold_both"]["recovered"], 1
        )
        self.assertEqual(
            result["first_decisive_choice"]["natural"]["complete_worlds"], 72
        )

    def test_crossed_parity_and_clamps_fail_closed(self):
        receipt = crossed_fixture()
        row = receipt["rows"][0]
        row["normal_path"]["answer"] = "invalid"
        with self.assertRaisesRegex(ValueError, "parity failed"):
            evaluate(receipt, FORMAL)
        row["normal_path"]["answer"] = row["arms"]["natural"]["answer"]
        arm = row["arms"]["gold_record_wrong_verdict"]
        previous = arm["specialist"]
        arm["specialist"] = row["arms"]["gold_record"]["specialist"]
        with self.assertRaisesRegex(ValueError, "cyclic clamp"):
            evaluate(receipt, FORMAL)
        arm["specialist"] = previous
        arm["raw_specialist"] = None
        with self.assertRaisesRegex(ValueError, "pre-intervention specialist"):
            evaluate(receipt, FORMAL)


if __name__ == "__main__":
    unittest.main()

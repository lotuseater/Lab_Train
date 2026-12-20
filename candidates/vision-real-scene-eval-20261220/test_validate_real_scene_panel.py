import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import validate_real_scene_panel as v


def h(value):
    return v.canonical_sha256(value)


def panel():
    scenes = []
    for scene in ("scene-0", "scene-1"):
        scenes.append({
            "scene_id": scene,
            "source_record_sha256": h([scene, "record"]),
            "asset_sha256": h([scene, "asset"]),
            "candidate_pair_sha256": h([scene, "pair"]),
            "processed_input_by_mode": {
                **{mode: {
                    "visual_asset_sha256": h([scene, "visual-asset", mode]),
                    "preprocessing_sha256": h([scene, "preprocessing", mode]),
                    "tensor_encoding": "dtype-shape-little-endian-v1",
                    "processed_tensor_sha256": h([scene, "processed-tensor", mode]),
                } for mode in v.VISUAL_MODES},
                "text": {"no_image": True},
            },
            "descriptions": [{
                "description_id": description,
                "description_sha256": h([scene, description, "description"]),
                "question_text_sha256_by_orientation": {
                    orientation: h([scene, description, "question", orientation])
                    for orientation in v.ORIENTATIONS
                },
                "target_in_original": "A" if description == "d0" else "B",
            } for description in ("d0", "d1")],
        })
    return {
        "schema": v.PANEL_SCHEMA,
        "panel_id": "fixture-real-scenes-v2",
        "source": {"dataset": "fixture", "config": "unit", "split": "test",
                   "dataset_version": "1", "license_url": "https://example.invalid/license",
                   "raw_media_in_repository": False},
        "selection": {"source_revision": "fixture-1",
                      "selection_protocol_sha256": h("protocol"),
                      "ordered_scene_ids_sha256": h(["scene-0", "scene-1"]),
                      "frozen_utc": "2026-12-20T00:00:00Z"},
        "scenes": scenes,
        "acceptance": {"primary_metric": "scenes_all_4_correct",
                       "group_unit": "whole_scene", "modes": list(v.MODES),
                       "orientations": list(v.ORIENTATIONS),
                       "descriptions_per_scene": 2,
                       "individual_accuracy_is_secondary": True},
    }


def observations(p):
    rows = []
    for mode in v.MODES:
        for scene in p["scenes"]:
            for description in scene["descriptions"]:
                for orientation in v.ORIENTATIONS:
                    original = description["target_in_original"]
                    target = original if orientation == "original" else ({"A": "B", "B": "A"}[original])
                    score_a, score_b = ((2.0, 1.0) if target == "A" else (1.0, 2.0))
                    rows.append({
                        "schema": v.ROW_SCHEMA, "mode": mode,
                        "scene_id": scene["scene_id"],
                        "description_id": description["description_id"],
                        "orientation": orientation, "target": target, "answer": target,
                        "question_text_sha256":
                            description["question_text_sha256_by_orientation"][orientation],
                        "rendered_prompt_sha256": h([mode, scene["scene_id"],
                                                      description["description_id"], orientation]),
                        "processed_input_identity_sha256":
                            h(scene["processed_input_by_mode"][mode]),
                        "emitted_visual_tokens": 0 if mode == "text" else (39 if mode == "reduced-224" else 301),
                        "decoder_work": {"requested_frames": 0 if mode == "text" else 1,
                                         "emitted_frames": 0 if mode == "text" else 1,
                                         "process_count": 0 if mode == "text" else 1,
                                         "decoder_output_events": None if mode == "text" else 4,
                                         "elapsed_seconds": 0.01 if mode == "text" else 0.2},
                        "choice_evidence": {"score_a": score_a, "score_b": score_b},
                    })
    return {"schema": v.OBS_SCHEMA, "panel_sha256": v.canonical_sha256(p),
            "run": {"model_id": "fixture", "model_revision": "r1",
                    "processor_revision": "p1", "renderer_revision": "render1",
                    "chat_template_sha256": h("template"),
                    "inference_mode": "two_logit_argmax", "thinking": False,
                    "max_new_tokens": 16, "seed": 3109, "updates": 0},
            "rows": rows}


class RealScenePanelTests(unittest.TestCase):
    def test_complete_grid_and_primary_scene_metric(self):
        p = panel(); result = v.validate_observations(observations(p), p,
                                                       expected_scenes=2)
        self.assertEqual(result["design"]["rows"], 32)
        for mode in v.MODES:
            self.assertEqual(result["modes"][mode]["scenes_all_4_correct"], 2)
        self.assertEqual(result["modes"]["text"]["emitted_visual_tokens_total"], 0)
        self.assertGreater(result["modes"]["full"]["decoder_elapsed_seconds_total"], 0)

    def test_rejects_scene_or_mode_loss(self):
        p = panel(); o = observations(p)
        o["rows"] = [row for row in o["rows"] if row["scene_id"] != "scene-1"]
        with self.assertRaisesRegex(ValueError, "incomplete observation grid"):
            v.validate_observations(o, p, expected_scenes=2)
        o = observations(p); o["rows"] = [row for row in o["rows"] if row["mode"] != "text"]
        with self.assertRaisesRegex(ValueError, "incomplete observation grid"):
            v.validate_observations(o, p, expected_scenes=2)

    def test_rejects_all_modes_changing_question_together(self):
        p = panel(); o = observations(p)
        for row in o["rows"]:
            if (row["scene_id"], row["description_id"], row["orientation"]) == (
                    "scene-0", "d0", "original"):
                row["question_text_sha256"] = h("coordinated-wrong-question")
        with self.assertRaisesRegex(ValueError, "question text does not match the locked panel"):
            v.validate_observations(o, p, expected_scenes=2)

    def test_rejects_unlocked_or_aliased_processed_inputs(self):
        p = panel(); o = observations(p)
        for row in o["rows"]:
            if row["scene_id"] == "scene-0":
                row["processed_input_identity_sha256"] = h("same-for-every-mode")
        with self.assertRaisesRegex(ValueError, "processed input does not match"):
            v.validate_observations(o, p, expected_scenes=2)
        p = panel()
        p["scenes"][0]["processed_input_by_mode"]["geometry"] = dict(
            p["scenes"][0]["processed_input_by_mode"]["full"])
        with self.assertRaisesRegex(ValueError, "distinct processed-input"):
            v.validate_panel(p, expected_scenes=2)
        p = panel(); p["scenes"][0]["processed_input_by_mode"]["text"] = {
            "no_image": False}
        with self.assertRaisesRegex(ValueError, "NO_IMAGE"):
            v.validate_panel(p, expected_scenes=2)

    def test_rejects_target_or_score_disagreement(self):
        p = panel(); o = observations(p)
        o["rows"][1]["target"] = o["rows"][0]["target"]
        with self.assertRaisesRegex(ValueError, "targets must be opposite"):
            v.validate_observations(o, p, expected_scenes=2)
        o = observations(p); o["rows"][0]["answer"] = "B"
        with self.assertRaisesRegex(ValueError, "disagrees with retained"):
            v.validate_observations(o, p, expected_scenes=2)

    def test_rejects_mixed_visual_token_and_decoder_accounting(self):
        p = panel(); o = observations(p)
        text_row = next(row for row in o["rows"] if row["mode"] == "text")
        text_row["emitted_visual_tokens"] = 1
        with self.assertRaisesRegex(ValueError, "visual-token accounting"):
            v.validate_observations(o, p, expected_scenes=2)

    def test_rejects_panel_reorder_or_raw_media(self):
        p = panel(); p["scenes"].reverse()
        with self.assertRaisesRegex(ValueError, "ordered scene digest mismatch"):
            v.validate_panel(p, expected_scenes=2)
        p = panel(); p["source"]["raw_media_in_repository"] = True
        with self.assertRaisesRegex(ValueError, "raw source media"):
            v.validate_panel(p, expected_scenes=2)

    def test_panel_digest_binds_observations(self):
        p = panel(); o = observations(p); o["panel_sha256"] = h("other")
        with self.assertRaisesRegex(ValueError, "panel digest mismatch"):
            v.validate_observations(o, p, expected_scenes=2)

    def test_rejects_nontext_ids_and_unbound_free_generation(self):
        p = panel(); o = observations(p)
        o["rows"][0]["scene_id"] = ["scene-0"]
        with self.assertRaisesRegex(ValueError, "invalid row.scene_id"):
            v.validate_observations(o, p, expected_scenes=2)
        o = observations(p); o["run"]["inference_mode"] = "free_generation"
        for row in o["rows"]:
            row["choice_evidence"] = {"raw_answer_sha256": h("not-the-answer")}
        with self.assertRaisesRegex(ValueError, "raw answer digest mismatch"):
            v.validate_observations(o, p, expected_scenes=2)

    def test_cli_duplicate_json_field_and_old_schema(self):
        p = panel(); o = observations(p)
        with tempfile.TemporaryDirectory() as tmp:
            pp, op = Path(tmp)/"panel.json", Path(tmp)/"observations.json"
            pp.write_text(json.dumps(p)); op.write_text(json.dumps(o))
            proc = subprocess.run([sys.executable, str(Path(v.__file__)), str(pp),
                                   str(op), "--expected-scenes", "2"],
                                  text=True, capture_output=True, check=False)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["design"]["rows"], 32)
            pp.write_text('{"schema":"x","schema":"y"}')
            with self.assertRaisesRegex(ValueError, "duplicate JSON field"):
                v.strict_load(pp)
        p = panel(); p["schema"] = "lab.vision-real-scene-panel.v1"
        with self.assertRaisesRegex(ValueError, "invalid panel schema"):
            v.validate_panel(p, expected_scenes=2)


if __name__ == "__main__":
    unittest.main()

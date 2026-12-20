#!/usr/bin/env python3
"""Validate a locked real-scene A/B vision panel and its retained observations."""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path


PANEL_SCHEMA = "lab.vision-real-scene-panel.v2"
OBS_SCHEMA = "lab.vision-real-scene-observations.v2"
ROW_SCHEMA = "lab.vision-real-scene-answer.v2"
MODES = ("full", "reduced-224", "geometry", "text")
VISUAL_MODES = tuple(mode for mode in MODES if mode != "text")
ORIENTATIONS = ("original", "reversed")
LABELS = ("A", "B")
HEX64 = frozenset("0123456789abcdef")
MAX_BYTES = 16 * 1024 * 1024


def strict_load(path):
    raw = Path(path).read_bytes()
    if not raw or len(raw) > MAX_BYTES:
        raise ValueError("invalid JSON file size")

    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate JSON field")
            result[key] = value
        return result

    try:
        return json.loads(raw, object_pairs_hook=pairs)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError("invalid JSON") from exc


def canonical_sha256(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=False, allow_nan=False).encode()
    return hashlib.sha256(raw).hexdigest()


def exact_keys(value, expected, name):
    if type(value) is not dict or set(value) != set(expected):
        raise ValueError(f"invalid {name} fields")


def text(value, name, limit=256):
    if type(value) is not str or not value or len(value) > limit:
        raise ValueError(f"invalid {name}")
    return value


def digest(value, name):
    if type(value) is not str or len(value) != 64 or any(c not in HEX64 for c in value):
        raise ValueError(f"invalid {name}")
    return value


def finite(value, name, *, minimum=None):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"invalid {name}")
    if minimum is not None and value < minimum:
        raise ValueError(f"invalid {name}")
    return value


def positive_int(value, name, *, allow_zero=False):
    if type(value) is not int or value < (0 if allow_zero else 1):
        raise ValueError(f"invalid {name}")
    return value


def validate_panel(panel, *, expected_scenes=27, expected_descriptions=2):
    if expected_descriptions != 2:
        raise ValueError("this contract requires exactly two descriptions per scene")
    exact_keys(panel, ("schema", "panel_id", "source", "selection", "scenes",
                       "acceptance"), "panel")
    if panel["schema"] != PANEL_SCHEMA:
        raise ValueError("invalid panel schema")
    text(panel["panel_id"], "panel_id")
    source = panel["source"]
    exact_keys(source, ("dataset", "config", "split", "dataset_version",
                        "license_url", "raw_media_in_repository"), "source")
    for key in ("dataset", "config", "split", "dataset_version", "license_url"):
        text(source[key], f"source.{key}", 1024)
    if source["raw_media_in_repository"] is not False:
        raise ValueError("raw source media must not be committed")
    selection = panel["selection"]
    exact_keys(selection, ("source_revision", "selection_protocol_sha256",
                           "ordered_scene_ids_sha256", "frozen_utc"), "selection")
    text(selection["source_revision"], "selection.source_revision")
    digest(selection["selection_protocol_sha256"], "selection protocol digest")
    digest(selection["ordered_scene_ids_sha256"], "ordered scene digest")
    text(selection["frozen_utc"], "selection.frozen_utc")
    acceptance = panel["acceptance"]
    exact_keys(acceptance, ("primary_metric", "group_unit", "modes", "orientations",
                            "descriptions_per_scene", "individual_accuracy_is_secondary"),
               "acceptance")
    if acceptance != {
        "primary_metric": "scenes_all_4_correct",
        "group_unit": "whole_scene",
        "modes": list(MODES),
        "orientations": list(ORIENTATIONS),
        "descriptions_per_scene": expected_descriptions,
        "individual_accuracy_is_secondary": True,
    }:
        raise ValueError("acceptance contract changed")
    scenes = panel["scenes"]
    if type(scenes) is not list or len(scenes) != expected_scenes:
        raise ValueError("unexpected scene count")
    scene_ids = set()
    description_keys = set()
    original_targets = {}
    question_digests = {}
    processed_inputs = {}
    for scene in scenes:
        exact_keys(scene, ("scene_id", "source_record_sha256", "asset_sha256",
                           "candidate_pair_sha256", "processed_input_by_mode",
                           "descriptions"), "scene")
        scene_id = text(scene["scene_id"], "scene_id")
        if scene_id in scene_ids:
            raise ValueError("duplicate scene_id")
        scene_ids.add(scene_id)
        for key in ("source_record_sha256", "asset_sha256", "candidate_pair_sha256"):
            digest(scene[key], key)
        inputs = scene["processed_input_by_mode"]
        exact_keys(inputs, MODES, "processed_input_by_mode")
        processed_tensor_digests = set()
        for mode in VISUAL_MODES:
            identity = inputs[mode]
            exact_keys(identity, ("visual_asset_sha256", "preprocessing_sha256",
                                  "tensor_encoding", "processed_tensor_sha256"),
                       f"processed_input_by_mode.{mode}")
            for field in ("visual_asset_sha256", "preprocessing_sha256",
                          "processed_tensor_sha256"):
                digest(identity[field], f"{mode}.{field}")
            text(identity["tensor_encoding"], f"{mode}.tensor_encoding", 128)
            processed_tensor_digests.add(identity["processed_tensor_sha256"])
            processed_inputs[(scene_id, mode)] = canonical_sha256(identity)
        if len(processed_tensor_digests) != len(VISUAL_MODES):
            raise ValueError("visual modes require distinct processed-input identities")
        if inputs["text"] != {"no_image": True}:
            raise ValueError("text mode requires explicit NO_IMAGE sentinel")
        processed_inputs[(scene_id, "text")] = canonical_sha256(inputs["text"])
        descriptions = scene["descriptions"]
        if type(descriptions) is not list or len(descriptions) != expected_descriptions:
            raise ValueError("unexpected descriptions per scene")
        local = set()
        for item in descriptions:
            exact_keys(item, ("description_id", "description_sha256",
                              "question_text_sha256_by_orientation",
                              "target_in_original"), "description")
            description_id = text(item["description_id"], "description_id")
            if description_id in local:
                raise ValueError("duplicate description_id")
            local.add(description_id)
            description_keys.add((scene_id, description_id))
            digest(item["description_sha256"], "description digest")
            questions = item["question_text_sha256_by_orientation"]
            exact_keys(questions, ORIENTATIONS,
                       "question_text_sha256_by_orientation")
            for orientation in ORIENTATIONS:
                question_digests[(scene_id, description_id, orientation)] = digest(
                    questions[orientation], f"question text digest for {orientation}")
            if item["target_in_original"] not in LABELS:
                raise ValueError("invalid original target")
            original_targets[(scene_id, description_id)] = item["target_in_original"]
    if canonical_sha256([s["scene_id"] for s in scenes]) != selection["ordered_scene_ids_sha256"]:
        raise ValueError("ordered scene digest mismatch")
    return {"scene_ids": scene_ids, "description_keys": description_keys,
            "original_targets": original_targets, "question_digests": question_digests,
            "processed_inputs": processed_inputs,
            "panel_sha256": canonical_sha256(panel), "scenes": len(scene_ids),
            "descriptions": len(description_keys)}


def validate_observations(observations, panel, *, expected_scenes=27,
                          expected_descriptions=2):
    design = validate_panel(panel, expected_scenes=expected_scenes,
                            expected_descriptions=expected_descriptions)
    exact_keys(observations, ("schema", "panel_sha256", "run", "rows"),
               "observations")
    if observations["schema"] != OBS_SCHEMA:
        raise ValueError("invalid observations schema")
    if observations["panel_sha256"] != design["panel_sha256"]:
        raise ValueError("panel digest mismatch")
    run = observations["run"]
    exact_keys(run, ("model_id", "model_revision", "processor_revision",
                     "renderer_revision", "chat_template_sha256", "inference_mode",
                     "thinking", "max_new_tokens", "seed", "updates"), "run")
    for key in ("model_id", "model_revision", "processor_revision", "renderer_revision"):
        text(run[key], f"run.{key}")
    digest(run["chat_template_sha256"], "chat template digest")
    if run["inference_mode"] not in ("two_logit_argmax", "free_generation"):
        raise ValueError("invalid inference mode")
    if type(run["thinking"]) is not bool:
        raise ValueError("invalid thinking flag")
    positive_int(run["max_new_tokens"], "max_new_tokens")
    if type(run["seed"]) is not int or type(run["updates"]) is not int or run["updates"] != 0:
        raise ValueError("run must be zero-update with an integer seed")

    expected = {(mode, scene, description, orientation)
                for mode in MODES for scene, description in design["description_keys"]
                for orientation in ORIENTATIONS}
    rows = observations["rows"]
    if type(rows) is not list or len(rows) != len(expected):
        raise ValueError("incomplete observation grid")
    cells = {}
    target_pairs = defaultdict(dict)
    scene_success = defaultdict(list)
    mode_rows = defaultdict(int)
    mode_correct = defaultdict(int)
    visual_tokens = defaultdict(int)
    decoder_seconds = defaultdict(float)
    for row in rows:
        exact_keys(row, ("schema", "mode", "scene_id", "description_id", "orientation",
                         "target", "answer", "question_text_sha256",
                         "rendered_prompt_sha256", "processed_input_identity_sha256",
                         "emitted_visual_tokens", "decoder_work", "choice_evidence"), "row")
        if row["schema"] != ROW_SCHEMA or row["mode"] not in MODES:
            raise ValueError("invalid row schema or mode")
        scene_id = text(row["scene_id"], "row.scene_id")
        description_id = text(row["description_id"], "row.description_id")
        key = (row["mode"], scene_id, description_id, row["orientation"])
        if key not in expected or key in cells:
            raise ValueError("unexpected or duplicate observation cell")
        cells[key] = row
        if row["target"] not in LABELS or row["orientation"] not in ORIENTATIONS:
            raise ValueError("invalid orientation or target")
        if type(row["answer"]) is not str:
            raise ValueError("answer must be a retained string")
        digest(row["question_text_sha256"], "question_text_sha256")
        digest(row["rendered_prompt_sha256"], "rendered_prompt_sha256")
        expected_question = design["question_digests"][(scene_id, description_id,
                                                         row["orientation"])]
        if row["question_text_sha256"] != expected_question:
            raise ValueError("question text does not match the locked panel")
        digest(row["processed_input_identity_sha256"],
               "processed_input_identity_sha256")
        expected_input = design["processed_inputs"][(scene_id, row["mode"])]
        if row["processed_input_identity_sha256"] != expected_input:
            raise ValueError("processed input does not match the locked panel")
        expected_original = design["original_targets"][(scene_id, description_id)]
        expected_target = (expected_original if row["orientation"] == "original" else
                           {"A": "B", "B": "A"}[expected_original])
        if row["target"] != expected_target:
            raise ValueError("orientation targets must be opposite and match the locked panel")
        target_pairs[(row["mode"], scene_id, description_id)][row["orientation"]] = row["target"]
        tokens = positive_int(row["emitted_visual_tokens"], "emitted visual tokens",
                              allow_zero=True)
        if (row["mode"] == "text") != (tokens == 0):
            raise ValueError("visual-token accounting disagrees with mode")
        work = row["decoder_work"]
        exact_keys(work, ("requested_frames", "emitted_frames", "process_count",
                          "decoder_output_events", "elapsed_seconds"), "decoder_work")
        for field in ("requested_frames", "emitted_frames", "process_count"):
            positive_int(work[field], f"decoder_work.{field}", allow_zero=True)
        events = work["decoder_output_events"]
        if events is not None:
            positive_int(events, "decoder_output_events", allow_zero=True)
        finite(work["elapsed_seconds"], "decoder elapsed seconds", minimum=0)
        evidence = row["choice_evidence"]
        if run["inference_mode"] == "two_logit_argmax":
            exact_keys(evidence, ("score_a", "score_b"), "choice_evidence")
            score_a = finite(evidence["score_a"], "score_a")
            score_b = finite(evidence["score_b"], "score_b")
            if row["answer"] not in LABELS or row["answer"] != ("A" if score_a >= score_b else "B"):
                raise ValueError("answer disagrees with retained A/B scores")
        else:
            exact_keys(evidence, ("raw_answer_sha256",), "choice_evidence")
            digest(evidence["raw_answer_sha256"], "raw answer digest")
            if evidence["raw_answer_sha256"] != hashlib.sha256(row["answer"].encode()).hexdigest():
                raise ValueError("raw answer digest mismatch")
        correct = row["answer"] == row["target"]
        scene_success[(row["mode"], scene_id)].append(correct)
        mode_rows[row["mode"]] += 1
        mode_correct[row["mode"]] += int(correct)
        visual_tokens[row["mode"]] += tokens
        decoder_seconds[row["mode"]] += work["elapsed_seconds"]
    if set(cells) != expected:
        raise ValueError("incomplete observation grid")
    if any(set(pair) != set(ORIENTATIONS) or set(pair.values()) != set(LABELS)
           for pair in target_pairs.values()):
        raise ValueError("orientation targets must be opposite")
    per_mode = {}
    required_per_scene = expected_descriptions * len(ORIENTATIONS)
    for mode in MODES:
        complete = sum(len(values) == required_per_scene and all(values)
                       for (item_mode, _), values in scene_success.items() if item_mode == mode)
        per_mode[mode] = {
            "rows": mode_rows[mode], "correct": mode_correct[mode],
            "scenes_all_4_correct": complete,
            "emitted_visual_tokens_total": visual_tokens[mode],
            "decoder_elapsed_seconds_total": decoder_seconds[mode],
        }
    return {"schema": "lab.vision-real-scene-validation.v2",
            "panel_sha256": design["panel_sha256"],
            "design": {"scenes": design["scenes"],
                       "descriptions_per_scene": expected_descriptions,
                       "modes": list(MODES), "orientations": list(ORIENTATIONS),
                       "rows": len(cells)},
            "primary_metric": "scenes_all_4_correct", "modes": per_mode,
            "limits": ["Individual answer accuracy is secondary.",
                       "Decoder work and emitted visual tokens are not interchangeable.",
                       "This validator does not distribute source media or prove model quality."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel")
    parser.add_argument("observations", nargs="?")
    parser.add_argument("--expected-scenes", type=int, default=27)
    args = parser.parse_args()
    panel = strict_load(args.panel)
    result = (validate_observations(strict_load(args.observations), panel,
                                    expected_scenes=args.expected_scenes,
                                    expected_descriptions=2)
              if args.observations else
              validate_panel(panel, expected_scenes=args.expected_scenes,
                             expected_descriptions=2))
    print(json.dumps(result, sort_keys=True, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()

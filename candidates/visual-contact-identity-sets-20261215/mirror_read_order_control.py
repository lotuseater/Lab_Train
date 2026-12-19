"""Mirrored within-pair read-order control stacked on Lab_Train #122.

Offline synthetic CPU diagnostic. It reuses #122's exact rows, preview
discovery, normalization/classifier, and evaluate_read callback. The mirror
swaps the two frame payloads within each candidate pair without changing
indices, labels, or pair identity. Policies see preview bytes and read only.
"""
from edge_xy_control import edge_xy
from frame_budget import evaluate_read
from single_cell_budget_control import PLACEMENTS, _visible_candidate_pairs
from false_second_half_confirmation_control import (
    READ_BUDGET, VARIANTS, _classify, _verified_pair_policy, make_rows,
)
from spatial_shift_control import SHIFTS


def _mirror_frames(frames, placement_index):
    mirrored = list(frames)
    pair_a, pair_b = PLACEMENTS[placement_index]
    for first, second in (pair_a, pair_b):
        mirrored[first], mirrored[second] = mirrored[second], mirrored[first]
    return tuple(mirrored)


def make_mirrored_rows():
    """Return the same 36 #122 clips with each pair's two frames reversed."""
    rows = []
    for dx, dy in SHIFTS:
        for placement_index in (0, 1):
            for item in make_rows(dx, dy, placement_index):
                target, frames, ticks = item["row"]
                rows.append({
                    "variant": item["variant"],
                    "true_pair": item["true_pair"],
                    "row": (target, _mirror_frames(frames, placement_index), ticks),
                    "shift": (dx, dy),
                    "placement": placement_index,
                })
    return rows


def _ordered_verifier(previews, first_position):
    """Verify one AA pair; skip its mate only after a non-A first read."""
    pairs = _visible_candidate_pairs(previews)

    def select(length, read):
        if length != 18:
            raise ValueError("expected an 18-frame clip")
        confirmed = []
        for pair in pairs:
            first_index = pair[first_position]
            second_index = pair[1 - first_position]
            if _classify(read(first_index)) != "A":
                continue
            if _classify(read(second_index)) == "A":
                confirmed.append(tuple(sorted(pair)))
        return confirmed[0] if len(confirmed) == 1 else ()

    return select


def _evaluate(rows, policy_factory):
    counts = {
        "clips": 0, "reads": 0, "positive_correct": 0,
        "positive_abstentions": 0, "positive_wrong_pair": 0,
        "negative_false_accepts": 0, "negative_abstentions": 0,
    }
    for entry in rows:
        target, frames, ticks = entry["row"]
        previews = tuple(map(edge_xy, frames))
        selector = policy_factory(previews)
        outcome = {}

        def tracked(length, read):
            outcome["saved"] = tuple(selector(length, read))
            return outcome["saved"]

        stats = evaluate_read([entry["row"]], tracked, budget=READ_BUDGET)
        saved = tuple(sorted(outcome["saved"]))
        counts["clips"] += 1
        counts["reads"] += stats["read_count"]
        if entry["variant"] == "no_true_pair":
            if saved:
                counts["negative_false_accepts"] += 1
            else:
                counts["negative_abstentions"] += 1
        elif not saved:
            counts["positive_abstentions"] += 1
        elif saved == tuple(sorted(entry["true_pair"])):
            counts["positive_correct"] += 1
        else:
            counts["positive_wrong_pair"] += 1
    return counts


def run_control():
    """Compare the 4-read baseline and both fixed read orders, original/mirror."""
    original = []
    for dx, dy in SHIFTS:
        for placement_index in (0, 1):
            for item in make_rows(dx, dy, placement_index):
                original.append({
                    "variant": item["variant"], "true_pair": item["true_pair"],
                    "row": item["row"], "shift": (dx, dy),
                    "placement": placement_index,
                })
    mirrored = make_mirrored_rows()

    # Full preview byte sequences must match for each original/mirror clip,
    # as well as across label variants within each cohort.
    original_previews = [tuple(map(edge_xy, item["row"][1])) for item in original]
    mirrored_previews = [tuple(map(edge_xy, item["row"][1])) for item in mirrored]
    if len(original_previews) != 36 or len(mirrored_previews) != 36:
        raise AssertionError("each cohort must contain exactly 36 clips")
    for index, (before, after) in enumerate(zip(original_previews, mirrored_previews)):
        if before != after:
            raise AssertionError(f"original/mirror full edge_xy sequence differs at clip {index}")
    for cohort_previews in (original_previews, mirrored_previews):
        for offset in range(0, len(cohort_previews), len(VARIANTS)):
            triplet = cohort_previews[offset:offset + len(VARIANTS)]
            if not (triplet[0] == triplet[1] == triplet[2]):
                raise AssertionError("label/variant changed complete edge_xy preview bytes")

    policies = {
        "four_read": _verified_pair_policy,
        "early_index_first": lambda previews: _ordered_verifier(previews, 0),
        "late_index_first": lambda previews: _ordered_verifier(previews, 1),
    }
    cohorts = {}
    for cohort_name, cohort in (("original_AB", original), ("mirrored_BA", mirrored)):
        cohorts[cohort_name] = {
            name: _evaluate(cohort, factory) for name, factory in policies.items()
        }

    return {
        "matrix": {
            "shifts": len(SHIFTS), "temporal_orders": 2,
            "positive_clips": 24, "negative_clips": 12, "total_clips": 36,
            "original_and_mirror_keep_indices_and_answers": True,
            "mirror_swaps_both_frames_inside_each_pair": True,
            "preview_policy_has_no_label_or_group_access": True,
        },
        "per_cohort": {
            "cohorts": 1,
            "positive_clips": sum(x["variant"] != "no_true_pair" for x in original),
            "negative_clips": sum(x["variant"] == "no_true_pair" for x in original),
            "total_clips": len(original),
        },
        "balanced_scope": {
            "cohorts": 2,
            "positive_clips": sum(
                x["variant"] != "no_true_pair" for cohort in (original, mirrored) for x in cohort
            ),
            "negative_clips": sum(
                x["variant"] == "no_true_pair" for cohort in (original, mirrored) for x in cohort
            ),
            "total_clips": len(original) + len(mirrored),
            "original_mirror_full_preview_pairs": sum(
                before == after for before, after in zip(original_previews, mirrored_previews)
            ),
        },
        "cohorts": cohorts,
        "balanced_reads": {
            name: cohorts["original_AB"][name]["reads"] +
                  cohorts["mirrored_BA"][name]["reads"]
            for name in policies
        },
        "interpretation": {
            "not_a_model_accuracy_estimate": True,
            "reads_are_actual_frame_budget_callback_reads": True,
            "saved_indices_are_not_counted_as_reads": True,
            "a_pair_is_confirmed_only_after_two_A_reads": True,
            "abstain_if_zero_or_two_AA_pairs_confirm": True,
        },
    }


if __name__ == "__main__":
    import json
    print(json.dumps(run_control(), indent=2, sort_keys=True))

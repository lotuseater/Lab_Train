"""False second-half confirmation control for the #121 translated selector.

Offline synthetic diagnostic only. Reuses the exact #121 encoders, geometry,
preview discovery, normalization policy, and frame-budget evaluator. No labels
are passed to either selector.
"""
from edge_xy_control import edge_xy
from frame_budget import evaluate_read
from single_cell_budget_control import (
    GEOMETRY_A, GEOMETRY_B, PLACEMENTS, _visible_candidate_pairs,
)
from spatial_shift_control import (
    SHIFTS, normalized_template_policy, translate,
)

VARIANTS = ("true_first", "true_second", "no_true_pair")
READ_BUDGET = 4


def make_rows(dx, dy, placement_index):
    """Return crossed true-first, true-second, and all-AB negative clips."""
    if (dx, dy) not in SHIFTS:
        raise ValueError("only the six #121 shared shifts are supported")
    if type(placement_index) is not int or placement_index not in (0, 1):
        raise ValueError("placement_index must select one of the two #121 orders")
    pair_a, pair_b = PLACEMENTS[placement_index]
    a = translate(GEOMETRY_A, dx, dy)
    b = translate(GEOMETRY_B, dx, dy)
    rows = []
    for variant in VARIANTS:
        frames = [frozenset() for _ in range(18)]
        # Both candidate pairs start with A. The second frame confirms A or
        # rejects it as B. Only positive variants contain exactly one A,A.
        frames[pair_a[0]] = frames[pair_b[0]] = a
        frames[pair_a[1]] = a if variant == "true_first" else b
        frames[pair_b[1]] = a if variant == "true_second" else b
        target = (pair_a if variant == "true_first" else
                  pair_b if variant == "true_second" else ())
        rows.append({
            "variant": variant,  # harness metadata, never passed to selector
            "row": (tuple(target), tuple(frames), tuple(target)),
            "true_pair": tuple(target),
        })
    return rows


def _verified_pair_policy(previews):
    """Confirm both frames of each candidate; return one AA pair or abstain."""
    pair_a, pair_b = _visible_candidate_pairs(previews)

    def select(length, read):
        if length != 18:
            raise ValueError("expected an 18-frame clip")
        confirmed = []
        for pair in (pair_a, pair_b):
            first = read(pair[0])
            second = read(pair[1])
            if (_classify(first) == "A" and _classify(second) == "A"):
                confirmed.append(pair)
        return confirmed[0] if len(confirmed) == 1 else ()

    return select


def _classify(frame):
    """Use the same #121 canonical normalization on full frames after read()."""
    from spatial_shift_control import (
        NORMALIZED_GEOMETRY_A, NORMALIZED_GEOMETRY_B, normalize_read_frame,
    )
    normalized = normalize_read_frame(frame)
    if normalized == NORMALIZED_GEOMETRY_A:
        return "A"
    if normalized == NORMALIZED_GEOMETRY_B:
        return "B"
    return None


def _run_method(entries, policy_factory):
    counts = {
        "clips": 0, "reads": 0, "saved_indices": 0,
        "positive_returned_correct": 0, "positive_abstentions": 0,
        "positive_wrong_pair": 0, "negative_false_accepts": 0,
        "negative_abstentions": 0,
    }
    for entry in entries:
        target, frames, ticks = entry["row"]
        previews = tuple(map(edge_xy, frames))
        selector = policy_factory(previews)
        outcome = {}

        def tracked(length, read):
            saved = tuple(selector(length, read))
            outcome["saved"] = saved
            return saved

        stats = evaluate_read([entry["row"]], tracked, budget=READ_BUDGET)
        saved = tuple(sorted(outcome["saved"]))
        counts["clips"] += 1
        counts["reads"] += stats["read_count"]
        counts["saved_indices"] += stats["saved_count"]
        if entry["variant"] == "no_true_pair":
            if saved:
                counts["negative_false_accepts"] += 1
            else:
                counts["negative_abstentions"] += 1
        elif not saved:
            counts["positive_abstentions"] += 1
        elif saved == tuple(sorted(entry["true_pair"])):
            counts["positive_returned_correct"] += 1
        else:
            counts["positive_wrong_pair"] += 1
    return counts


def run_control():
    """Run 24 positive and 12 negative clips across #121 shifts and orders."""
    entries = []
    preview_checks = []
    for dx, dy in SHIFTS:
        for placement_index in (0, 1):
            triplet = make_rows(dx, dy, placement_index)
            previews = [tuple(map(edge_xy, item["row"][1])) for item in triplet]
            if not (previews[0] == previews[1] == previews[2]):
                raise AssertionError("all three label variants need identical full edge_xy previews")
            pair_a, pair_b = PLACEMENTS[placement_index]
            for item in triplet:
                frames = item["row"][1]
                if frames[pair_a[0]] != translate(GEOMETRY_A, dx, dy):
                    raise AssertionError("first candidate pair must begin with A")
                if frames[pair_b[0]] != translate(GEOMETRY_A, dx, dy):
                    raise AssertionError("second candidate pair must begin with A")
                entries.append(item)
            preview_checks.append({
                "shift": [dx, dy], "placement": placement_index,
                "three_full_edge_xy_sequences_equal": True,
            })

    positives = [item for item in entries if item["variant"] != "no_true_pair"]
    negatives = [item for item in entries if item["variant"] == "no_true_pair"]
    if (len(positives), len(negatives), len(entries)) != (24, 12, 36):
        raise AssertionError("unexpected positive/negative matrix size")

    baseline = _run_method(entries, normalized_template_policy)
    verified = _run_method(entries, _verified_pair_policy)
    return {
        "matrix": {
            "shifts": len(SHIFTS), "temporal_orders": 2,
            "positive_clips": len(positives), "negative_clips": len(negatives),
            "total_clips": len(entries),
            "preview_triplets": len(preview_checks),
            "all_triplet_full_edge_xy_sequences_equal": True,
            "selector_receives_only_preview_bytes_and_read_callback": True,
        },
        "unchanged_normalized_121": baseline,
        "full_two_frame_verification": verified,
        "interpretation": {
            "negative_abstention_metric": "negative_abstentions",
            "both_saved_on_empty_target_is_not_an_abstention_metric": True,
            "read_budget": READ_BUDGET,
            "four_reads_are_the_cost_of_this_rule_not_a_theoretical_lower_bound": True,
        },
    }


if __name__ == "__main__":
    import json
    print(json.dumps(run_control(), indent=2, sort_keys=True))

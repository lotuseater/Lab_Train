"""Crossed AB/BA negative-pair order control for the #123 synthetic clips.

Civilian deterministic geometry only. Preview selection is label-blind; full
frames are read only through the existing frame-budget callback.
"""
from edge_xy_control import edge_xy
from frame_budget import evaluate_read
from false_second_half_confirmation_control import _classify
from mirror_read_order_control import make_mirrored_rows
from single_cell_budget_control import GEOMETRY_A, GEOMETRY_B, _visible_candidate_pairs
from spatial_shift_control import SHIFTS, translate, make_rows

READ_BUDGET = 4
POLICIES = ("fixed_early", "fixed_late", "adaptive_reuse", "full")


def make_crossed_negative_rows(dx, dy, placement):
    """Two negatives: pair order AB/BA and BA/AB, with identical previews."""
    if (dx, dy) not in SHIFTS or type(placement) is not int or placement not in (0, 1):
        raise ValueError("unregistered shift or placement")
    pair_a, pair_b = PLACEMENTS[placement]
    a, b = translate(GEOMETRY_A, dx, dy), translate(GEOMETRY_B, dx, dy)
    rows = []
    for order in ("AB_BA", "BA_AB"):
        frames = [frozenset() for _ in range(18)]
        first, second = (("A", "B"), ("B", "A")) if order == "AB_BA" else (("B", "A"), ("A", "B"))
        for pair, symbols in ((pair_a, first), (pair_b, second)):
            frames[pair[0]] = a if symbols[0] == "A" else b
            frames[pair[1]] = a if symbols[1] == "A" else b
        rows.append({
            "variant": order,
            "true_pair": (),
            "row": ((), tuple(frames), ()),
            "shift": (dx, dy),
            "placement": placement,
        })
    previews = [tuple(map(edge_xy, item["row"][1])) for item in rows]
    if previews[0] != previews[1]:
        raise AssertionError("crossed negatives must have byte-identical full previews")
    return rows


def make_new_negative_matrix():
    return [item for dx, dy in SHIFTS for placement in (0, 1)
            for item in make_crossed_negative_rows(dx, dy, placement)]


def _ordered_selector(previews, first_positions):
    pairs = _visible_candidate_pairs(previews)
    def select(length, read):
        if length != 18:
            raise ValueError("expected an 18-frame clip")
        confirmed = []
        for pair, first_position in zip(pairs, first_positions):
            first_index, second_index = pair[first_position], pair[1-first_position]
            first = _classify(read(first_index))
            if first != "A":
                continue
            if _classify(read(second_index)) == "A":
                confirmed.append(tuple(sorted(pair)))
        return confirmed[0] if len(confirmed) == 1 else ()
    return select


def _policy(name, previews):
    if name == "fixed_early":
        return _ordered_selector(previews, (0, 0))
    if name == "fixed_late":
        return _ordered_selector(previews, (1, 1))
    if name == "full":
        def select(length, read):
            if length != 18:
                raise ValueError("expected an 18-frame clip")
            confirmed = []
            for pair in _visible_candidate_pairs(tuple(map(edge_xy, frames))):
                values = tuple(_classify(read(index)) for index in pair)
                if values == ("A", "A"):
                    confirmed.append(tuple(sorted(pair)))
            return confirmed[0] if len(confirmed) == 1 else ()
        return select
    if name == "adaptive_reuse":
        def select(length, read):
            if length != 18:
                raise ValueError("expected an 18-frame clip")
            first_pair, second_pair = _visible_candidate_pairs(previews)
            first = _classify(read(first_pair[0]))
            if first == "A":
                second = _classify(read(first_pair[1]))
                if second == "A":
                    first_confirmed = True
                    second_position = 0
                else:
                    first_confirmed = False
                    second_position = 1  # first pair was AB: inspect second late
            else:
                first_confirmed = False
                second_position = 0  # first pair was BA: inspect second early
            second_first = _classify(read(second_pair[second_position]))
            second_confirmed = (second_first == "A" and
                                _classify(read(second_pair[1-second_position])) == "A")
            confirmed = ([tuple(sorted(first_pair))] if first_confirmed else [])
            if second_confirmed:
                confirmed.append(tuple(sorted(second_pair)))
            return confirmed[0] if len(confirmed) == 1 else ()
        return select
    raise ValueError("unknown policy")


def _evaluate(entries, policy_name):
    result = {"clips": 0, "reads": 0, "positive_correct": 0,
              "positive_abstentions": 0, "positive_wrong_pair": 0,
              "negative_false_accepts": 0, "negative_abstentions": 0}
    for entry in entries:
        target, frames, ticks = entry["row"]
        selector = _policy(policy_name, tuple(map(edge_xy, frames)))
        saved = {}
        def tracked(length, read):
            saved["indices"] = tuple(selector(length, read))
            return saved["indices"]
        stats = evaluate_read([entry["row"]], tracked, budget=READ_BUDGET)
        answer = tuple(sorted(saved["indices"]))
        result["clips"] += 1
        result["reads"] += stats["read_count"]
        if not entry["true_pair"]:
            result["negative_false_accepts" if answer else "negative_abstentions"] += 1
        elif not answer:
            result["positive_abstentions"] += 1
        elif answer == tuple(sorted(entry["true_pair"])):
            result["positive_correct"] += 1
        else:
            result["positive_wrong_pair"] += 1
    return result


def run_control():
    original = []
    for dx, dy in SHIFTS:
        for placement in (0, 1):
            for item in make_rows(dx, dy, placement):
                target, frames, ticks = item["row"]
                original.append({"variant": item["variant"], "true_pair": item["true_pair"],
                                 "row": item["row"], "shift": (dx, dy), "placement": placement})
    existing = original + make_mirrored_rows()
    new_negatives = make_new_negative_matrix()
    if (len(existing), len(new_negatives)) != (72, 24):
        raise AssertionError("expected existing 72 plus 24 new crossed negatives")
    if any(item["true_pair"] for item in new_negatives):
        raise AssertionError("new crossed matrix must contain no AA target")
    report = {"new_24": {}, "all_96": {}, "preview_equal_pairs": 24}
    for name in POLICIES:
        report["new_24"][name] = _evaluate(new_negatives, name)
        report["all_96"][name] = _evaluate(existing + new_negatives, name)
    for name in POLICIES:
        if report["new_24"][name]["reads"] != {
            "fixed_early": 72, "fixed_late": 72, "adaptive_reuse": 84, "full": 96
        }[name]:
            raise AssertionError(f"unexpected new-negative read count for {name}")
        all_result = report["all_96"][name]
        if (all_result["positive_correct"], all_result["negative_abstentions"]) != (48, 48):
            raise AssertionError(f"{name} must return all 48 positives and abstain on all 48 negatives")
        if all_result["positive_abstentions"] or all_result["positive_wrong_pair"] or all_result["negative_false_accepts"]:
            raise AssertionError(f"{name} made an incorrect decision")
    expected_all = {"fixed_early": 312, "fixed_late": 312,
                    "adaptive_reuse": 312, "full": 384}
    for name, reads in expected_all.items():
        if report["all_96"][name]["reads"] != reads:
            raise AssertionError(f"unexpected all-96 read count for {name}")
    return report


if __name__ == "__main__":
    import json
    print(json.dumps(run_control(), indent=2, sort_keys=True))

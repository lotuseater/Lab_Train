"""Spatial-translation transfer control for the #120 exact-template selector.

Offline synthetic evidence only. No encoder, fixture, frame-budget evaluator,
temporal placement, or training data is modified.
"""
from edge_xy_control import edge_xy
from frame_budget import evaluate_read
from single_cell_budget_control import (
    GEOMETRY_A, GEOMETRY_B, PLACEMENTS, _visible_candidate_pairs,
)
from tiny_xy import precise_xy
from xy_collision import packed_xy

SHIFTS = ((1, 0), (0, 1), (1, 1), (2, 3), (3, 2), (8, 8))
# Canonical templates are normalized once by the same min(x), min(y) rule.
NORMALIZED_GEOMETRY_A = normalize_template = frozenset(
    (x - min(px for px, _ in GEOMETRY_A), y - min(py for _, py in GEOMETRY_A))
    for x, y in GEOMETRY_A
)
NORMALIZED_GEOMETRY_B = frozenset(
    (x - min(px for px, _ in GEOMETRY_B), y - min(py for _, py in GEOMETRY_B))
    for x, y in GEOMETRY_B
)
UNKNOWN_GEOMETRY = frozenset(((0, 0), (0, 2), (1, 1), (2, 0), (2, 2)))


def translate(shape, dx, dy):
    if type(dx) is not int or type(dy) is not int:
        raise ValueError("integer translations required")
    return frozenset((x + dx, y + dy) for x, y in shape)


def normalize_read_frame(frame):
    """Translation-normalize only a full frame already returned by read()."""
    if not frame:
        return frozenset()
    min_x = min(x for x, _ in frame)
    min_y = min(y for _, y in frame)
    return frozenset((x - min_x, y - min_y) for x, y in frame)


def make_rows(dx, dy):
    """Four #120 clips, preserving both temporal placements and target pairs."""
    if (dx, dy) not in SHIFTS:
        raise ValueError("only the six preregistered shared shifts are supported")
    rows = []
    for pair_a, pair_b in PLACEMENTS:
        for a_is_target in (True, False):
            frames = [frozenset() for _ in range(18)]
            shape_a = GEOMETRY_A if a_is_target else GEOMETRY_B
            shape_b = GEOMETRY_B if a_is_target else GEOMETRY_A
            shifted_a, shifted_b = translate(shape_a, dx, dy), translate(shape_b, dx, dy)
            frames[pair_a[0]] = frames[pair_a[1]] = shifted_a
            frames[pair_b[0]] = frames[pair_b[1]] = shifted_b
            target = pair_a if a_is_target else pair_b
            rows.append((tuple(target), tuple(frames), tuple(target)))
    return rows


def _classify_normalized(frame):
    normalized = normalize_read_frame(frame)
    if normalized == NORMALIZED_GEOMETRY_A:
        return "A"
    if normalized == NORMALIZED_GEOMETRY_B:
        return "B"
    return None


def _selector(previews, classify):
    pair_a, pair_b = _visible_candidate_pairs(previews)

    def select(length, read):
        if length != 18:
            raise ValueError("expected an 18-frame clip")
        first_a = classify(read(pair_a[0]))
        if first_a == "A":
            read(pair_a[1])
            return pair_a
        if first_a != "B":
            return (pair_a[0],)
        first_b = classify(read(pair_b[0]))
        if first_b != "A":
            return (pair_a[0], pair_b[0])
        read(pair_b[1])
        return pair_b
    return select


def absolute_template_policy(previews):
    """Negative control: compare full reads with unshifted absolute templates."""
    return _selector(previews, lambda frame:
                     "A" if frame == NORMALIZED_GEOMETRY_A else
                     "B" if frame == NORMALIZED_GEOMETRY_B else None)


def normalized_template_policy(previews):
    """Candidate: classify the already-read full frame after min(x),min(y) shift."""
    return _selector(previews, _classify_normalized)


def _sum(results):
    keys = ("total", "read_count", "saved_count", "both_read", "both_saved")
    return {key: sum(item[key] for item in results) for key in keys}


def run_control():
    """Cross six shared translations with four #120 temporal/label clips."""
    report = {"shifts": {}, "non_collision_control": {}}
    encoders = (packed_xy, precise_xy, edge_xy)
    for dx, dy in SHIFTS:
        rows = make_rows(dx, dy)
        collision_checks = []
        for encoder in encoders:
            a, b = translate(GEOMETRY_A, dx, dy), translate(GEOMETRY_B, dx, dy)
            collision_checks.append(encoder(a) == encoder(b))
        if not all(collision_checks):
            raise AssertionError("expected shared-shift collision must reproduce")
        for placement in range(2):
            twin_a, twin_b = rows[placement * 2:placement * 2 + 2]
            previews_a = tuple(map(edge_xy, twin_a[1]))
            previews_b = tuple(map(edge_xy, twin_b[1]))
            if previews_a != previews_b:
                raise AssertionError("translated twins must retain identical full edge_xy sequences")
            if twin_a[0] == twin_b[0]:
                raise AssertionError("correct pair must still swap between twins")

        absolute, normalized = [], []
        for row in rows:
            previews = tuple(map(edge_xy, row[1]))
            absolute.append(evaluate_read(
                [row], absolute_template_policy(previews), budget=3))
            normalized.append(evaluate_read(
                [row], normalized_template_policy(previews), budget=3))
        report["shifts"][f"{dx},{dy}"] = {
            "encoder_collisions": dict(zip(("packed_xy", "precise_xy", "edge_xy"),
                                           collision_checks)),
            "twins_full_edge_xy_sequences_equal": True,
            "absolute_template": _sum(absolute),
            "normalized_read_frame": _sum(normalized),
            "normalized_reads_per_clip": [item["read_count"] for item in normalized],
        }

    dx = dy = 4
    a, b = translate(GEOMETRY_A, dx, dy), translate(GEOMETRY_B, dx, dy)
    report["non_collision_control"] = {
        "shift": [dx, dy],
        "encoder_equal": dict(zip(("packed_xy", "precise_xy", "edge_xy"),
                                  [encoder(a) == encoder(b) for encoder in encoders])),
        "counted_as_collision": False,
    }
    if any(report["non_collision_control"]["encoder_equal"].values()):
        raise AssertionError("(4,4) must remain a non-collision control")
    return report


if __name__ == "__main__":
    import json
    print(json.dumps(run_control(), indent=2, sort_keys=True))

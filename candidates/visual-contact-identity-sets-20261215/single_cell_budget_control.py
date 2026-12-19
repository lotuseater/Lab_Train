"""Single-cell preview-collision budget control; synthetic offline evidence only."""
from frame_budget import evaluate_read, fixed_read
from edge_xy_control import edge_xy, spatiotemporal_policy
from xy_collision import packed_xy
from tiny_xy import precise_xy

GEOMETRY_A = frozenset(((1, 1), (1, 3), (3, 1), (3, 3)))
GEOMETRY_B = frozenset(((0, 2), (2, 0), (2, 4), (4, 2)))
UNKNOWN_GEOMETRY = frozenset(((0, 0), (0, 2), (2, 0), (2, 2)))
PLACEMENTS = (((2, 3), (10, 11)), ((6, 7), (14, 15)))
BLANK = frozenset()


def make_rows():
    """Two held-out placements, each with twins swapping the target pair."""
    rows = []
    for pair_a, pair_b in PLACEMENTS:
        for a_is_target in (True, False):
            frames = [BLANK for _ in range(18)]
            shape_a = GEOMETRY_A if a_is_target else GEOMETRY_B
            shape_b = GEOMETRY_B if a_is_target else GEOMETRY_A
            frames[pair_a[0]] = frames[pair_a[1]] = shape_a
            frames[pair_b[0]] = frames[pair_b[1]] = shape_b
            target = pair_a if a_is_target else pair_b
            rows.append((tuple(target), tuple(frames), tuple(target)))
    return rows


def fixed_decoy_policy(_previews):
    """Frozen negative control: two decoy frames, not either candidate pair."""
    return fixed_read((0, 1))


def shared_cell_policy(previews):
    """Unchanged #119 shared-cell spatiotemporal selector."""
    return spatiotemporal_policy(previews)


def _visible_candidate_pairs(previews):
    """Find adjacent nonempty preview runs from bytes, not target/timing metadata."""
    if len(previews) != 18 or any(len(frame) != 16 for frame in previews):
        raise ValueError("expected 18 previews of 16 bytes")
    occupied = [i for i, frame in enumerate(previews) if any(frame)]
    runs = []
    for index in occupied:
        if not runs or index != runs[-1][-1] + 1:
            runs.append([index])
        else:
            runs[-1].append(index)
    pairs = tuple(tuple(run) for run in runs if len(run) == 2)
    if len(pairs) != 2 or any(len(pair) != 2 for pair in pairs):
        raise ValueError("preview must expose two disjoint adjacent candidate runs")
    return pairs


def adaptive_trial_policy(previews, budget):
    """Existing fixed-budget trial: two reads at budget 2, three at budget 3."""
    if budget not in (2, 3):
        raise ValueError("supported budgets are 2 and 3")
    pairs = _visible_candidate_pairs(previews)

    def select(length, read):
        if length != 18:
            raise ValueError("expected an 18-frame clip")
        pair_a, pair_b = pairs
        if budget == 2:
            read(pair_a[0])
            read(pair_a[1])
            return pair_a
        first_a = read(pair_a[0])
        first_b = read(pair_b[0])
        if first_a == GEOMETRY_A and first_b == GEOMETRY_B:
            chosen = pair_a
        elif first_a == GEOMETRY_B and first_b == GEOMETRY_A:
            chosen = pair_b
        else:
            chosen = pair_a
        read(chosen[1])
        return chosen
    return select


def adaptive_early_stop_policy(previews):
    """Use known exact templates to stop after 2 or 3 reads without label access.

    Candidate pairs are found from previews. Read pair A's first full frame:
    template A means immediately read its mate; template B means inspect pair
    B's first full frame and accept pair B only if that frame is template A.
    Unknown geometry yields only the frames already read, never a guessed pair.
    """
    pair_a, pair_b = _visible_candidate_pairs(previews)

    def select(length, read):
        if length != 18:
            raise ValueError("expected an 18-frame clip")
        first_a = read(pair_a[0])
        if first_a == GEOMETRY_A:
            read(pair_a[1])
            return pair_a
        if first_a != GEOMETRY_B:
            return (pair_a[0],)

        first_b = read(pair_b[0])
        if first_b != GEOMETRY_A:
            return (pair_a[0], pair_b[0])
        read(pair_b[1])
        return pair_b
    return select


def oracle_policy(target):
    """Explicit label-aware upper bound, reported separately."""
    return fixed_read(tuple(target))


def _sum(results):
    keys = ("total", "read_count", "saved_count", "both_read", "both_saved")
    return {key: sum(item[key] for item in results) for key in keys}


def run_control():
    """Compare fixed, unchanged shared-cell, adaptive, early-stop and oracle."""
    if GEOMETRY_A == GEOMETRY_B:
        raise AssertionError("local geometries must differ")
    for encoder in (packed_xy, precise_xy, edge_xy):
        if encoder(GEOMETRY_A) != encoder(GEOMETRY_B):
            raise AssertionError("exact local geometry collision did not reproduce")
    if any(x // 8 != 0 or y // 8 != 0
           for shape in (GEOMETRY_A, GEOMETRY_B) for x, y in shape):
        raise AssertionError("collision geometry must remain in one cell")

    rows = make_rows()
    for placement in range(2):
        twin_a, twin_b = rows[placement * 2:placement * 2 + 2]
        previews_a = tuple(map(edge_xy, twin_a[1]))
        previews_b = tuple(map(edge_xy, twin_b[1]))
        if previews_a != previews_b:
            raise AssertionError("twins must have identical 18 x 16 preview bytes")
        if twin_a[0] == twin_b[0]:
            raise AssertionError("correct pair must swap between twins")
        if twin_a[0] == (0, 1) or twin_b[0] == (0, 1):
            raise AssertionError("distractor cannot be the fixed (0,1) pair")

    report = {"collision": {
        "distinct_exact_pixel_sets": True,
        "packed_xy_equal": True,
        "precise_xy_equal": True,
        "edge_xy_equal": True,
        "twin_preview_sequences_equal": True,
        "placements": 2,
        "template_scope": "known exact synthetic geometry only",
    }, "budgets": {}}
    for budget in (2, 3):
        methods = {name: [] for name in
                   ("fixed_decoy", "shared_cell_unchanged", "adaptive_trial", "label_aware_oracle")}
        for row in rows:
            previews = tuple(map(edge_xy, row[1]))
            methods["fixed_decoy"].append(
                evaluate_read([row], fixed_decoy_policy(previews), budget))
            methods["shared_cell_unchanged"].append(
                evaluate_read([row], shared_cell_policy(previews), budget))
            methods["adaptive_trial"].append(
                evaluate_read([row], adaptive_trial_policy(previews, budget), budget))
            methods["label_aware_oracle"].append(
                evaluate_read([row], oracle_policy(row[0]), budget=2))
        report["budgets"][str(budget)] = {
            name: _sum(results) for name, results in methods.items()
        }

    early_results, reads_per_clip = [], []
    for row in rows:
        previews = tuple(map(edge_xy, row[1]))
        result = evaluate_read([row], adaptive_early_stop_policy(previews), budget=3)
        early_results.append(result)
        reads_per_clip.append(result["read_count"])
    report["adaptive_early_stop"] = {
        **_sum(early_results),
        "reads_per_clip": reads_per_clip,
        "template_scope": "known exact synthetic geometry only",
    }
    return report

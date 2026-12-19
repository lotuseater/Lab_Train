"""Experimental 16-byte XY+boundary-contact preview control.

The boundary bit means only that at least one 4-neighbour pixel pair crosses
this cell's right or lower border. It is not a component count or a general
connectivity descriptor. Synthetic offline diagnostic; not model accuracy.
"""
from collision_control import paired_rows, first_equal_preview_pair
from boundary_xy import boundary_policy
from frame_budget import evaluate_read, fixed_read
from generator import components
from tiny_xy import precise_xy

WIDTH = HEIGHT = 32
FRAMES = 18


def edge_xy(frame):
    """Encode 16 cells as presence|edge|cx[3]|cy[3] bytes."""
    cells = [[0, 0, 0, False] for _ in range(16)]
    points = set(frame)
    for x, y in points:
        cell = cells[(y // 8) * 4 + x // 8]
        cell[0] += 1
        cell[1] += x % 8
        cell[2] += y % 8
    for y in range(HEIGHT):
        for x in range(WIDTH):
            if (x % 8 == 7 and x + 1 < WIDTH and (x, y) in points
                    and (x + 1, y) in points):
                cells[(y // 8) * 4 + x // 8][3] = True
            if (y % 8 == 7 and y + 1 < HEIGHT and (x, y) in points
                    and (x, y + 1) in points):
                cells[(y // 8) * 4 + x // 8][3] = True
    out = bytearray(16)
    for i, (n, sx, sy, edge) in enumerate(cells):
        if n:
            cx, cy = sx // n, sy // n
            out[i] = 0x80 | (0x40 if edge else 0) | (cx << 3) | cy
    return bytes(out)


def edge_policy(previews):
    """Select two frames with a boundary witness; otherwise fixed fallback.

    The rule consumes preview bytes only. It has no access to pair indices,
    target labels, ground-truth components, or full-frame pixels.
    """
    candidates = tuple(i for i, preview in enumerate(previews)
                       if any(code & 0x40 for code in preview))
    return fixed_read(candidates if len(candidates) == 2 else (0, 1))



def _edge_cells(preview):
    """Cell addresses carrying a local boundary witness; preview bytes only."""
    if len(preview) != 16:
        raise ValueError("edge_xy preview must contain exactly 16 bytes")
    return frozenset(i for i, code in enumerate(preview) if code & 0x40)


def temporal_adjacency_policy(previews):
    """Control: require an edge witness in both adjacent frames."""
    candidates = tuple(i for i in range(len(previews) - 1)
                       if _edge_cells(previews[i]) and _edge_cells(previews[i + 1]))
    return fixed_read((candidates[0], candidates[0] + 1)
                      if len(candidates) == 1 else (0, 1))


def spatiotemporal_policy(previews):
    """Require the same edge-witness cell address in two adjacent frames."""
    candidates = tuple(
        i for i in range(len(previews) - 1)
        if _edge_cells(previews[i]) & _edge_cells(previews[i + 1])
    )
    return fixed_read((candidates[0], candidates[0] + 1)
                      if len(candidates) == 1 else (0, 1))


def _link_in_cell(cell_x, cell_y, orientation, offset):
    """Independent two-pixel link crossing one cell boundary."""
    if orientation == "horizontal":
        x, y = cell_x * 8 + 7, cell_y * 8 + offset
        return frozenset(((x, y), (x + 1, y)))
    if orientation == "vertical":
        x, y = cell_x * 8 + offset, cell_y * 8 + 7
        return frozenset(((x, y), (x, y + 1)))
    raise ValueError("unknown distractor orientation")


def adjacent_distractor_rows(same_cell):
    """Crossed 2x2 factorial with independent decoys in frames 0 and 1."""
    windows = (((2, 3), (10, 11)), ((6, 7), (14, 15)))
    rows = []
    for placement, (pair_a, pair_b) in enumerate(windows):
        base_cell = 5 + placement
        if same_cell:
            schedules = (
                ((0, "horizontal", base_cell, 1 + placement),
                 (1, "vertical", base_cell, 5 - placement)),
                ((0, "vertical", base_cell, 2 + placement),
                 (1, "horizontal", base_cell, 4 - placement)),
            )
        else:
            other_cell = 10 + placement
            schedules = (
                ((0, "horizontal", base_cell, 1 + placement),
                 (1, "vertical", other_cell, 5 - placement)),
                ((0, "vertical", other_cell, 2 + placement),
                 (1, "horizontal", base_cell, 4 - placement)),
            )
        for schedule in schedules:
            for a_connected in (True, False):
                target = pair_a if a_connected else pair_b
                frames = list(_make_clip(pair_a, pair_b, target))
                for index, orientation, cell, offset in schedule:
                    frames[index] = frames[index] | _link_in_cell(
                        cell % 4, cell // 4, orientation, offset)
                rows.append((target, tuple(frames), target))
    return rows


def _evaluate_selector(rows, policy):
    runs = [evaluate_read([row], policy(tuple(map(edge_xy, row[1]))), budget=2)
            for row in rows]
    return _sum_runs(runs)


def run_adjacent_distractor_control():
    """Compare frozen, temporal-only and shared-cell spatiotemporal selectors."""
    report = {}
    for name, same_cell in (("adjacent_different_cells", False),
                            ("adjacent_same_cell", True)):
        rows = adjacent_distractor_rows(same_cell)
        for offset in range(0, len(rows), 2):
            a, b = rows[offset:offset + 2]
            if a[0] == b[0] or a[1][0] != b[1][0] or a[1][1] != b[1][1]:
                raise AssertionError("adjacent distractors must be crossed across labels")
        report[name] = {
            "frozen_edge_policy": _evaluate_selector(rows, edge_policy),
            "temporal_only": _evaluate_selector(rows, temporal_adjacency_policy),
            "spatiotemporal_same_cell": _evaluate_selector(rows, spatiotemporal_policy),
            "paired_preview_bytes_differ": sum(
                tuple(map(edge_xy, rows[i][1])) != tuple(map(edge_xy, rows[i + 1][1]))
                for i in range(0, len(rows), 2)),
        }
    return report


def _scene(connected):
    from collision_control import CONNECTED, SPLIT
    return CONNECTED if connected else SPLIT


def _make_clip(pair_a, pair_b, connected_pair, distractors=()):
    frames = [frozenset() for _ in range(FRAMES)]
    split_pair = pair_b if connected_pair == pair_a else pair_a
    for i in connected_pair:
        frames[i] = _scene(True)
    for i in split_pair:
        frames[i] = _scene(False)
    for index, orientation, offset in distractors:
        if orientation == "horizontal":
            link = frozenset(((15, offset), (16, offset)))
        elif orientation == "vertical":
            link = frozenset(((offset, 15), (offset, 16)))
        else:
            raise ValueError("unknown distractor orientation")
        frames[index] = frames[index] | link
    return tuple(frames)


def heldout_rows(with_distractors=False):
    """Return the four clean held-out clips."""
    windows = (((2, 3), (10, 11)), ((6, 7), (14, 15)))
    rows = []
    for pair_a, pair_b in windows:
        for a_connected in (True, False):
            target = pair_a if a_connected else pair_b
            frames = _make_clip(pair_a, pair_b, target)
            rows.append((target, frames, target))
    return rows


def crossed_distractor_rows():
    """Eight clips: both labels crossed with both distractor schedules.

    Within each placement and schedule, frames 0 and 17 are byte-identical
    under both target labels. Schedule choice never depends on a_connected.
    """
    windows = (((2, 3), (10, 11)), ((6, 7), (14, 15)))
    schedules = (
        ((0, "horizontal", 3), (17, "vertical", 5)),
        ((0, "vertical", 5), (17, "horizontal", 3)),
    )
    rows = []
    for pair_a, pair_b in windows:
        for distractors in schedules:
            for a_connected in (True, False):
                target = pair_a if a_connected else pair_b
                frames = _make_clip(pair_a, pair_b, target, distractors)
                rows.append((target, frames, target))
    return rows


def _paired_byte_and_selection(rows):
    """Pair opposite labels by placement/schedule; compare previews and reads."""
    summaries = []
    for offset in range(0, len(rows), 2):
        first, second = rows[offset:offset + 2]
        a = tuple(map(edge_xy, first[1]))
        b = tuple(map(edge_xy, second[1]))
        if first[0] == second[0]:
            raise AssertionError("paired clips must have opposite target pairs")
        selected_a = tuple(edge_policy(a)(FRAMES, lambda _: None))
        selected_b = tuple(edge_policy(b)(FRAMES, lambda _: None))
        summaries.append({
            "preview_bytes_differ": a != b,
            "selected_a": selected_a,
            "selected_b": selected_b,
            "a_correct": set(first[0]).issubset(selected_a),
            "b_correct": set(second[0]).issubset(selected_b),
        })
    return summaries


def _sum_runs(runs):
    keys = ("total", "read_count", "saved_count", "both_read", "both_saved")
    return {key: sum(run[key] for run in runs) for key in keys}


def run_control():
    """Compare #117 collision, clean holdout, and crossed decoy factorial."""
    old_rows = paired_rows()
    old_previews = tuple(tuple(precise_xy(frame) for frame in row[1]) for row in old_rows)
    new_previews = tuple(tuple(edge_xy(frame) for frame in row[1]) for row in old_rows)
    if old_previews[0] != old_previews[1]:
        raise AssertionError("the #117 precise_xy collision must remain reproduced")
    if new_previews[0] == new_previews[1]:
        raise AssertionError("the experimental edge bit must distinguish the old pair")

    old_runs = [evaluate_read([row], first_equal_preview_pair(previews), budget=2)
                for row, previews in zip(old_rows, old_previews)]
    frozen_runs = [evaluate_read([row], boundary_policy(previews), budget=2)
                   for row, previews in zip(old_rows, old_previews)]
    new_runs = [evaluate_read([row], edge_policy(previews), budget=2)
                for row, previews in zip(old_rows, new_previews)]

    clean = heldout_rows(False)
    clean_runs = [evaluate_read([row], edge_policy(tuple(map(edge_xy, row[1]))), budget=2)
                   for row in clean]
    crossed = crossed_distractor_rows()
    crossed_runs = [evaluate_read([row], edge_policy(tuple(map(edge_xy, row[1]))), budget=2)
                     for row in crossed]
    crossed_pairs = _paired_byte_and_selection(crossed)

    return {
        "old_precise_xy_bytes_equal": old_previews[0] == old_previews[1],
        "new_edge_xy_bytes_equal": new_previews[0] == new_previews[1],
        "old_pair_preview_only": _sum_runs(old_runs),
        "old_pair_frozen_precise_xy_policy": _sum_runs(frozen_runs),
        "old_pair_edge_rule": _sum_runs(new_runs),
        "heldout_clean": _sum_runs(clean_runs),
        "heldout_crossed": _sum_runs(crossed_runs),
        "crossed_pairs": crossed_pairs,
        "adjacent_distractors": run_adjacent_distractor_control(),
    }

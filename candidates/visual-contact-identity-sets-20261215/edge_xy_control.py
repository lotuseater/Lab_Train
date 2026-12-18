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
    """Paired windows at disjoint positions; distractor links vary independently."""
    windows = (((2, 3), (10, 11)), ((6, 7), (14, 15)))
    rows = []
    for pair_a, pair_b in windows:
        for a_connected in (True, False):
            target = pair_a if a_connected else pair_b
            connected_pair = pair_a if a_connected else pair_b
            distractors = ()
            if with_distractors:
                # Independent frame, orientation, and coordinate variation.
                distractors = ((0 if a_connected else 17, "horizontal", 3),
                               (17 if a_connected else 0, "vertical", 5))
            frames = _make_clip(pair_a, pair_b, connected_pair, distractors)
            rows.append((target, frames, target))
    return rows


def _sum_runs(runs):
    keys = ("total", "read_count", "saved_count", "both_read", "both_saved")
    return {key: sum(run[key] for run in runs) for key in keys}


def run_control():
    """Compare old collision, new bytes, and held-out fixed-rule selection."""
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
    old = _sum_runs(old_runs)
    frozen = _sum_runs(frozen_runs)
    new = _sum_runs(new_runs)

    clean = heldout_rows(False)
    clean_stats = _sum_runs([evaluate_read([row], edge_policy(tuple(map(edge_xy, row[1]))), budget=2)
                             for row in clean])
    decoy = heldout_rows(True)
    decoy_stats = _sum_runs([evaluate_read([row], edge_policy(tuple(map(edge_xy, row[1]))), budget=2)
                             for row in decoy])
    return {
        "old_precise_xy_bytes_equal": old_previews[0] == old_previews[1],
        "new_edge_xy_bytes_equal": new_previews[0] == new_previews[1],
        "old_pair_preview_only": old,
        "old_pair_frozen_precise_xy_policy": frozen,
        "old_pair_edge_rule": new,
        "heldout_clean": clean_stats,
        "heldout_with_independent_decoys": decoy_stats,
    }

"""Paired 18-frame control for the precise_xy preview collision in #440.

The control separates preview-only frame-index selection from the full-frame
oracle. It is synthetic information-ceiling evidence, not model accuracy.
"""
from boundary_xy import _groups, boundary_policy
from frame_budget import evaluate_read, fixed_read
from generator import components
from tiny_xy import precise_xy

CONNECTED = frozenset(((6, 2), (7, 2), (8, 2), (20, 20)))
SPLIT = frozenset(((6, 2), (8, 2), (20, 20)))
PAIR_A = (4, 5)
PAIR_B = (12, 13)


def paired_rows():
    """Return two clips with identical preview sequences and swapped target pairs."""
    def make(a_connected):
        frames = [frozenset() for _ in range(18)]
        for index in PAIR_A:
            frames[index] = CONNECTED if a_connected else SPLIT
        for index in PAIR_B:
            frames[index] = SPLIT if a_connected else CONNECTED
        target = PAIR_A if a_connected else PAIR_B
        return target, tuple(frames), target

    return make(True), make(False)


def first_equal_preview_pair(previews):
    """Preview-only tie break: choose the first of the two indistinguishable pairs."""
    for pair in (PAIR_A, PAIR_B):
        if previews[pair[0]] == previews[pair[1]]:
            return fixed_read(pair)
    return fixed_read((0, 1))


def run_control():
    rows = paired_rows()
    previews = [tuple(precise_xy(frame) for frame in row[1]) for row in rows]
    if previews[0] != previews[1]:
        raise AssertionError("the complete 18-frame preview sequences must match")
    if len(previews[0]) != 18 or any(len(frame) != 16 for frame in previews[0]):
        raise AssertionError("expected exactly 18 previews of 16 bytes")
    if precise_xy(CONNECTED) != precise_xy(SPLIT):
        raise AssertionError("the source collision no longer reproduces")
    if _groups(precise_xy(CONNECTED)) != _groups(precise_xy(SPLIT)):
        raise AssertionError("the reconstructed groups no longer collide")
    if (len(components(CONNECTED)), len(components(SPLIT))) != (2, 3):
        raise AssertionError("ground-truth component labels changed")

    # The unchanged #116 policy is evaluated against the same immutable previews.
    frozen = evaluate_read(rows, boundary_policy(previews[0]), budget=2)
    # This tie-break can select either indistinguishable target pair, never both.
    tied = evaluate_read(rows, first_equal_preview_pair(previews[0]), budget=2)
    # The oracle is intentionally label-aware and is evaluated separately per row.
    oracle_runs = [
        evaluate_read([row], fixed_read(row[0]), budget=2) for row in rows
    ]
    oracle = {
        key: sum(result[key] for result in oracle_runs)
        for key in ("total", "read_count", "saved_count", "both_read", "both_saved")
    }

    for result in (frozen, tied):
        if result["read_count"] != 4 or result["saved_count"] != 4:
            raise AssertionError("each clip must make exactly two reads and save two frames")
    if frozen["saved_indices_ceiling"] != 1:
        raise AssertionError("preview-only selected-index ceiling must be 1/2")
    if tied["both_saved"] != 1:
        raise AssertionError("the deterministic preview tie-break should hit exactly 1/2")
    if oracle != dict(total=2, read_count=4, saved_count=4, both_read=2, both_saved=2):
        raise AssertionError("oracle must read exactly twice per clip and select both targets")

    return {
        "boundary_policy": frozen,
        "preview_only_tiebreak": tied,
        "oracle": oracle,
        "preview_sequences_equal": True,
        "ground_truth_components": (2, 3),
    }

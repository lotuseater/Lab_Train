"""Selective global-coordinate stitching of same-byte precise_xy fragments.

Synthetic offline selector only. It sees 18 x 16-byte previews and may read two
full frames. No crossing labels, targets, or full-frame pixels enter selection.
"""
from collections import Counter
import math

from frame_budget import fixed_read
from tiny_xy import adapt_precise_policy, clips as _clips, precise_xy

SHIFTS = ((0, 0), (2, 0), (0, 2))


def _fragments(preview):
    out = []
    for idx, code in enumerate(preview):
        if not code >> 6:
            continue
        cx = (idx % 4) * 8 + ((code >> 3) & 7)
        cy = (idx // 4) * 8 + (code & 7)
        out.append((idx % 4, idx // 4, cx, cy, code >> 6))
    return out


def _groups(preview, radius=2.25):
    """Cluster adjacent-cell fragments only when each reconstructed object is compact."""
    fragments = _fragments(preview)
    links = {i: set() for i in range(len(fragments))}
    for i, a in enumerate(fragments):
        for j in range(i + 1, len(fragments)):
            b = fragments[j]
            adjacent = max(abs(a[0] - b[0]), abs(a[1] - b[1])) == 1
            if adjacent and math.hypot(a[2] - b[2], a[3] - b[3]) <= radius:
                links[i].add(j)
                links[j].add(i)

    seen, groups = set(), []
    for i in range(len(fragments)):
        if i in seen:
            continue
        stack, members = [i], []
        seen.add(i)
        while stack:
            k = stack.pop()
            members.append(fragments[k])
            for j in links[k]:
                if j not in seen:
                    seen.add(j)
                    stack.append(j)
        xs = [member[2] for member in members]
        ys = [member[3] for member in members]
        # This synthetic geometry permits at most a compact 2x2-cell fragment.
        # Larger/elongated clusters are ambiguous and force abstention.
        if len(members) > 4 or max(xs) - min(xs) > 3 or max(ys) - min(ys) > 3:
            return None
        groups.append((sum(xs) / len(xs), sum(ys) / len(ys)))

    if len(groups) != 2:
        return None
    return tuple(sorted((round(x, 1), round(y, 1)) for x, y in groups))


def boundary_policy(previews):
    """Preserve the frozen selector first; stitch only when it cannot select."""
    projected = []
    for frame in previews:
        centers = [cell & 63 for cell in frame if cell >> 6]
        projected.append((16, 16) if len(centers) == 2 and centers[0] == centers[1] else ())
    baseline = [i for i, centers in enumerate(projected)
                if len(centers) == 2 and centers[0] == centers[1]]
    if len(baseline) == 2:
        return fixed_read(tuple(baseline))

    signatures = [_groups(preview) for preview in previews]
    by_signature = {}
    for i, signature in enumerate(signatures):
        if signature is not None:
            by_signature.setdefault(signature, []).append(i)
    exact_pairs = [tuple(indices) for indices in by_signature.values() if len(indices) == 2]
    if len(exact_pairs) == 1:
        return fixed_read(exact_pairs[0])
    return fixed_read((0, 1))


def clips():
    """The exact #114/#115 432-clip geometry, both orientations and all areas."""
    for transpose in (False, True):
        for n in range(1, 5):
            yield from _clips(n, transpose)


def translate(row, dx, dy):
    ticks, frames, target = row
    moved = tuple(frozenset((x + dx, y + dy) for x, y in frame) for frame in frames)
    if any(not (0 <= x < 32 and 0 <= y < 32) for frame in moved for x, y in frame):
        raise ValueError("translation requires clipping")
    return ticks, moved, target


def select(previews, policy, frames=None):
    """Exercise the same cooperative read callback used by frame_budget."""
    reads, full_reads = [], []

    def read(index):
        if type(index) is not int or not 0 <= index < 18:
            raise ValueError("invalid frame index")
        if index not in reads:
            reads.append(index)
            if frames is not None:
                full_reads.append(frames[index])

    indices = tuple(policy(previews)(18, read))
    if len(indices) != 2 or len(set(indices)) != 2 or set(indices) != set(reads):
        raise ValueError("selector must read and save exactly two unique frames")
    if frames is not None and len(full_reads) != 2:
        raise ValueError("selector exceeded the two-full-frame budget")
    return indices


def evaluate(row, policy):
    ticks, frames, _ = row
    previews = tuple(precise_xy(frame) for frame in frames)
    if len(previews) != 18 or any(len(preview) != 16 for preview in previews):
        raise AssertionError("preview budget changed")
    selected = select(previews, policy, frames)
    return set(ticks).issubset(selected)


def crosses_cell(frames):
    """Diagnostic grouping only; never supplied to either selector."""
    for frame in frames:
        remaining = set(frame)
        while remaining:
            seed = remaining.pop()
            component, stack = {seed}, [seed]
            while stack:
                x, y = stack.pop()
                for point in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if point in remaining:
                        remaining.remove(point)
                        component.add(point)
                        stack.append(point)
            if len({(x // 8, y // 8) for x, y in component}) > 1:
                return True
    return False


def report():
    counts = Counter()
    for row in clips():
        base = evaluate(row, adapt_precise_policy)
        for dx, dy in SHIFTS:
            moved = translate(row, dx, dy)
            crossing = crosses_cell(moved[1])
            old = evaluate(moved, adapt_precise_policy)
            new = evaluate(moved, boundary_policy)
            counts[dx, dy, crossing, "old", base, old] += 1
            counts[dx, dy, crossing, "new", base, new] += 1
    return counts

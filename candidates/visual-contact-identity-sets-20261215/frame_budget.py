"""Offline exact observation ceiling; never a model accuracy estimate."""
from collections import Counter, defaultdict
from generator import FRAMES
from temporal_diagnostic import build

UNIFORM = tuple(round(i*(FRAMES-1)/7) for i in range(8))
ORACLE_TIMING = (4, 5, 6, 7, 9, 10, 11, 12)
FULL = tuple(range(FRAMES))


def fixed(indices):
    return lambda frames: indices


def evaluate(rows, select, budget=8):
    buckets = defaultdict(Counter)
    both = total = 0
    for ticks, frames, target in rows:
        indices = tuple(select(frames))  # no target, timing or ID
        if (len(indices) != budget or len(set(indices)) != budget
                or any(type(i) is not int or not 0 <= i < len(frames) for i in indices)):
            raise ValueError('invalid frame budget')
        indices = tuple(sorted(indices))
        key = tuple((i, frames[i]) for i in indices)
        buckets[key][tuple(sorted(set(target)))] += 1
        both += set(ticks).issubset(indices)
        total += 1
    return dict(total=total, both=both, ceiling=sum(max(c.values()) for c in buckets.values()))


def original():
    for group, frames, target in build():
        contact = group[0]
        before = (FRAMES-contact)//2
        yield (before-1, before+contact), frames, target


def heldout():
    """Small deterministic +/-2 shifts, endpoint extension, constant area.

    Padding is off trajectory, depends only on visible area, not target.
    Each shifted pair has the same full area trace (27 pixels/frame).
    """
    for ticks, frames, target in original():
        # Deterministic subset based on visible geometry of first frame.
        if min(y for x, y in frames[0]) != 6:
            continue
        for shift in (-2, 2):
            shifted = []
            for i in range(FRAMES):
                frame = frames[min(FRAMES-1, max(0, i-shift))]
                pad = frozenset((x, 0) for x in range(27-len(frame)))
                if frame & pad or len(frame) > 27:
                    raise ValueError('padding collision')
                shifted.append(frame | pad)
            yield tuple(t+shift for t in ticks), tuple(shifted), target


def main():
    for name, rows in [('original', list(original())), ('heldout', list(heldout()))]:
        for schedule, indices in [('uniform', UNIFORM), ('oracle_timing_diagnostic', ORACLE_TIMING), ('full', FULL)]:
            print(name, schedule, evaluate(rows, fixed(indices), len(indices)))


if __name__ == '__main__':
    main()

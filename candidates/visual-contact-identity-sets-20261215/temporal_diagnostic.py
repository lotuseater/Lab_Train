"""Synthetic temporal identifiability control; not training data or blind eval."""
from collections import Counter, defaultdict
from itertools import product
from generator import CONTACTS, PHASES, PLACEMENTS, FRAMES, render

BOTH = ('bounce', 'pass')
VIEWS = ('endpoints', 'before', 'after', 'both', 'full')


def build():
    for group in product(CONTACTS, PHASES, range(PLACEMENTS)):
        contact, phase, placement = group
        before = (FRAMES-contact)//2
        ticks = (before-1, before+contact)
        base = render(*group, 'bounce', 'symmetric')
        for sides in [(0, 0), *product((-1, 1), repeat=2)]:
            frames = [set(frame) for frame in base]
            for tick, side in zip(ticks, sides):
                if side:
                    marker = (16+phase+6*side, 5+2*placement)
                    if marker in frames[tick]:
                        raise ValueError('marker already visible')
                    frames[tick].add(marker)
            target = BOTH if not sides[0] else ('bounce' if sides[0] == sides[1] else 'pass',)
            yield group, tuple(map(frozenset, frames)), target


def observation(group, frames, view):
    contact = group[0]
    before = (FRAMES-contact)//2
    indices = {'endpoints': (0, FRAMES-1), 'before': (before-1,),
               'after': (before+contact,), 'both': (before-1, before+contact),
               'full': tuple(range(FRAMES))}[view]
    return tuple(frames[i] for i in indices)


def ceiling(rows, view, singleton_only=False):
    """Exact-label majority per identical visible-pixel observation; no group ID."""
    buckets = defaultdict(Counter)
    for group, frames, target in rows:
        if not singleton_only or len(target) == 1:
            buckets[observation(group, frames, view)][target] += 1
    return sum(max(counts.values()) for counts in buckets.values())


if __name__ == '__main__':
    rows = list(build())
    for view in VIEWS:
        print(view, ceiling(rows, view), ceiling(rows, view, True))

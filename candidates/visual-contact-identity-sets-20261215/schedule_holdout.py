"""Frozen fixed schedules; new geometry of the same synthetic generator only."""
from collections import Counter
from itertools import combinations, product
from generator import CONTACTS, PHASES, PLACEMENTS, FRAMES
from temporal_diagnostic import build
from frame_budget import UNIFORM, ORACLE_TIMING, evaluate_read, fixed_read

DESIGN_SHIFTS = (-2, 0, 2)
TEST_SHIFTS = (-3, -1, 1, 3)
DESIGN_PAIRS = tuple(product(PHASES, range(4)))
TEST_PAIRS = tuple(product(PHASES, range(4, PLACEMENTS)))


def fit():
    weights = Counter()
    for contact, shift in product(CONTACTS, DESIGN_SHIFTS):
        before = (FRAMES-contact)//2
        weights[before-1+shift, before+contact+shift] += 1
    # Prespecified visibility utility, not an exact-label ceiling.
    def score(indices):
        s = set(indices)
        return sum(n * (2, 3, 5)[int(a in s)+int(b in s)]
                   for (a, b), n in weights.items())
    return max(combinations(range(FRAMES), 8), key=score)


def rows(pairs, shifts):
    pairs = set(pairs)
    for (contact, phase, placement), frames, target in build():
        if (phase, placement) not in pairs:
            continue
        before = (FRAMES-contact)//2
        for shift in shifts:
            yield ((before-1+shift, before+contact+shift),
                   tuple(frames[min(FRAMES-1, max(0, i-shift))]
                         for i in range(FRAMES)), target)


def compare():
    schedules = dict(uniform=UNIFORM, oracle_timing=ORACLE_TIMING, fitted=fit())
    return {name: {key: evaluate_read(rows(pairs, shifts), fixed_read(indices))
                   for key, indices in schedules.items()}
            for name, pairs, shifts in [('design', DESIGN_PAIRS, DESIGN_SHIFTS),
                                        ('heldout', TEST_PAIRS, TEST_SHIFTS)]}


if __name__ == '__main__':
    print('fitted', fit())
    print(compare())

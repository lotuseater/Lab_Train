"""Paired synthetic stress test, not real-video accuracy or training data."""
from collections import Counter
from generator import FRAMES, disk
from temporal_diagnostic import BOTH, build


def select(frames):
    areas = list(map(len, frames))
    low = [i for i, area in enumerate(areas) if area == min(areas)]
    if low != list(range(low[0], low[-1]+1)) or low[0] == 0 or low[-1] == len(frames)-1:
        return None
    return low[0]-1, low[-1]+1


def perturb(frames, oracle):
    # Oracle-timed synthetic intervention, identical across all five variants.
    out = list(frames)
    for i in range(oracle[0]+1, oracle[1]):
        blob = disk(5+i%2, 3, 3)
        assert not (blob & frames[i])
        out[i] = frames[i] | blob
    return tuple(out)


def side(frame):
    rows = Counter(y for _, y in frame)
    if not rows:
        return None
    y = max(rows, key=lambda y: (rows[y], -y))
    xs = sorted(x for x, yy in frame if yy == y)
    if len(xs) != 10:
        return None
    centers = (xs[2], xs[7])
    base = disk(centers[0], y, 2) | disk(centers[1], y, 2)
    if not base <= frame:
        return None
    extra = frame - base
    if not extra:
        return 0
    if len(extra) != 1:
        return None
    x, yy = next(iter(extra))
    if yy != y-3 or x not in centers:
        return None
    return -1 if x == centers[0] else 1


def match(frames, pair):
    if pair is None:
        return None
    a, b = (side(frames[i]) for i in pair)
    if a is None or b is None:
        return None
    if a == b == 0:
        return BOTH
    if not a or not b:
        return None
    return ('bounce' if a == b else 'pass',)


def evaluate():
    counts = Counter()
    for group, frames, target in build():
        start = (FRAMES-group[0])//2
        oracle = (start-1, start+group[0])
        for name, clip in [('clean', frames), ('stress', perturb(frames, oracle))]:
            pair = select(clip)
            counts[name, 'total'] += 1
            counts[name, 'exact_pair'] += pair == oracle
            counts[name, 'selection_refusal'] += pair is None
            for mode, indices in [('oracle', oracle), ('blind', pair)]:
                prediction = match(clip, indices)
                counts[name, mode+'_correct'] += prediction == target
                counts[name, mode+'_refusal'] += prediction is None
    return counts


if __name__ == '__main__':
    for key, value in sorted(evaluate().items()):
        print(*key, value)

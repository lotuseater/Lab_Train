"""Offline paired mixed-resolution observation ceilings, not model accuracy."""
from collections import Counter, defaultdict


def preview(frame):
    cells = [0] * 16
    for x, y in frame:
        cells[(y // 8) * 4 + x // 8] += 1
    return tuple(n // 4 for n in cells)


def minima(previews):
    scores = tuple(map(sum, previews))
    return tuple(i for i, score in enumerate(scores) if score == min(scores))


def policy(previews, read):
    m = minima(previews)
    indices = tuple(dict.fromkeys((max(0, m[0]-1), min(len(previews)-1, m[-1]+1))))
    for i in indices:
        read(i)
    return indices


def observe(frames):
    previews = tuple(map(preview, frames))
    cache = {}
    def read(i):
        if type(i) is not int or not 0 <= i < len(frames):
            raise ValueError('invalid index')
        if i not in cache:
            if len(cache) == 2:
                raise ValueError('fine budget exhausted')
            cache[i] = frames[i]
        return cache[i]
    indices = policy(previews, read)
    fine = tuple(cache[i] for i in indices)
    m = minima(previews)
    return previews, indices, fine, len(m) != m[-1]-m[0]+1


def evaluate(rows):
    names = ('preview', 'indices', 'fine', 'joint')
    buckets = {arm: {n: defaultdict(Counter) for n in names} for arm in ('clean', 'decoy')}
    stats = {arm: Counter() for arm in buckets}
    for ticks, frames, target in rows:
        decoy = (frames[minima(tuple(map(preview, frames)))[0]], *frames[1:])
        for arm, clip in (('clean', frames), ('decoy', decoy)):
            p, i, f, broken = observe(clip)
            for name, key in zip(names, (p, i, f, (p, i, f))):
                buckets[arm][name][key][tuple(target)] += 1
            stats[arm].update(total=1, previews=len(p), reads=len(i), both=int(set(ticks).issubset(i)), disconnected=int(broken))
    return {arm: dict(stats[arm], **{n: sum(max(c.values()) for c in groups.values()) for n, groups in views.items()}) for arm, views in buckets.items()}


if __name__ == '__main__':
    from schedule_holdout import rows, TEST_PAIRS, TEST_SHIFTS
    print(evaluate(rows(TEST_PAIRS, TEST_SHIFTS)))

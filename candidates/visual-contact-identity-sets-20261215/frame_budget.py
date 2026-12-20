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



class FrameBudgetExceeded(ValueError):
    """A new frame would exceed the read budget."""


def fixed_read(indices):
    def select(length, read):
        for index in indices:
            read(index)
        return indices
    return select


def evaluate_read(rows, select, budget=8):
    """Cooperative callback contract, not Python isolation.

    Read trace includes order; saved indices are canonicalized.
    Ceilings are empirical exact-label majority counts.
    """
    if type(budget) is not int or budget < 0:
        raise ValueError('invalid budget')
    buckets = {name: defaultdict(Counter) for name in
               ('read_indices', 'read_pixels', 'saved_indices', 'saved_pixels')}
    total = read_count = saved_count = both_read = both_saved = 0
    for ticks, frames, target in rows:
        cache = {}

        def read(index):
            if type(index) is not int or not 0 <= index < len(frames):
                raise ValueError('invalid frame index')
            if index not in cache:
                if len(cache) >= budget:
                    raise FrameBudgetExceeded('read budget exhausted')
                cache[index] = frames[index]
            return cache[index]

        saved = tuple(select(len(frames), read))
        if (any(type(i) is not int or i not in cache for i in saved)
                or len(set(saved)) != len(saved)):
            raise ValueError('saved indices must be unique and read')
        saved = tuple(sorted(saved))
        trace = tuple(cache)
        label = tuple(sorted(set(target)))
        for name, key in (
            ('read_indices', trace),
            ('read_pixels', tuple((i, cache[i]) for i in trace)),
            ('saved_indices', saved),
            ('saved_pixels', tuple((i, cache[i]) for i in saved)),
        ):
            buckets[name][key][label] += 1
        total += 1
        read_count += len(trace)
        saved_count += len(saved)
        both_read += set(ticks).issubset(cache)
        both_saved += set(ticks).issubset(saved)
    return dict(total=total, read_count=read_count, saved_count=saved_count,
                both_read=both_read, both_saved=both_saved,
                **{name + '_ceiling': sum(max(c.values()) for c in groups.values())
                   for name, groups in buckets.items()})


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
            print(name, schedule, 'read_budget',
                  evaluate_read(rows, fixed_read(indices), len(indices)))


if __name__ == '__main__':
    main()

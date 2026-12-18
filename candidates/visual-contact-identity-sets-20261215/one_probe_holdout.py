"""Frozen one-probe negative control from issue 440 comment 7840872724.
Timing/translation holdout, not independent geometry or model accuracy.
"""
from types import MappingProxyType
from frame_budget import evaluate_read
from schedule_holdout import DESIGN_PAIRS, DESIGN_SHIFTS, TEST_PAIRS, TEST_SHIFTS, rows

TABLE = MappingProxyType({
    216: (1,5,6,7,10,11,13,14),
    218: (0,1,2,7,8,9,11,12),
    214: (0,1,2,3,4,8,9,12),
    212: (0,1,2,3,4,5,6,10),
})
FALLBACK = (1,3,4,5,7,8,9,11)


def probe_key(frame):
    points = sorted(frame, key=lambda p: (p[1], p[0]))
    if not points:
        return None
    return 100*(len(points)//13) + points[-1][0] - points[0][0]


class OneProbe:
    def __init__(self):
        self.fallback_count = 0

    def __call__(self, length, read):
        if length != 18:
            raise ValueError("expected 18 frames")
        key = probe_key(read(1))
        if key not in TABLE:
            self.fallback_count += 1
        indices = TABLE.get(key, FALLBACK)
        for index in indices:
            if index != 1:
                read(index)
        return indices


def evaluate_probe(data):
    policy = OneProbe()
    def checked(length, read):
        seen = set()
        def tracked(index):
            frame = read(index)
            seen.add(index)
            return frame
        saved = tuple(policy(length, tracked))
        if len(seen) != 8 or len(saved) != 8 or set(saved) != seen:
            raise ValueError("expected eight unique reads and saves per clip")
        return saved
    result = evaluate_read(data, checked)
    result["fallback_count"] = policy.fallback_count
    result["fallback_rate"] = policy.fallback_count / result["total"] if result["total"] else 0.0
    return result


def compare_probe():
    return {name: evaluate_probe(rows(pairs, shifts))
            for name, pairs, shifts in (
                ("design", DESIGN_PAIRS, DESIGN_SHIFTS),
                ("heldout", TEST_PAIRS, TEST_SHIFTS))}


if __name__ == "__main__":
    print(compare_probe())

#!/usr/bin/env python3
import collections
from fractions import Fraction
from expansion import expansion_rows, FAMILIES
from generate import make_rows
from verify import main as verify_original

def main():
    verify_original()
    original, extra = list(make_rows()), list(expansion_rows())
    all_rows = original + extra
    assert len({r["id"] for r in all_rows}) == len({r["problem"] for r in all_rows}) == len(all_rows)
    assert collections.Counter(r["split"] for r in all_rows) == {"train_candidate": 6912, "public_dev": 768}
    grouped = collections.defaultdict(list)
    for r in all_rows:
        grouped[r["group_id"]].append(r)
    assert len(grouped) == 480
    assert sum(g[0]["split"] == "train_candidate" for g in grouped.values()) == 432
    for g in grouped.values():
        assert len(g) == 16 and len({r["split"] for r in g}) == 1
        if g[0]["family"] not in FAMILIES:
            continue
        for q in ("predictive", "posterior"):
            vals = []
            for k in (2,8):
                rowset = {r["answer_exact"] for r in g if r["variant"] == f"strength-{k}" and r["query"] == q}
                assert len(rowset) == 1
                vals.append(Fraction(rowset.pop()))
            lo,hi = vals
            if q == "predictive":
                assert lo < hi
            elif g[0]["family"] == "serial-relay":
                assert lo == hi  # B gives no extra evidence about state once A is known.
            else:
                assert lo > hi  # More reliance on the shared channel lowers confidence.
    print("Verified 7,680 unique prompts; 6,912 training, 768 public development, 432 training groups.")

if __name__ == "__main__":
    main()

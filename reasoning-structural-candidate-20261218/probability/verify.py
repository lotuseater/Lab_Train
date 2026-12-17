#!/usr/bin/env python3
import collections
import hashlib
import json
from fractions import Fraction
from generate import make_rows

def main():
    rows = list(make_rows())
    counts = collections.Counter(r["split"] for r in rows)
    assert counts == {"train_candidate": 2304, "public_dev": 256}
    assert len(rows) == len({r["id"] for r in rows}) == len({r["problem"] for r in rows})
    groups = collections.defaultdict(list)
    for row in rows:
        groups[row["group_id"]].append(row)
    assert len(groups) == 160
    for rows_in_group in groups.values():
        assert len(rows_in_group) == 16
        assert len({r["split"] for r in rows_in_group}) == 1
        assert collections.Counter(r["language"] for r in rows_in_group) == {"uk": 8, "en": 8}
        for query in ("predictive", "posterior"):
            exact = {}
            for variant in ("copy", "independent"):
                labels = {r["answer_exact"] for r in rows_in_group if r["query"] == query and r["variant"] == variant}
                assert len(labels) == 1  # Across both languages and wording orders.
                exact[variant] = Fraction(labels.pop())
            assert 0 < exact["copy"] < 1 and 0 < exact["independent"] < 1
            assert (exact["copy"] > exact["independent"]) == (query == "predictive")
    encoded = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows).encode()
    assert hashlib.sha256(encoded).hexdigest() == "1c9db4fc4e9bf80432d57bf305b5fa0af86d2e1c5298b2715027748baa49a259"
    print("Verified 2,560 rows, 160 isolated groups and paired-answer invariants.")

if __name__ == "__main__":
    main()


"""Matched variation plus fresh confirmation, defined after the original screen."""
from pathlib import Path
from prepare import make, known, short, novel
import random

def vary(rows, seed, confirm=False):
    rng = random.Random(seed)
    for a, b in zip(rows[::2], rows[1::2], strict=True):
        tokens = a.split("\t")[-1].split()
        result = []
        for t in tokens:
            if t in ("looks","describes"):
                result.extend(["sometimes","also"] if confirm else
                              rng.choice([[],["often"],["very","often","also"]]))
            result.append(t)
        assert len(result)<=21
        for row in (a,b):
            q,i,j,k,l,s = row.split("\t")
            assert tokens == s.split()
            yield "\t".join([q]+[str(result.index(tokens[int(x)])) for x in (i,j,k,l)]+[" ".join(result)])

def panels():
    yield "varied", list(vary(list(make(824,1024,known,"train")),716))
    for group, pool in (("known",known), ("new",short), ("long",novel)):
        for order in ("forward","reverse","within","mixed","gap","three"):
            base = list(make(992, 128, pool, "mixed" if order in ("gap","three") else order,
                             count=3 if order=="three" else 2))
            yield "confirm_"+group+"_"+order, list(vary(base,992,True)) if order=="gap" else base

if __name__=="__main__":
    for name, rows in panels():
        Path(__file__).with_name(name+".tsv").write_text("\n".join(rows)+"\n")

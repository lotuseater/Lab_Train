"""Matched fresh stress test. The queried speaker is also a different report's subject."""
from pathlib import Path
from prepare import make, short, sources
import random

def stress():
    # Simultaneous renaming, preserving both statements' surface structure.
    for order in ("forward", "reverse", "within", "mixed"):
        rows = list(make(1137, 128, short, order))
        for mode in ("plain","fresh","repeat"):
            result = []
            for idx,row in enumerate(rows):
                q,i,j,k,l,s = row.split("\t")
                words = s.split()
                if mode != "plain":
                    p = words.index(q)
                    name, other = words[int(i)], words[int(k)]
                    if mode == "fresh":
                        options = [x for x in short if x not in (name,other)]
                        pair = random.Random(230 + idx//2).sample(options,2)
                        name, other = pair[idx%2], pair[1-idx%2]
                    words[p] = other
                    second = next(n for n,w in enumerate(words) if w in sources)
                    words[second] = name
                    q = other
                result.append("\t".join([q,i,j,k,l," ".join(words)]))
            yield mode+"_"+order,result

if __name__ == "__main__":
    for label,rows in stress():
        Path(__file__).with_name(label+".tsv").write_text("\n".join(rows)+"\n")

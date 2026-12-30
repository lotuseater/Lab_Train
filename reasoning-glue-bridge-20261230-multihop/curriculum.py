"""Alternative training mixture and two controls for the same held texts."""
from pathlib import Path
import random
from generate import panels, words

root=Path(__file__).resolve().parent
lookup=dict(pair.split(":")[::-1] for pair in words)
rng=random.Random(8530)

def rewrite(row,level):
    query,*rest=row
    if level:
        query=lookup[query]
        if level==2:
            x=rest[-1].split()
            query=x[x.index(query)+2]
            if query not in ("he","she","they"):
                query=x[x.index(query,10)+2]
    return "\t".join([query,*rest])

for name,rows in panels.items():
    if name=="train":
        out=[]
        for i in range(0,len(rows),2):
            level=rng.choice([0,0,1,2])
            out.extend(rewrite(row,level) for row in rows[i:i+2])
        (root/"mix.tsv").write_text("\n".join(out)+"\n")
    else:
        for level,kind in [(1,"title"),(2,"direct")]:
            out=[rewrite(row,level) for row in rows]
            (root/(kind+"_"+name+".tsv")).write_text("\n".join(out)+"\n")

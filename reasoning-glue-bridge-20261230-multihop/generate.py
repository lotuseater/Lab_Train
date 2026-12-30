"""Query an occupation via a badge and pronoun, then return person, trait and color."""
from pathlib import Path
import sys
import random

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "reasoning-glue-bridge-20261230-semantic"))
from prepare import build, fresh, people, words

def worlds(seed, n, panel):
    rng = random.Random(seed+1)
    rows = iter(build(seed, n, "chain"))
    for _ in range(n):
        a,b = next(rows).split("\t"),next(rows).split("\t")
        x = a[-1].split()
        tags = rng.sample("circle square star triangle heart diamond".split(),2)
        colors = rng.sample("red green blue yellow purple pink white brown".split(),2)
        order = rng.sample([0,1],2)
        short = rng.random() < .35 if panel=="train" else panel=="short"
        intro = x[:10]
        if not short:
            for i in range(2):
                intro[5*i+3] = tags[i]
            for i in order:
                intro += [tags[i],"means",x[3+5*(i^(panel in ("relay","double")))],"."]
        if panel in ("swap","double"):
            intro[1],intro[6] = intro[6],intro[1]
        names = [x[int(row[1])] for row in (a,b)]
        traits = [x[int(row[2])] for row in (a,b)]
        doc = intro[:]
        for j,t in enumerate(x[10:],10):
            if panel=="bare" and j in (15,16) and t in ("and",".",";"):
                continue
            doc.append(t)
            if t in names:
                color=colors[names.index(t)]
                if rng.randrange(2):
                    doc.extend(["in",color])
                else:
                    doc[-1:] = [color,"team",t]
        labels = [[doc.index(t) for t in triple] for triple in zip(names,traits,colors)]
        if panel=="train":
            doc = [people[fresh.index(t)] if t in fresh else t for t in doc]
        assert len(doc)<=36 and len(set(sum(labels,[])))==6
        for i,row in enumerate((a,b)):
            k = i^(panel in ("swap","relay"))
            yield "\t".join(map(str,[row[0],*labels[k],*labels[1-k]," ".join(doc)]))

panels = {}
for p in "train short long swap relay double bare".split():
    rows = list(worlds(8310,1536,p) if p=="train" else worlds(8311,128,p))
    assert len(rows) == len(set(rows))
    panels[p] = [r.split("\t") for r in rows]
    (root/(p+".tsv")).write_text("\n".join(rows)+"\n")

for p,rows in panels.items():
    for q,*rest in rows:
        x=rest[-1].split()
        a,b,c=map(int,rest[:3])
        title=dict(pair.split(":")[::-1] for pair in words)[q]
        code=x[x.index(title)+2]
        if code not in ("she","they","he"):
            code=x[x.index(code,10)+2]
        start=18 if x[11]=="means" else 10
        assert abs(c-a)==2 and x[(a+c)//2] in ("in","team")
        assert x.index(code,start) in (min(a,b,c)-2,max(a,c,b)+3)

for a,b,c,d in zip(*(panels[p] for p in ("long","swap","relay","double"))):
    assert a[:7]==d[:7] and b[:7]==c[:7]
    assert a[1:4]==b[4:7] and a[4:7]==b[1:4]
    assert all(z[-1].split()[18:]==a[-1].split()[18:] for z in (b,c,d))

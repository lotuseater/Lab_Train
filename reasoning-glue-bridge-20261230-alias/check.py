"""Validate the text and counterfactual pairing independently of the generator."""
from prepare import panels
from pathlib import Path
if not __debug__:
    raise RuntimeError("enable assertions")
allrows={}
for tag,expected in panels():
    rows=Path(__file__).with_name(tag+".tsv").read_text().splitlines()
    assert expected==rows and len(rows)==len(set(rows))
    allrows[tag]=[line.split("\t") for line in rows]
    for n,(q,i,j,k,l,doc) in enumerate(allrows[tag]):
        a,b,body=doc.split(" . ",2)
        keys={}
        for desc in (a,b):
            p,r=desc.split(" is ")
            name,role=(p,r) if p[0].isupper() else (r,p)
            keys[role.split()[-1]]=name
        source=keys.get(q,q)
        assert source in keys.values()
        who,trait=doc.split()[int(i)],doc.split()[int(j)]
        assert who[0].isupper() and trait.islower()
        clauses=[who+" looks "+trait, trait+" describes "+who]
        assert any(source+" says "+s in body or s+" , says "+source in body for s in clauses)
        twin=allrows[tag][n^1]
        assert twin[0]!=q and twin[5]==doc and twin[1:5]==[k,l,i,j]
        assert len(doc.split())<=28
for a,b,d in zip(allrows["alias"],allrows["swap"],allrows["direct"],strict=True):
    assert a[0]==b[0] and a[1:5]==b[3:5]+b[1:3]
    assert a[-1].split(" . ",2)[-1]==b[-1].split(" . ",2)[-1]
    assert a[1:]==d[1:]
train={r[-1] for r in allrows["train"]}
assert not any(r[-1] in train for p in allrows if p!="train" for r in allrows[p])
print(sum(map(len,allrows.values())), "rows verified")

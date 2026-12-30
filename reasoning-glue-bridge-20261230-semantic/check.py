"""Decode the published controlled English and verify the paired interventions."""
from pathlib import Path
from prepare import datasets, words, unseen, sources, held, fresh

if not __debug__:
    raise RuntimeError("enable assertions")
syn={}
for item in words+unseen:
    x,y=item.split(":")
    syn[x]=y
    syn[y]=x
data={}
for tag,expected in datasets():
    panel=tag.removeprefix("confirm_")
    rows=Path(__file__).with_name(tag+".tsv").read_text().splitlines()
    assert rows==expected
    assert len(rows)==len(set(rows))
    data[tag]=[row.split("\t") for row in rows]
    for n,(q,i,j,k,l,doc) in enumerate(data[tag]):
        a,b,body=doc.split(" . ",2)
        mappings={}
        for clause in (a,b):
            if " is the " in clause:
                name,title=clause.split(" is the ")
                mappings[name]=name
                mappings[title]=name
            else:
                name,form=clause.split(" uses ")
                mappings[name.removeprefix("the ")]=form
        if panel in ("synonym","reverse","novel","chain","swap","bare"):
            assert q not in doc.split()
        ref=mappings[q] if q in mappings else mappings[syn[q]]
        verb="say" if ref=="they" else "says"
        text=doc.split()
        assert len(text)<=24
        person,trait=text[int(i)],text[int(j)]
        assert person[0].isupper() and trait.islower()
        choices=(person+" looks "+trait,trait+" describes "+person)
        assert any(ref+" "+verb+" "+s in body or s+" , "+verb+" "+ref in body for s in choices)
        twin=data[tag][n^1]
        assert twin[0]!=q and twin[-1]==doc and twin[1:5]==[k,l,i,j]
        if panel=="train":
            assert not set(text+[q]) & (set(fresh+held)|set(t for w in unseen for t in w.split(":")))
original={r[-1] for p in data if not p.startswith("confirm_") for r in data[p]}
assert not any(r[-1] in original for p in data if p.startswith("confirm_") for r in data[p])
for a,b in zip(data["chain"]+data["confirm_chain"],data["swap"]+data["confirm_swap"],strict=True):
    assert a[0]==b[0] and a[1:5]==b[3:5]+b[1:3]
    assert a[-1].split(" . ",2)[2]==b[-1].split(" . ",2)[2]
print(sum(map(len,data.values())), "rows verified")

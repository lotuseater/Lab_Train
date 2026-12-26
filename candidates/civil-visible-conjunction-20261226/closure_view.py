"""Derived supplied-premise control; never mix with natural-language data."""
import argparse,hashlib,json
from pathlib import Path
from build import ROOT,read,write
from score import FIELDS
def view(keys):
    d={}
    for k in keys:
        a=k["answer"];l=k["language"];src=sorted(k["sources"])
        # Independent canonicalized input, no raw story, no gold status in prompt.
        evidence=json.dumps({f:a[f] for f in FIELDS},sort_keys=True)
        if l=="uk":
            q=f"Коди джерел: {', '.join(src)}. Чинні первинні свідчення: {evidence}. Кожне p — підтримка відповідної обставини, n — спростування. Для кон’юнкції підтримка потребує обох p, спростування хоча б одного n. Дай один символ: S лише підтримка, R лише спростування, C обидва, U жодне."
        else:
            q=f"Source codes: {', '.join(src)}. Live original testimony: {evidence}. Each p is support for its circumstance, n is refutation. The conjunction requires both p for support and at least one n for refutation. Give one symbol: S support only, R refutation only, C both, U neither."
        id=hashlib.sha256(("supplied:"+q).encode()).hexdigest()[:24]
        row=d.setdefault(id,dict(id=id,prompt=q,status=a["status"],group=k["group"],language=l,parents=[]))
        if row["status"]!=a["status"] or row["group"]!=k["group"]:raise ValueError("inconsistent deduplicated view")
        row["parents"].append(k["id"])
    return sorted(d.values(),key=lambda x:x["id"])
def supplied_score(rows,pred):
    p={}
    for x in pred:
        if set(x)!={"id","raw"} or x["id"] in p:raise ValueError("prediction")
        p[x["id"]]=x["raw"]
    if set(p)!={r["id"] for r in rows}:raise ValueError("coverage")
    n=len(rows);correct=[r for r in rows if isinstance(p[r["id"]],str) and p[r["id"]].strip()==r["status"]]
    return dict(unique=n,correct=len(correct),parents=sum(len(r["parents"]) for r in rows),parents_correct=sum(len(r["parents"]) for r in correct))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("split",choices=["dev","test"]);p.add_argument("operation",choices=["export","score"]);p.add_argument("file",type=Path);a=p.parse_args()
    rows=view(read(ROOT/f"{a.split}.key.ndjson"))
    if a.operation=="export":write(a.file,[{f:r[f] for f in ("id","prompt")} for r in rows])
    else:print(json.dumps(supplied_score(rows,read(a.file))))

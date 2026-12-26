"""Reverse-check rendered text against authored slots, without using build's
world enumeration, label functions, or metadata to derive the verdict.
This is a template-level consistency check, NOT general NL understanding.
"""
import argparse
import gzip
import json
import re
import string
from pathlib import Path

ROOT=Path(__file__).resolve().parent

def templates(file):
    table={}
    for l in (ROOT/file).read_text().splitlines():
        if not l or l.startswith("#"):continue
        g,s,lang,*f=l.split("|")
        table[(g,lang)]=f
    return table

def pattern(template, slots):
    out=[]
    for literal,field,fmt,conv in string.Formatter().parse(template):
        out.append(re.escape(literal))
        if field is None:continue
        if fmt or conv or field not in slots:raise ValueError(field)
        out.append("(?P<"+field+">"+"|".join(map(re.escape,slots[field]))+")")
    return "".join(out)

def inverse_e(row, fields):
    target,foil1,foil2,context,first,second,q1,q2=fields
    ids=(target,foil1,foil2)
    # Prefix group names so the two independent records can both bind p/n/u.
    a=pattern(first,{k:ids for k in "pnu"})
    b=pattern(second,{k:ids for k in "pnu"})
    b=b.replace("(?P<","(?P<b_")
    questions="(?:"+re.escape(q1.format(t=target))+"|"+re.escape(q2.format(t=target))+")"
    m=re.fullmatch(re.escape(context)+" "+a+" "+b+"\n\n"+questions,row["prompt"])
    if not m: raise ValueError("rendered evidence text did not reverse-parse")
    signs=[]
    parsed=[]
    for pre in ("","b_"):
        vals=[m.group(pre+x) for x in "pnu"]
        if sorted(vals)!=sorted(ids):raise ValueError("non-permutation in rendered source")
        parsed.append([ids.index(v) for v in vals])
        signs.append(vals.index(target))
    # Independent truth table: 0 supports, 1 opposes, 2 no observation.
    labels=[["supported","conflicting","supported"],
            ["conflicting","refuted","refuted"],
            ["supported","refuted","unknown"]]
    label=labels[signs[0]][signs[1]]
    if parsed!=row["sources"] or label!=row["label"]:raise ValueError("evidence render / metadata mismatch")
    return label

def inverse_f(row,fields):
    n1,n2,context,attribute,fact,decision,q1,q2=fields
    names=(n1.split("~"),n2.split("~"))
    nominatives=[x[0] for x in names]
    slots={k:nominatives for k in "abpn"}
    for k in "dr":
        slots[k]=nominatives
        slots[k+"_dat"]=[x[1] for x in names]
        slots[k+"_gen"]=[x[2] for x in names]
    m=re.fullmatch(re.escape(context)+" "+pattern(attribute,slots)+" "+pattern(fact,slots)+" "+pattern(decision,slots)+"\n\n(?:"+re.escape(q1)+"|"+re.escape(q2)+")",row["prompt"])
    if m is None:raise ValueError("rendered ethics text did not reverse-parse")
    d=m.groupdict()
    def get(k):
        key=next(x for x in d if x==k or x.startswith(k+"_"))
        tense={"":0,"_dat":1,"_gen":2}[key[len(k):]]
        matches=[i for i,x in enumerate(names) if x[tense]==d[key]]
        if len(matches)!=1:raise ValueError("ambiguous name binding")
        return matches[0]
    if any(get(x)==get(y) for x,y in (("a","b"),("p","n"),("d","r"))):
        raise ValueError("non-permutation in rendered ethics text")
    label="consistent" if get("p")==get("d") else "inconsistent"
    if (get("a"),get("p"),get("d"))!=(row["attribute_assignment"],row["fact_assignment"],row["decision_assignment"]) or label!=row["label"]:
        raise ValueError("ethics render / metadata mismatch")
    return label

def check(row,tables):
    kind=row["task"]
    group=row["group_id"].split("-",2)[2]
    fields=tables[kind][(group,row["language"])]
    return (inverse_e if kind=="evidence" else inverse_f)(row,fields)

def get_tables():
    return dict(evidence=templates("evidence.tsv"),ethics=templates("ethics.tsv"))

def main():
    tables=get_tables()
    n=0
    for path in sorted(ROOT.glob("*.jsonl.gz")):
        with gzip.open(path,"rt",encoding="utf-8") as f:
            for l in f:
                check(json.loads(l),tables)
                n+=1
    print(f"reverse-render consistency: {n}/{n} rows")
    assert n==1152

if __name__=="__main__": main()

"""Opt-in wording revision of the frozen #171 corpus; never rewrite original files."""
import argparse,gzip,hashlib,json
from collections import Counter,defaultdict
from pathlib import Path
from string import Formatter
from build import ROOT,SPLITS,LABELS,load,norm,words
from inverse_check import bind,check

def verify_sources():
    for line in (ROOT/"WORDING-V2-SOURCES.tsv").read_text().splitlines():
        if line.startswith("#"):continue
        path,sha=line.split("\t")
        data=(ROOT/path).read_bytes()
        actual=hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()
        if sha!=actual:raise ValueError(("frozen source mismatch",path,sha,actual))

def validate_templates(a,b):
    for template,expected in ((a,("w","k1","k2")),(b,("x","y","z"))):
        fields=[k for _,k,_,_ in Formatter().parse(template) if k is not None]
        if sorted(fields)!=sorted(expected):raise ValueError("slots")

def load_revision():
    rev={}
    for line in (ROOT/"wording-v2.psv").read_text().splitlines():
        if not line or line.startswith("#"):continue
        g,l,a,b=line.split("|")
        if (g,l) in rev:raise ValueError("duplicate revision")
        validate_templates(a,b)
        rev[g,l]=(a,b)
    if set(rev)!=set(load()):raise ValueError("template coverage")
    return rev

def decode(row,fields):
    ids=fields[:3];lines=row["prompt"].splitlines()
    names=("А","Б","В") if row["language"]=="uk" else ("A","B","C")
    signs=[]
    for i,(t,n) in enumerate(zip(("09:00","09:15","09:30"),names)):
        prefix=f"{t} {n}: "
        if not lines[i+2].startswith(prefix):raise ValueError("initial prefix")
        d=bind(fields[i+4],lines[i+2][len(prefix):],{k:ids for k in "pnu"})
        if set(d.values())!=set(ids):raise ValueError("initial slots")
        signs.append({v:k for k,v in d.items()})
    edits=[]
    for i,t,n,ks in ((6,"11:00",names[0],("w","k1","k2")),(7,"12:00",names[1],("x","y","z"))):
        prefix=f"{t} {n}: "
        if not lines[i].startswith(prefix):raise ValueError("revision prefix")
        d=bind(fields[i+2],lines[i][len(prefix):],{k:ids for k in ks})
        if set(d.values())!=set(ids):raise ValueError("revision slots")
        edits.append(d)
    return signs,edits

def signatures(decoded,ids):
    """Independent ledger for every field and both receipt times, from text slots."""
    states,edits=decoded
    before=[dict(x) for x in states]
    after=[dict(x) for x in states]
    after[0][edits[0]["w"]]="u"
    x,y=edits[1]["x"],edits[1]["y"]
    after[1][x],after[1][y]=before[1][y],before[1][x]
    def sig(records):
        out={}
        for i in ids:
            p=tuple(k for k,r in zip("ABC",records) if r[i]=="p")
            n=tuple(k for k,r in zip("ABC",records) if r[i]=="n")
            out[i]=( ("conflicting" if p and n else "supported" if p else "refuted" if n else "unknown"),p,n)
        return out
    return sig(before),sig(after)

def repair(row,fields,templates):
    validate_templates(*templates)
    check(row,fields)
    old_dec=decode(row,fields)
    lines=row["prompt"].splitlines()
    newfields=list(fields);newfields[8:10]=templates
    for i,tmp,d in zip((6,7),templates,old_dec[1]):
        prefix=lines[i].split(": ",1)[0]+": "
        lines[i]=prefix+tmp.format(**d)
    fixed=dict(row,prompt="\n".join(lines))
    check(fixed,newfields)
    new_dec=decode(fixed,newfields)
    if old_dec!=new_dec or signatures(old_dec,fields[:3])!=signatures(new_dec,fields[:3]):
        raise ValueError("semantic drift")
    return fixed,old_dec

def audit():
    verify_sources();stories=load();rev=load_revision()
    original=[];fixed=[];counts=defaultdict(Counter);groups=defaultdict(list)
    for split in SPLITS:
        with gzip.open(ROOT/f"{split}.jsonl.gz","rt",encoding="utf-8") as f:
            for line in f:
                row=json.loads(line);g,l=row["group_id"],row["language"];fields=stories[g,l][1]
                new,dec=repair(row,fields,rev[g,l]);original.append(row);fixed.append(new)
                c=counts[split];states,edits=dec
                c["rows"]+=1
                c["A_target_initially_unknown"]+=states[0][edits[0]["w"]]=="u"
                c["A_untouched_includes_unknown"]+=states[0][edits[0]["w"]]!="u"
                c["B_swap_includes_unknown"]+=any(states[1][edits[1][x]]=="u" for x in ("x","y"))
                c["B_untouched_unknown"]+=states[1][edits[1]["z"]]=="u"
                c["all_scope_snapshot_checks"]+=6
                c["metadata_identical"]+=all(row[k]==new[k] for k in row if k!="prompt") and set(row)==set(new)
                changed=[i for i,(x,y) in enumerate(zip(row["prompt"].splitlines(),new["prompt"].splitlines())) if x!=y]
                if changed!=[6,7]:raise ValueError(("unexpected edit",row["id"],changed))
                c["two_lines_changed"]+=1
                groups[row["template_id"],row["cutoff"]].append(new)
    for rs in groups.values():
        if Counter(r["label"] for r in rs)!=dict.fromkeys(LABELS,6):raise ValueError("label balance")
        if len({tuple(sorted(Counter(words(r["prompt"])).items())) for r in rs})!=1:raise ValueError("word bag")
        if len({tuple(sorted(Counter(r["prompt"]).items())) for r in rs})!=1:raise ValueError("character bag")
    if len({r["id"] for r in fixed})!=len(fixed) or len({norm(r["prompt"]) for r in fixed})!=len(fixed):raise ValueError("duplicate repaired rows")
    return fixed,dict(counts={k:dict(v) for k,v in counts.items()},rows=len(fixed),unique_prompts=len(fixed),balanced_bag_strata=len(groups),template_pairs=len(rev),source_blobs_verified=6)

def emit(fixed,where):
    where=Path(where).resolve()
    if where==ROOT or ROOT in where.parents:raise ValueError("choose a separate output directory, outside frozen corpus")
    where.mkdir(parents=True,exist_ok=False)
    for s in SPLITS:
        with (where/f"{s}.jsonl.gz").open("wb") as raw:
            with gzip.GzipFile(filename="",mode="wb",fileobj=raw,mtime=0) as f:
                for r in fixed:
                    if r["split"]==s:f.write((json.dumps(r,ensure_ascii=False,sort_keys=True)+"\n").encode())
    (where/"REVISION.txt").write_text("wording-v2; paired alternative, NOT additional independent data. IDs match frozen originals. Do not mix versions.\n")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output");a=p.parse_args()
    fixed,report=audit()
    if a.output:emit(fixed,a.output)
    print(json.dumps(report,sort_keys=True,indent=2))

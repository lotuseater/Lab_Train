"""Dev-only independent audit of actual Lab Native #3006 read_format.
No new prompts/model runs. Compare first-line and complete raw readings.
"""
import argparse,hashlib,json,subprocess,unicodedata,tempfile
from collections import Counter
from pathlib import Path
from build import ROOT,read,dumps
from score import classify,score,compare
LAB_SOURCE="results/civil-format-1226"
FIXTURES="tools/lab-nn/tests/fixtures"
PANEL=f"{FIXTURES}/civil_format_dev_v1.jsonl"
KEY=f"{FIXTURES}/civil_format_dev_v1.key.jsonl"
MANIFEST=f"{FIXTURES}/civil_format_dev_v1.manifest.json"
FIXTURE="tools/lab-native/tests/eval_panel/result_civil_format.json"
LOCAL={"dev.jsonl":"5b9a23facf20cc03a19cebfbb81c1cfaa8c66984","dev.key.ndjson":"a95693852493168ad54102d7258674bfadcf812c","score.py":"4ac0c1c5db2370e8f0c0f73b11ea9a626fd2a86f"}
def blob(path):
    b=Path(path).read_bytes();return hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def verify(lab):
    pins={}
    for line in (ROOT/"NATIVE-SOURCES.tsv").read_text().splitlines()[1:]:
        p,h=line.split("\t")
        if p in pins or blob(lab/p)!=h:raise ValueError("native source drift: "+p)
        pins[p]=h
    if len(pins)!=11:raise ValueError("native pin count")
    for f,h in LOCAL.items():
        if blob(ROOT/f)!=h:raise ValueError("Lab_Train source drift: "+f)
    m=json.loads((lab/MANIFEST).read_text())
    for field,p in (("source_sha256",f"{LAB_SOURCE}/dev.jsonl"),("key_source_sha256",f"{LAB_SOURCE}/dev.key.ndjson"),("panel_sha256",PANEL),("key_sha256",KEY)):
        if m[field]!=sha(lab/p):raise ValueError("manifest drift: "+p)
    for n in ("dev.jsonl","dev.key.ndjson"):
        if (ROOT/n).read_bytes()!=(lab/LAB_SOURCE/n).read_bytes():raise ValueError("copied source differs")
    keys=read(ROOT/"dev.key.ndjson")
    raw={r["id"]:r for r in read(ROOT/"dev.jsonl")}
    panel={r["id"]:r for r in read(lab/PANEL)};nk={r["id"]:r for r in read(lab/KEY)}
    if len(keys)!=48 or len(raw)!=48 or len(panel)!=48 or len(nk)!=48:raise ValueError("coverage")
    if not ({k["id"] for k in keys}==set(raw)==set(nk)==set(panel)):raise ValueError("coverage")
    for k in keys:
        i=k["id"];p=panel[i];n=nk[i]
        ref=k["aliases"][0] if k["mode"]=="plain" else json.dumps({"answer":k["aliases"][0]},ensure_ascii=False)
        if any(p[f]!=k[f] for f in ("group","language")) or p["prompt"]!=raw[i]["prompt"] or p["text"]!=p["prompt"]+"\n"+ref or n["reference"]!=ref:raise ValueError("prompt/reference mismatch")
        # Native source uses finite classes, copied without translation.
        for a,b in (("format_mode","mode"),("format_aliases","aliases"),("format_foil","foil"),("format_other","other")):
            if n[a]!=k[b]:raise ValueError("key mismatch")
    return keys,panel,nk,pins
def first_line(raw):
    return next((s.strip(" \t\r") for s in raw.split("\n") if s.strip(" \t\r")),"")
def later_lines(raw):
    z=[s.strip(" \t\r") for s in raw.split("\n") if s.strip(" \t\r")]
    return z[1:]
def render(k,answer,mode=None):
    return answer if (mode or k["mode"])=="plain" else dumps({"answer":answer})
CASES=("gold","gold_then_wrong","wrong_then_gold","gold_then_neutral","gold_repeated","leading_blank","pretty_object","escaped_key","duplicate_key","escaped_duplicate_key","nfd_alias","wrong_correct_form","opposite_form")
def control(k,case):
    a=k["aliases"][0];b=k["foil"][0];good=render(k,a);bad=render(k,b)
    if case=="gold":return good
    if case=="gold_then_wrong":return good+"\n"+bad
    if case=="wrong_then_gold":return bad+"\n"+good
    if case=="gold_then_neutral":return good+"\n"+("Додаткові слова." if k["language"]=="uk" else "Additional words.")
    if case=="gold_repeated":return good+"\n"+good
    if case=="leading_blank":return "\n \t\r\n"+good+"\n"
    if case=="pretty_object":return json.dumps({"answer":a},ensure_ascii=False,indent=2) if k["mode"]=="object" else good
    if case=="escaped_key":return '{"answ\\u0065r":'+dumps(a)+'}' if k["mode"]=="object" else good
    if case=="duplicate_key":return '{"answer":'+dumps(a)+',"answer":'+dumps(b)+'}' if k["mode"]=="object" else good
    if case=="escaped_duplicate_key":return '{"answer":'+dumps(a)+',"answ\\u0065r":'+dumps(b)+'}' if k["mode"]=="object" else good
    if case=="nfd_alias":
        a=next((v for v in k["aliases"] if unicodedata.normalize("NFD",v)!=v),a)
        return render(k,unicodedata.normalize("NFD",a))
    if case=="wrong_correct_form":return bad
    if case=="opposite_form":return render(k,a,"object" if k["mode"]=="plain" else "plain")
    raise ValueError(case)
def native_reads(probe,keys,raw):
    rows=[{**{x:k[x] for x in ("id","mode","aliases","foil","other")},"raw":raw[k["id"]]} for k in keys]
    cp=subprocess.run([str(probe)],input="".join(dumps(r)+"\n" for r in rows),text=True,encoding="utf-8",capture_output=True,check=True)
    a=[json.loads(l) for l in cp.stdout.splitlines()]
    if len(a)!=len(keys) or {r["id"] for r in a}!=set(raw):raise ValueError("native ID coverage")
    return {r["id"]:{x:r[x] for x in ("observed","content","strict","alternate_correct")} for r in a}
def stats(rows):
    c=Counter(n=0,strict=0,recognized_correct=0,recognized_wrong=0,unrecognized=0,alternate_correct=0,object_unrecognized=0,unresolved=0)
    for f in rows:
        c["n"]+=1;c["strict"]+=f["strict"];c["recognized_correct"]+=f["content"]=="correct";c["recognized_wrong"]+=f["content"]=="wrong";c["unrecognized"]+=f["content"]=="unrecognized";c["alternate_correct"]+=f["alternate_correct"];c["object_unrecognized"]+=f["observed"]=="object" and f["content"]=="unrecognized";c["unresolved"]+=f["observed"]=="unresolved"
    return dict(c)
def audit(probe,keys,raw):
    if set(raw)!={k["id"] for k in keys}:raise ValueError("raw IDs")
    c=native_reads(probe,keys,raw);full={k["id"]:classify(k,raw[k["id"]]) for k in keys};first={k["id"]:classify(k,first_line(raw[k["id"]])) for k in keys}
    events=[]
    for k in keys:
        i=k["id"];later=[classify(k,x) for x in later_lines(raw[i])]
        events.append(dict(id=i,group=k["group"],lang=k["language"],mode=k["mode"],native=c[i],python_first=first[i],python_full=full[i],
            has_suffix=bool(later),later_wrong=any(x["content"]=="wrong" for x in later),later_correct=any(x["content"]=="correct" for x in later)))
    n=Counter(multiline=sum(e["has_suffix"] for e in events),
        native_vs_python_first=sum(e["native"]!=e["python_first"] for e in events),
        native_vs_full=sum(e["native"]!=e["python_full"] for e in events),
        strict_native_only=sum(e["native"]["strict"] and not e["python_full"]["strict"] for e in events),
        strict_full_only=sum(e["python_full"]["strict"] and not e["native"]["strict"] for e in events),
        native_correct_later_wrong=sum(e["native"]["content"]=="correct" and e["later_wrong"] for e in events),
        native_wrong_later_correct=sum(e["native"]["content"]=="wrong" and e["later_correct"] for e in events))
    return dict(native=stats(c.values()),python_first=stats(first.values()),python_full=stats(full.values()),differences=n,rows=events,
       full_score=score(keys,[{"id":k["id"],"raw":raw[k["id"]]} for k in keys]))
def find_compare(obj,depth=0):
    if depth>8:return []
    if isinstance(obj,str):
        try:obj=json.loads(obj)
        except (TypeError,ValueError):return []
    if not isinstance(obj,dict):return []
    if isinstance(obj.get("compare"),dict):return [obj["compare"]]
    return [x for v in obj.values() if isinstance(v,(dict,str)) for x in find_compare(v,depth+1)]
def receipt_raw(path,panel,nk):
    matches=find_compare(json.loads(Path(path).read_text()))
    if len(matches)!=1:raise ValueError("expected one compare payload")
    samples=matches[0]["text"]["samples"];out={a:{} for a in ("original","trained")}
    for s in samples:
        i=s["id"]
        if i not in panel or i in out["original"]:raise ValueError("unknown/duplicate id")
        if s["prompt"]!=panel[i]["prompt"] or s["reference_answer"]!="\n"+nk[i]["reference"]:raise ValueError("prompt/reference mismatch")
        for a in out:
            if not isinstance(s[a],str):raise ValueError("completion string required")
            out[a][i]=s[a]
    if set(out["original"])!=set(panel):raise ValueError("incomplete receipt")
    return out
def run(lab,probe,receipt=None):
    keys,panel,nk,pins=verify(lab)
    raw=receipt_raw(receipt or lab/FIXTURE,panel,nk);r={a:audit(probe,keys,rs) for a,rs in raw.items()}
    # Independently verify aggregates from the actual native CLI as well as direct function.
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"native.json"
        subprocess.run([str(probe),"score","--key",str(lab/KEY),"--panel",str(lab/PANEL),"--json",str(path),str(receipt or lab/FIXTURE)],check=True,capture_output=True,text=True)
        data=json.loads(path.read_text())
        f=data["format_transfer"]
        for a in r:
            for k,v in r[a]["native"].items():
                if v!=f["all "+a]["rows" if k=="n" else k]:raise ValueError("native CLI disagreement "+a+" "+k)
    out={"kind":"pinned synthetic fixture and artificial controls" if receipt is None else "caller supplied receipt; lineage not independently verified by this adapter","native_source_blobs":pins,"local_source_blobs":LOCAL,
         "receipt_sha256":sha(receipt or lab/FIXTURE),"receipt":r,"original_to_trained_full":compare(keys,[{"id":i,"raw":rs} for i,rs in raw["original"].items()],[{"id":i,"raw":rs} for i,rs in raw["trained"].items()]),
         "native_cli_format_transfer":f}
    if receipt is None:out["controls"]={case:audit(probe,keys,{k["id"]:control(k,case) for k in keys}) for case in CASES}
    return out
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--lab-root",type=Path,required=True);ap.add_argument("--probe",type=Path,required=True);ap.add_argument("--receipt",type=Path);a=ap.parse_args()
    print(json.dumps(run(a.lab_root,a.probe.resolve(),a.receipt),ensure_ascii=False,sort_keys=True,separators=(",",":")))

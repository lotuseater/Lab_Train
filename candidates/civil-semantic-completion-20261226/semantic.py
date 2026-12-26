"""Auxiliary, conservative semantic audit for frozen civil quantitative DEV only.

A finite answer/trace grammar is not a general semantic adjudicator.
No arbitrary code evaluation; no change to registered scores.
"""
from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
from string import Formatter
import argparse,hashlib,json,re,sys

ROOT=Path(__file__).resolve().parent
BRIDGE=ROOT.parent/"civil-retention-raw-bridge-20261226"
sys.path.insert(0,str(BRIDGE))
import bridge

VERSION="civil-quant-dev-semantic-v1"
PREFIX={"en":("answer","calculation"),"uk":("відповідь","розрахунок")}
TOKEN=re.compile(r"[0-9]+|<=|>=|[a-z]+|[+*/(),<>-]")
SPACE=re.compile(r"[ \t]+")

def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def tokens(expr):
    # Preserve token boundaries: '1 5' is NOT '15'. No eval/AST execution.
    out=[];i=0
    while i<len(expr):
        m=SPACE.match(expr,i)
        if m:i=m.end();continue
        m=TOKEN.match(expr,i)
        if not m:return None
        out.append(m.group());i=m.end()
    return tuple(out)

def verify_sources():
    bridge.verify_sources()
    for path,h in bridge.pins(ROOT/"SOURCES.tsv").items():
        bridge.check_blob(ROOT.parent.parent/path,h)

def context_values(r,s):
    if r["split"]!="dev" or s["split"]!="dev" or r["operation"]!=s["operation"]:
        raise ValueError("dev-only source/operation mismatch")
    template,question=s["texts"][r["language"]]
    pattern="".join(re.escape(literal)+(f"(?P<{field}>[0-9]+)" if field else "")
                    for literal,field,_,_ in Formatter().parse(template))
    ctx,q=r["prompt"].split("\n",1)
    m=re.fullmatch(pattern,ctx)
    if not m or not q.startswith(question+" "):raise ValueError("rendered context mismatch")
    return {k:int(v) for k,v in m.groupdict().items()}

def expected_trace(r,s):
    """Calculate from matched source slots, not the answer or model expression."""
    v=context_values(r,s)
    a,b=v["a"],v["b"];c=v.get("c",0);d=v.get("d",0)
    op=s["operation"];par=s["parameter"]
    if op=="boundary":
        l="<" if par[0]=="o" else "<="
        h="<" if par[1]=="o" else "<="
        expr=f"{b}{l}{a} and {a}{h}{c}"
        result=(b<a if l=="<" else b<=a) and (a<c if h=="<" else a<=c)
    elif op=="unitdiff":
        factors={"cm:mm":10,"l:ml":1000}
        k=factors[par];expr=f"{a}*{k}-{b}";result=a*k-b
    elif op=="pp":expr=f"{b}-{a}";result=b-a
    elif op=="relative":expr=f"100*({b}-{a})/{a}";result=Fraction(100*(b-a),a)
    elif op=="rate":expr=f"{a}/{b}";result=Fraction(a,b)
    elif op=="ceil":expr=f"ceil({a}/{b})";result=-(-a//b)
    elif op=="mean":expr=f"({a}*{b}+{c}*{d})/({a}+{c})";result=Fraction(a*b+c*d,a+c)
    elif op=="overlap":expr=f"max(0,min({b},{d})-max({a},{c}))";result=max(0,min(b,d)-max(a,c))
    else:raise ValueError("unexpected operation")
    if type(result) is bool:
        result={"en":("no","yes"),"uk":("ні","так")}[r["language"]][result]
    else:
        if int(result)!=result:raise ValueError("noninteger reference")
        result=str(int(result))
    return expr,result

class Dev:
    def __init__(self):
        verify_sources();self.panel=bridge.Panel("quant")
        self.rows=self.panel.rows("dev")
        if len(self.rows)!=96 or len({r["group_id"] for r in self.rows})!=16:
            raise ValueError("dev panel changed")
        self.index=bridge.by_id(self.rows)
        stories={r["group_id"]:r for r in self.panel.build.load() if r["split"]=="dev"}
        from inverse_check import inverse
        self.traces={}
        for r in self.rows:
            i=r["id"];trace=expected_trace(r,stories[r["group_id"]])
            if trace[1]!=r["answer"] or inverse(r,stories)!=trace[1]:
                raise ValueError("independent inverse disagrees with trace")
            self.traces[i]=trace

    def atom(self,r,text):
        text=text.strip()
        if text.endswith("."):text=text[:-1]
        return self.panel.canonical(r,text)

    def grade(self,i,raw,stop):
        r=self.index[i]
        frozen=self.panel.judge(r,raw,stop)  # validates bounded raw output and stop
        expr,ref=self.traces[i]
        answers=[];calc=[];unparsed=[];unsupported=[];evidence=[]
        a_prefix,c_prefix=PREFIX[r["language"]]
        # Explicit line grammar. No acceptance of quoted, negated, inline or
        # indented multi-sentence answers based on substring search.
        lines=raw.splitlines()
        for n,line in enumerate(lines,1):
            line=line.strip()
            if not line:continue
            a=re.fullmatch(re.escape(a_prefix)+r":[ \t]*(.*)",line,re.I)
            c=re.fullmatch(re.escape(c_prefix)+r":[ \t]*(.*)",line,re.I)
            if c:
                parts=c.group(1).split("=>")
                if len(parts)!=2:
                    unsupported.append(n);continue
                value=self.atom(r,parts[1]);et=tokens(parts[0].strip())
                if value is None or et is None or et!=tokens(expr):
                    unsupported.append(n);continue
                calc.append(value);evidence.append(dict(line=n,kind="source_bound_trace",value=value))
                continue
            value=self.atom(r,a.group(1) if a else line)
            if value is None:
                unparsed.append(n);continue
            answers.append(value);evidence.append(dict(line=n,kind="explicit_answer",value=value))
        # Separate explicit answer disagreement from bad derived arithmetic.
        answer_conflict=len(set(answers))>1
        bad_trace=any(v!=ref for v in calc)
        cross_conflict=bool(answers and calc and any(v!=a for a in answers for v in calc))
        any_conflict=answer_conflict or cross_conflict or len(set(calc))>1
        residue=bool(unparsed or unsupported)
        if any_conflict:state="contradictory_claims"
        elif bad_trace:state="invalid_calculation"
        elif residue:state="needs_review"
        elif not answers:state="no_explicit_answer"
        elif answers[0]==ref:state="verified_correct"
        else:state="verified_wrong"
        clean = None if stop=="unknown" else stop in {"eos","delimiter"}
        return dict(raw_sha256=sha(raw),finish_reason=stop,clean_stop=clean,
                    first_correct=frozen["first_correct"],whole_correct=frozen["whole_correct"],
                    frozen_tail=frozen["tail"],semantic_state=state,
                    verified_correct=state=="verified_correct",
                    verified_correct_and_clean=None if clean is None else (state=="verified_correct" and clean),
                    answer_lines=len(answers),repeated_consistent=len(answers)>1 and not answer_conflict,
                    checked_traces=len(calc),invalid_calculation=bad_trace,
                    explicit_answer_conflict=answer_conflict,cross_claim_conflict=cross_conflict,
                    unsupported_trace_lines=unsupported,unparsed_lines=unparsed,
                    recognized_claims=evidence,
                    needs_human_review=residue,
                    # This is a bounded verified subset, not negative judgments
                    # about the semantic correctness of arbitrary prose.
                    exact_trace_pattern=bool(calc) and not bad_trace)

    def audit_arm(self,raws):
        if set(raws)!=set(self.index):raise ValueError("complete exact dev IDs required")
        results={}
        for i,x in raws.items():
            if not isinstance(x,dict) or set(x)!={"id","output","finish_reason"} or x["id"]!=i:
                raise ValueError("raw schema mismatch")
            results[i]=self.grade(i,x["output"],x["finish_reason"])
        return results

    def review_packet(self,raws,graded,all_rows=False):
        # Gold, reference trace and automatic correctness not exposed; independent
        # reviewers can solve from prompt. Digest binds exact raw text and row.
        return [dict(id=i,prompt=self.index[i]["prompt"],output=raws[i]["output"],
            raw_sha256=x["raw_sha256"],prompt_sha256=sha(self.index[i]["prompt"]),finish_reason=x["finish_reason"],
            rubric=VERSION) for i,x in graded.items() if all_rows or x["needs_human_review"]]

def summarize(rows,gr):
    n=len(rows);known=[x for x in gr.values() if x["clean_stop"] is not None]
    kinds=Counter(x["semantic_state"] for x in gr.values())
    flags=("whole_correct","first_correct","verified_correct","repeated_consistent","invalid_calculation",
           "explicit_answer_conflict","cross_claim_conflict","needs_human_review")
    groups=defaultdict(list)
    for r in rows:groups[r["group_id"]].append(gr[r["id"]]["verified_correct"])
    out=dict(rows=n,states=dict(kinds),counts={k:sum(x[k] for x in gr.values()) for k in flags},
             all_group_verified=[sum(all(v) for v in groups.values()),len(groups)],
             known_stop_rows=len(known),stop_counts=dict(Counter(x["finish_reason"] for x in gr.values())),
             verified_correct_and_clean_on_known_subset=[sum(x["verified_correct_and_clean"] for x in known),len(known)])
    # An unknown stop remains unknown even if all content checks pass.
    out["verified_correct_and_clean_all_rows"]=sum(x["verified_correct_and_clean"] for x in known) if len(known)==n else None
    out["by_language"]={l:dict(rows=sum(r["language"]==l for r in rows),
                               verified_correct=sum(gr[r["id"]]["verified_correct"] for r in rows if r["language"]==l))
                        for l in ("uk","en")}
    return out

def paired_report(dev,aa,bb):
    a,b=dev.audit_arm(aa),dev.audit_arm(bb)
    transitions=Counter((a[i]["semantic_state"],b[i]["semantic_state"]) for i in a)
    return dict(version=VERSION,before=summarize(dev.rows,a),after=summarize(dev.rows,b),
                transitions=[dict(before=x,after=y,count=n) for (x,y),n in sorted(transitions.items())],
                verified_contrasts=bridge.contrasts(dev.rows,a,b,"quant","verified_correct"),
                before_rows=a,after_rows=b)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--result",required=True);p.add_argument("--compare-pointer",default="/compare")
    p.add_argument("--review-packet")
    p.add_argument("--review-all",action="store_true")
    p.add_argument("--native-include")
    args=p.parse_args()
    d=Dev();a,b=bridge.lab_arms(bridge.read_json(args.result),d.rows,args.compare_pointer)
    out=paired_report(d,a,b)
    out.update(receipt_sha256=hashlib.sha256(Path(args.result).read_bytes()).hexdigest(),
               evidence_kind="caller_supplied_receipt_unverified_execution",
               stop_metadata_note="lab receipt schema has no authenticated finish reasons")
    if args.native_include:
        # Use exact #2767 grader separately; not proof of actual runner revision.
        for name,raw in (("before",a),("after",b)):
            native=bridge.native_reads(d.rows,raw,args.native_include)
            out[name]["pinned_native_correct"]=sum(native[r["id"]]==bridge.native_gold(r) for r in d.rows)
    if args.review_packet:
        with Path(args.review_packet).open("x",encoding="utf-8") as f:
            for name,raw,gr in (("before",a,out["before_rows"]),("after",b,out["after_rows"])):
                for rec in d.review_packet(raw,gr,args.review_all):
                    f.write(json.dumps({"arm":name,**rec},ensure_ascii=False)+"\n")
    print(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True))

if __name__=="__main__":main()

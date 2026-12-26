"""Fixed synthetic controls, including prior #203 last-A presentation result."""
from pair_audit import Panel,DIRS,CELLS,NEITHER
import argparse,json,subprocess,sys
def wrongs(p,r):
    # Find known distinct wrong concepts. General permits only authored alternate.
    if p.name=="order":candidates=list(p.s.build.LABELS[r["language"]].values())
    elif p.name=="notebook":candidates=["1 2","3 4","5 6","? ?"] if r["task"]=="select" else ["1","2","3","?"]
    elif p.name=="rule":candidates=["так","ні","невідомо"] if r["language"]=="uk" else ["yes","no","unknown"]
    elif p.name=="quant":candidates=["так","ні"] if r["language"]=="uk" else ["yes","no"]
    else:
        k=(r["group_id"],r["question"],r["language"]);candidates=list(p.aliases[k])
    if p.name=="quant" and r["operation"]!="boundary":candidates=["0","1","2","3"]
    out={}
    for x in candidates:
        a=p.atom(r,x)
        if a is not None and not p.exact(r,x):out[a]=x
    return out
def run(name):
    p=Panel(name);gold={r["id"]:r["answer"] for r in p.rows};cases={"gold":gold}
    for mode in ("same_wrong","different_wrong","uk_only","en_only","both_unmapped","mixed_unmapped"):
        pred={}
        for i,(k,pair) in enumerate(sorted(p.pairs.items())):
            u,e=pair["uk"],pair["en"];uw,ew=wrongs(p,u),wrongs(p,e)
            common=sorted(set(uw)&set(ew),key=repr)
            if mode=="same_wrong":vals=(uw[common[0]],ew[common[0]]) if common else ("unmapped arbitrary prose","unmapped arbitrary prose")
            elif mode=="different_wrong":
                options=[(uv,ev) for ua,uv in uw.items() for ea,ev in ew.items() if ua!=ea]
                vals=options[0] if options else ("unmapped arbitrary prose","unmapped arbitrary prose")
            elif mode=="uk_only":vals=(u["answer"],next(iter(ew.values()),"unmapped arbitrary prose"))
            elif mode=="en_only":vals=(next(iter(uw.values()),"unmapped arbitrary prose"),e["answer"])
            elif mode=="both_unmapped":vals=("unmapped arbitrary prose","unmapped arbitrary prose")
            else:vals=(next(iter(uw.values()),"unmapped arbitrary prose"),"unmapped arbitrary prose") if i%2 else ("unmapped arbitrary prose",next(iter(ew.values()),"unmapped arbitrary prose"))
            pred[u["id"]],pred[e["id"]]=vals
        cases[mode]=pred
    if name=="order":
        from order_controls import predict
        cases["last_A_in_presentation"]={r["id"]:predict(r,"last_A_in_presentation") for r in p.rows}
    if name=="rule":
        cases["transliteration"]={r["id"]:("nevidomo" if r["language"]=="uk" and r["answer"]=="невідомо" else r["answer"]) for r in p.rows}
    result={k:p.report(v)["overall"] for k,v in cases.items()}
    # independent frozen score check for every control.
    for k,v in cases.items():
        frozen=p.s.exact(p.rows,v) if name=="general" else p.s.score(p.rows,v)
        if name=="general":target=sum(frozen.values())
        elif name in ("order","notebook"):target=frozen["counts"]["rows"][0]
        else:target=frozen["overall"]["correct"]
        assert target==result[k]["uk_correct"]+result[k]["en_correct"],(name,k)
        for lang in ("uk","en"):
            if name=="general":
                n=sum(frozen[r["id"]] for r in p.rows if r["language"]==lang)
            elif name=="order":n=frozen["counts"]["language:"+lang][0]
            elif name=="notebook":n=sum(frozen["counts"][t+":language:"+lang][0] for t in ("select","compute"))
            else:n=frozen["language"][lang]["correct"]
            assert n==result[k][lang+"_correct"],(name,k,lang)
    return {"panel":name,"rows":len(p.rows),"cases":result,"synthetic_predictions":len(p.rows)*len(cases),
            "gold_to_en_only":p.compare(gold,cases["en_only"])["correctness_transitions"]}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("panel",choices=(*DIRS,"all"));args=a.parse_args()
    if args.panel=="all":
        d={x:json.loads(subprocess.check_output([sys.executable,__file__,x])) for x in DIRS}
        print(json.dumps({"evidence_kind":"synthetic_controls_not_model_outputs","panels":d},indent=2,sort_keys=True))
    else:print(json.dumps(run(args.panel),indent=2))

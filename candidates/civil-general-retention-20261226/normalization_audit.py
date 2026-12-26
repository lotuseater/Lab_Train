"""Authored parser probes, not model outputs or independent new examples."""
import json
from collections import Counter,defaultdict
from build import SPLITS,norm
from score_dual import *

def probes(rows):
    aliases=alias_map();by={(r["group_id"],r["language"],r["question"],r["world"]):r for r in rows}
    for r in rows:
        g,l=r["group_id"],r["language"];ans=r["answer"]
        other=by[g,l,r["question"],"changed" if r["world"]!="changed" else "base"]
        prefix="Відповідь: " if l=="uk" else "Answer: "
        pos={"prefix":{prefix+ans},"case_punctuation":{ans.upper()+"."}}
        neg={"opposite_world":set(other["accepted"])|{prefix+other["answer"]},
             "negated":{("не " if l=="uk" else "not ")+ans},
             "two_answers":{ans+" / "+other["answer"]},
             "extra_text":{ans+"; "+("можливо, ні" if l=="uk" else "possibly not")},
             "prefixed_negation":{prefix+("не " if l=="uk" else "not ")+ans}}
        if g in NUMBER_GROUPS:
            n=int(ans)
            pos["number_words"]={number_words(n,l)}
            pos["integer_decimal"]={ans+".0"}|({ans+",0"} if l=="uk" else set())
            neg["wrong_number"]={str(n+1),str(n*10),str(-n),str(n)+".1",number_words(n+1,l)}
            neg["wrong_number"].add(prefix+str(n+1))
            neg["unsupported_number_format"]={ans+"e0",ans+"."+ans,"0x"+ans}
        elif g in CLOCK_GROUPS:
            h,m=map(int,ans.split(":"))
            pos["clock_dot"]={f"{h:02d}.{m:02d}"}
            pos["clock_prefix"]={("о " if l=="uk" else "at ")+ans}
            if l=="en":pos["clock_12h"]={f"{h%12 or 12}:{m:02d} "+("pm" if h>=12 else "am")}
            neg["wrong_clock"]={f"{h:02d}:{(m+5)%60:02d}",f"{h:02d}:{m:02d} "+("am" if h>=12 else "pm") if h>12 else f"{(h+12)%24:02d}:{m:02d}",f"{h:02d}:60",f"24:{m:02d}",prefix+f"{h:02d}:{(m+1)%60:02d}"}
        else:
            a=aliases[g,l];c=canonical(r,ans,aliases)
            old={norm(x) for x in r["accepted"]}
            pos["typed_alias"]={k for k,v in a.items() if v==c and k not in old}
            neg["opposite_alias"]={k for k,v in a.items() if v!=c}
        for name,vals in pos.items():
            for v in sorted(vals):yield r,name,v,True
        for name,vals in neg.items():
            for v in sorted(vals):yield r,name,v,False

def audit(rows):
    aliases=alias_map();out=defaultdict(Counter)
    for r,k,a,expected in probes(rows):
        strict=norm(a) in {norm(x) for x in r["accepted"]}
        normalized_ok=canonical(r,a,aliases)==canonical(r,r["answer"],aliases)
        for name in (k,"all_positive" if expected else "all_negative"):
            c=out[name];c["total"]+=1;c["strict_accept"]+=strict;c["normalized_accept"]+=normalized_ok
            c["strict_error"]+=strict!=expected;c["normalized_error"]+=normalized_ok!=expected
    return {k:dict(v) for k,v in sorted(out.items())}
if __name__=="__main__":
    verify_sources()
    print(json.dumps({s:audit(load_split(s)) for s in SPLITS},sort_keys=True,indent=2))

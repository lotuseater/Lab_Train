"""Shape feature definition corresponding to civil structure audit #173.
No learner, token identities not returned. Word n-gram multiset separately.
"""
from collections import Counter,defaultdict
import re
from build import ngrams
PUNCT=".,;:!?()[]«»—–-'’"
TOKEN=re.compile(r"\w+",re.UNICODE)
def features(prompt,structure=True):
    result={}
    def part(s,prefix):
        toks=TOKEN.findall(s.casefold());c=Counter(toks)
        result.update({prefix+"chars":len(s),prefix+"bytes":len(s.encode()),prefix+"tokens":len(toks),prefix+"types":len(c),
         prefix+"repeat_tokens":sum(v-1 for v in c.values()),prefix+"max_repeat":max(c.values(),default=0),
         prefix+"digits":sum(x.isdigit() for x in s),prefix+"upper":sum(x.isupper() for x in s),prefix+"spaces":sum(x.isspace() for x in s),
         prefix+"word_len1":sum(len(t)==1 for t in toks),prefix+"word_len2":sum(len(t)==2 for t in toks),
         prefix+"word_len3to5":sum(3<=len(t)<=5 for t in toks),prefix+"word_len6plus":sum(len(t)>=6 for t in toks)})
        for i,x in enumerate(PUNCT):result[prefix+"punct"+str(i)]=s.count(x)
    part(prompt,"global_")
    if structure:
        lines=prompt.splitlines();sentences=[s for s in re.split(r"(?<=[.!?;])\s+",prompt) if s]
        result["line_count"]=len(lines);result["sentence_count"]=len(sentences)
        for key,parts in (("line",lines),("sent",sentences)):
            for i,s in enumerate(parts):part(s,f"{key}{i}_")
    return result
def cubes(rows):
    out=defaultdict(list)
    for r in rows:out[r["family_id"],r["language"],r["wording"]].append(r)
    return out
def audit(rows):
    groups=cubes(rows)
    unmatched=Counter();total=len(groups)
    for rs in groups.values():
        if len(rs)!=8:raise ValueError("cube size")
        first=rs[0]["prompt"]
        for n in range(1,6):
            v=ngrams(first,n)
            unmatched[f"word{n}"]+=any(ngrams(r["prompt"],n)!=v for r in rs[1:])
        c=Counter(first);unmatched["character_bag"]+=any(Counter(r["prompt"])!=c for r in rs[1:])
        f=features(first);unmatched["position_shape"]+=any(features(r["prompt"])!=f for r in rs[1:])
        unmatched["byte_length"]+=any(len(r["prompt"].encode())!=len(first.encode()) for r in rs[1:])
    return dict(cubes=total,unmatched=dict(unmatched))
def cube_ceiling(rows):
    """Upper bounds for any deterministic invariant-feature classifier, even with
    oracle knowledge of each cube's majority. Cube membership itself is not
    claimed to be recoverable from the features.
    """
    groups=cubes(rows)
    funcs={"list":lambda r:r["relevant_list"],"audit_root":lambda r:r["audit_root"],"count":lambda r:r["relevant_count"],"binding":lambda r:(r["relevant_list"],r["audit_root"],r["relevant_count"]),
     "implication":lambda r:r["aggregate_implication"],"label":lambda r:r["label"],"roots":lambda r:(tuple(r["for_roots"]),tuple(r["against_roots"])),
     "full":lambda r:(r["relevant_list"],r["audit_root"],r["relevant_count"],r["aggregate_implication"],r["label"],tuple(r["for_roots"]),tuple(r["against_roots"]))}
    return {k:[sum(max(Counter(fn(r) for r in rs).values()) for rs in groups.values()),len(rows)] for k,fn in funcs.items()}

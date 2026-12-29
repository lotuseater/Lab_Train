#!/usr/bin/env python3
"""Independent semantic and exact text/metadata check of materialized W72 controls."""
import collections, gzip, hashlib, json, re, sys
from fractions import Fraction
from pathlib import Path
def read(p): return [json.loads(x) for x in gzip.decompress(p.read_bytes()).splitlines()]
def sat(cl):
    if not cl:return True
    if any(not c for c in cl):return False
    unit=next((next(iter(c)) for c in cl if len(c)==1),None)
    t,s=unit or next(iter(cl[0]))
    for v in ([s] if unit else [False,True]):
        if sat([c-{(t,not v)} for c in cl if (t,v) not in c]):return True
    return False
def gold(r):
    ss=r['statements'];q=r['question'][1]
    if r['subject']=='logic':
        def cnf(w):
            out=[]
            for k,a in ss:
                t=a['trait']
                if k=='r_fact' and a['who']==w:out.append({(t,True)})
                elif k=='r_not' and a['who']==w:out.append({(t,False)})
                elif k=='r_if':out.append({(t,False),(a['trait2'],True)})
                elif k=='r_ifnot':out.append({(t,False),(a['trait2'],False)})
                elif k=='r_and':out.append({(t,False),(a['trait2'],False),(a['trait3'],True)})
            return out
        for p in {a['who'] for k,a in ss if 'who'in a}:assert sat(cnf(p))
        both=[sat(cnf(q['who'])+[{(q['trait'],v)}]) for v in (False,True)]
        assert any(both)
        return 'unknown' if all(both) else 'true' if both[1] else 'false'
    if r['subject']=='counts':
        who=q['who'];initial=collections.Counter();delta=collections.Counter()
        # Compute independent sums; also verify every prefix's inventory.
        for k,a in ss:
            n=a['n'];p=a['who']
            if k=='c_start':assert p not in initial;initial[p]=n
            elif k=='c_find':delta[p]+=n
            elif k=='c_lose':delta[p]-=n
            elif k=='c_give':delta[p]-=n;delta[a['other']]+=n
            else:raise ValueError(k)
            assert all(initial[z]+delta[z]>=0 for z in initial)
        assert sum(delta.values())==sum(a['n']*(1 if k=='c_find' else -1 if k=='c_lose' else 0) for k,a in ss)
        return str(initial[who]+delta[who])
    # Exact joint distribution over a directed chain from conditional pairs;
    # propagate state probability in topological order, independent of file order.
    ready={a['x']:Fraction(a['k'],10) for k,a in ss if k=='ch_base'}
    on={a['x']:a['on'] for k,a in ss}
    remaining=collections.defaultdict(dict)
    links={}
    for k,a in ss:
        if k=='ch_rule':remaining[a['x']][a['state']]=Fraction(a['k'],10);links[a['x']]=a['y']
    while remaining:
        before=len(remaining)
        for x,d in list(remaining.items()):
            y=links[x]
            if y in ready:
                assert len(d)==2 and on[y] in d
                p=ready[y];ready[x]=sum((p if state==on[y] else 1-p)*v for state,v in d.items())
                del remaining[x]
        assert len(remaining)<before
    p=ready[q['x']]
    if q['on']!=on[q['x']]:p=1-p
    n=p*10;assert n.denominator!=2
    return f'{(n.numerator*2+n.denominator)//(2*n.denominator)*10} percent'
def split_text(r):
    raw=r['prompt'].encode();ends=r['statement_ends'];qend=r['question_end']
    assert raw[qend:]==b'\nAnswer:'
    assert len(ends)==len(r['statements'])==len(r['wording']['templates'])-1
    return [raw[a:b].decode().strip() for a,b in zip([0]+ends,ends)],raw[ends[-1]:qend].decode().strip()
def canon(s):return collections.Counter(re.findall(r'[\w]+|[^\w\s]',s.casefold()))
def main():
    src,out=map(Path,sys.argv[1:3]);m=json.loads((out/'MANIFEST.json').read_text());total=collections.Counter();seen={}
    for split in ['dev','words','long']:
        bases={r['index']:r for r in read(src/(split+'.jsonl.gz'))}
        for arm in ['shuffle','reassign','shuffle_reassign','binding_pairs']:
            path=out/arm/(split+'.jsonl.gz');rows=read(path);info=m['files'][str(path.relative_to(out))]
            assert len(rows)==info['rows'] and hashlib.sha256(path.read_bytes()).hexdigest()==info['sha256']
            assert len({r['index'] for r in rows})==len(rows)
            pair=collections.defaultdict(list)
            for r in rows:
                key=r['paired_source_id'];old=bases[int(key.split(':')[1])];assert key.startswith(split+':')
                assert r['question']==old['question'] and r['subject']==old['subject']
                assert r['answer']==gold(r) and old['answer']==gold(old)
                texts,q=split_text(r);original,oldq=split_text(old);assert q==oldq
                assert canon(r['prompt'])==canon(old['prompt'])
                # Source text multiset remains matched across manipulation.
                pos=r['source_statement_order'];assert sorted(pos)==list(range(len(original)))
                if r['control_arm']=='original':
                    assert r['prompt']==old['prompt'] and r['answer']==old['answer'] and r['formal']==old['formal']
                else:
                    undo={p:i for i,p in enumerate(pos)}
                    changed=[i for i in range(len(original)) if r['statements'][undo[i]]!=old['statements'][i]]
                    if r['control_arm']=='shuffle':
                        assert not changed and r['answer']==old['answer'] and texts==[original[i] for i in pos]
                        assert r['prompt']!=old['prompt'] and r['subject'] in ['logic','ahead']
                    else:
                        edit=r['binding_swap'];assert changed==edit['indices'] and len(changed)==2
                        assert old['answer']!=r['answer'] and edit['source_answer']==old['answer']
                        assert edit['old_owners']==edit['new_owners'][::-1]
                        for i,p in enumerate(pos):
                            if p in changed:
                                k,a=old['statements'][p];l,b=r['statements'][i]
                                assert k==l and {f:v for f,v in a.items() if f!='who'}=={f:v for f,v in b.items() if f!='who'}
                                assert b['who']!=a['who']
                                expected=re.sub(r'(?<![\w])'+re.escape(a['who'])+r'(?![\w])',lambda _:b['who'],original[p])
                                assert texts[i]==expected
                            else:assert texts[i]==original[p]
                    assert r['wording']['templates'][:-1]==[old['wording']['templates'][i] for i in pos]
                    assert r['formal'].endswith(' => '+r['answer']+'.')
                pair[key].append(r);total[arm]+=1
                if r['prompt'] in seen:assert seen[r['prompt']]==split
                else:seen[r['prompt']]=split
            if arm=='binding_pairs':
                assert all(len(rs)==2 and {r['control_arm'] for r in rs}=={'original','reassign'} and len({r['answer'] for r in rs})==2 for rs in pair.values())
                for key,rs in pair.items():assert sum(r['index']%2==0 for r in rs)==1
    print(json.dumps({'independently_replayed_materialized_rows':dict(total),'total':sum(total.values()),'distinct_prompt_texts':len(seen),'cross_split_exact_overlap':0},sort_keys=True))
if __name__=='__main__':main()

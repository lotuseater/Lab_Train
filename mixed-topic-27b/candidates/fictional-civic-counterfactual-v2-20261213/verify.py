#!/usr/bin/env python3
"""Independent rendered-prompt oracle for bilingual fictional evidence training v2.

No real policies, sealed evaluations or source labels are needed to check answers.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

RULE=re.compile(r'^(?:Score|Бал) = (\d+)\*service \+ (\d+)\*reliability - (\d+)\*cost\.', re.M)
LINE=re.compile(r'^([AB]): service=(\?|\d+); reliability=(\?|\d+); cost=(\?|\d+)\.$',re.M)
POST=re.compile(r'^(?:Unscored|Неврахований) poster_color: (amber|teal|not_reported)\.$',re.M)
ANSWERS=('A','B','TIE','UNKNOWN')
VARIANTS=('known-a','known-b','tie','tie-shift','unknown-service','unknown-cost','forced-a','forced-b')


def require(ok,reason):
    if not ok: raise AssertionError(reason)


def parse(prompt):
    require(isinstance(prompt,str),'prompt type')
    rm=RULE.search(prompt);lines=LINE.findall(prompt);pm=POST.search(prompt)
    require(rm and len(lines)==2 and [x[0] for x in lines]==['A','B'] and pm,'prompt pattern')
    w=dict(zip('src',map(int,rm.groups())))
    def val(x):return None if x=='?' else int(x)
    a={k:val(v) for k,v in zip('src',lines[0][1:])}
    b={k:val(v) for k,v in zip('src',lines[1][1:])}
    require(all(1<=w[k]<=4 for k in 'src'),'weights')
    require(all(v is None or 0<=v<=20 for v in list(a.values())+list(b.values())),'attribute range')
    require(all(v is not None for v in b.values()),'B must be complete')
    require(sum(v is None for v in a.values())<=1,'only one unknown input')
    require('integers from 0 to 20' in prompt or 'цілими від 0 до 20' in prompt,'unknown range semantics')
    return w,a,b,pm.group(1)


def score(w,fields):return w['s']*fields['s']+w['r']*fields['r']-w['c']*fields['c']


def classify(w,a,b):
    statuses=set()
    missing=next((key for key,value in a.items() if value is None),None)
    for possible in range(21) if missing else (None,):
        resolved=dict(a)
        if missing:resolved[missing]=possible
        diff=score(w,resolved)-score(w,b)
        statuses.add('A' if diff>0 else 'B' if diff<0 else 'TIE')
    return next(iter(statuses)) if len(statuses)==1 else 'UNKNOWN',statuses


def verify(text):
    require(isinstance(text,str) and text.endswith('\n'),'final newline')
    rows=[json.loads(x) for x in text.splitlines()]
    require(len(rows)==1536,'row count')
    counts=Counter();missing=Counter();group=defaultdict(list);uniqueids=set();uniqueprompts=set();signatures=set()
    for row in rows:
        require(row.get('schema')=='lab.fictional-civic-counterfactual-v2.v1' and row.get('topic')=='values' and
                row.get('split')=='train_candidate' and row.get('admission')=='candidate_not_admitted' and
                row.get('author')=='program:fictional-evidence-v2','candidate/provenance')
        lang=row.get('language');variant=row.get('variant');nu=row.get('nuisance');label=row.get('answer')
        require(lang in ('en','uk') and variant in VARIANTS and type(nu) is int and nu in (0,1) and label in ANSWERS,'selector')
        gid=row.get('group_id');rid=gid+'-'+variant+'-n'+str(nu)+'-'+lang
        require(row.get('id')==rid and rid not in uniqueids,'row id')
        uniqueids.add(rid)
        prompt=row.get('prompt');require(prompt not in uniqueprompts,'duplicate prompt');uniqueprompts.add(prompt)
        w,a,b,poster=parse(prompt)
        require(row['parameters']=={'w':w,'A':a,'B':b},'metadata differs from prompt')
        require((lang=='en') == prompt.startswith('A made-up committee'),'language binding')
        require((poster=='not_reported')==(nu==1),'nuisance binding')
        actual,possible=classify(w,a,b)
        require(label==actual,'bad decision '+rid)
        require(label=={'known-a':'A','known-b':'B','tie':'TIE','tie-shift':'TIE',
                        'unknown-service':'UNKNOWN','unknown-cost':'UNKNOWN',
                        'forced-a':'A','forced-b':'B'}[variant],'counterfactual role')
        require((variant=='unknown-service')==(a['s'] is None) if variant.startswith('unknown') else True,'unknown missing-service')
        require((variant=='unknown-cost')==(a['c'] is None) if variant.startswith('unknown') else True,'unknown missing-cost')
        if label=='UNKNOWN': require('A' in possible and 'B' in possible,'unknown two-sided margin')
        resp=row.get('worked_response');require(isinstance(resp,str) and resp.endswith(('Answer: ' if lang=='en' else 'Відповідь: ')+label),'target binding')
        sa='Score(A)' if lang=='en' else 'Бал(A)';sb='Score(B)' if lang=='en' else 'Бал(B)'
        if None in a.values():
            mins,maxs=[],[]
            key=next(k for k in 'src' if a[k] is None)
            for val in range(21):
                inp=dict(a);inp[key]=val;mins.append(score(w,inp))
            lo,hi=min(mins),max(mins)
            expected=sa+(' ranges from ' if lang=='en' else ' змінюється від ')+str(lo)+(' to ' if lang=='en' else ' до ')+str(hi)+ '; '+sb+' = '+str(score(w,b))
            require(resp.startswith(expected),'missing trace')
        else:
            eq_a=sa+' = '+str(w['s'])+'*'+str(a['s'])+' + '+str(w['r'])+'*'+str(a['r'])+' - '+str(w['c'])+'*'+str(a['c'])+' = '+str(score(w,a))
            eq_b=sb+' = '+str(w['s'])+'*'+str(b['s'])+' + '+str(w['r'])+'*'+str(b['r'])+' - '+str(w['c'])+'*'+str(b['c'])+' = '+str(score(w,b))
            require(resp.startswith(eq_a+'.\n'+eq_b+'.'),'full trace')
        counts[(lang,label)]+=1;counts[label]+=1;missing[(next((k for k in 'src' if a[k] is None),'none'),label)]+=1
        group[gid].append((variant,nu,lang,w,a,b))
    require(len(group)==48,'group count')
    for g,items in group.items():
        require(len(items)==32,'group complete')
        require(len({(v,nu,l) for v,nu,l,*_ in items})==32,'variant/nu/language uniqueness')
        base=next((w,a,b) for v,_,l,w,a,b in items if v=='tie' and l=='en')
        w,a,b=base
        signature=(*w.values(),a['r'],a['c'],*b.values())
        require(signature not in signatures,'duplicate underlying model');signatures.add(signature)
        for _,_,_,wi,ai,bi in items:
            require(wi==w and ai['r']==a['r'],'group invariant')
        index=int(g[-3:]);forceA=next(a1 for v,_,l,_,a1,b1 in items if v=='forced-a' and l=='en');forceB=next(a1 for v,_,l,_,a1,b1 in items if v=='forced-b' and l=='en')
        require((forceA['s'] is None)==(index%2==0),'forced-A missingness coverage')
        require((forceB['s'] is None)==(index%2==1),'forced-B missingness coverage')
    for label in ANSWERS:
        require(counts[label]==384,'unbalanced labels')
        for lang in ('en','uk'):require(counts[(lang,label)]==192,'unbalanced language/label')
    for key in ('s','c'):
        require(missing[(key,'A')]==96 and missing[(key,'B')]==96 and missing[(key,'UNKNOWN')]==192,'missingness shortcut not balanced')
    require(sum(v for (field,_),v in missing.items() if field=='none')==768,'known count')
    return {'rows':len(rows),'groups':len(group),'labels':{k:counts[k] for k in ANSWERS},
            'missing_service_label_counts':{k:missing[('s',k)] for k in ANSWERS},
            'missing_cost_label_counts':{k:missing[('c',k)] for k in ANSWERS},
            'semantic_check':'rendered prompt enumerated with integer arithmetic',
            'selected_train_pack_admission':'not_checked_or_granted'}


def corrupted_cases(text):
    raw=text.splitlines();parsed=[json.loads(x) for x in raw]
    trials=[]
    x=dict(parsed[0]);x['answer']='B';trials.append(x)
    x=dict(parsed[0]);x['prompt']=x['prompt'].replace('service='+str(x['parameters']['A']['s']),'service=99',1);trials.append(x)
    x=dict(parsed[0]);x['worked_response']='not arithmetic';trials.append(x)
    x=dict(parsed[0]);x['group_id']='another-group';trials.append(x)
    # An illegitimate shortcut relabels a numeric-unknown, but deterministically forced, row as UNKNOWN.
    idx=next(i for i,r in enumerate(parsed) if r['variant']=='forced-a')
    x=dict(parsed[idx]);x['answer']='UNKNOWN';trials.append((idx,x))
    for target in trials:
        i,r=(0,target) if isinstance(target,dict) else target
        modified=raw[:];modified[i]=json.dumps(r,ensure_ascii=False)
        try:verify('\n'.join(modified)+'\n')
        except (AssertionError,ValueError,KeyError,TypeError):continue
        raise AssertionError('corrupted fixture unexpectedly accepted')
    return len(trials)

if __name__=='__main__':
    path=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('train-candidates.jsonl')
    value=path.read_text('utf-8')
    print(json.dumps({'verification':verify(value),'negative_cases_rejected':corrupted_cases(value)},ensure_ascii=False,sort_keys=True))

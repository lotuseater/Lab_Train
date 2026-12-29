#!/usr/bin/env python3
"""New training worlds for missing conjunct evidence (BOARD 10973).
The prior crossed bank and held-kind split remain untouched. English formal wire.
"""
import collections, copy, gzip, hashlib, json, random, sys
from pathlib import Path
TRAIN_NAMES="Aina Aisha Alina Amara Andrei Anna Anton Beatriz Berta Bruno Clara Daria Dario Dmitri Elena Elif Emil Felix Greta Hakan Hanna Henrik Ines Ingrid Ivana Jarek Jonas Katya Kofi Lada Lena Leon Levan Lina Lukas Maja Marco Marta Mateo Miguel Mira Miro Nadia Nel Nikola Nora Olga Oren Oskar Pavel Petra Piet Ravi Rina Rosa Ruben Samir Selma Sofia Sven Taras Tilda Tomas Vera Viktor Yana Yara Yusuf Zofia".split()
DEV_NAMES="Odile Kaveh Thandi Esko Ilse Radu Seren Imke Fenna Gaspar Hedda Ilan Jovan Kalina Lior Malik Nuno Orla Paulo Rhea Sanne Teodor Ulla Vesna Wanda Xenia Yosef Zoran Agnes Bodil Cyril Dagny Edvin Farid Gilda Halim Idris Jutta Kasimir Liesel Milos Nalani Otto Priya Rasmus Sabri Tove Uriel Valko Wilma Zeno Annik Borek Chiara Dusan Emre Freya Goran Hilde Ismo Jaana Kenji".split()
TRAIN_TRAITS="vivid quiet kind tidy curious nimble patient sturdy gentle precise steady honest calm subtle diligent brisk cheerful flexible clever loyal prudent witty eager modest".split()
DEV_TRAITS="radiant alert generous sincere methodical observant amiable resourceful resilient punctual sociable earnest inventive playful careful sensible thoughtful focused respectful articulate creative energetic tolerant decisive".split()
SLOTS={"r_fact":("who","trait"),"r_not":("who","trait"),"r_if":("trait","trait2"),"r_ifnot":("trait","trait2"),"r_and":("trait","trait2","trait3"),"q_logic":("who","trait")}
SEED=123002
def rec(k,*args):return [k,dict(zip(SLOTS[k],args))]
def clauses(stmts,who):
    cs=[]
    for k,a in stmts:
        t=a['trait']
        if k=='r_fact' and a['who']==who:cs.append({(t,True)})
        elif k=='r_not' and a['who']==who:cs.append({(t,False)})
        elif k=='r_if':cs.append({(t,False),(a['trait2'],True)})
        elif k=='r_ifnot':cs.append({(t,False),(a['trait2'],False)})
        elif k=='r_and':cs.append({(t,False),(a['trait2'],False),(a['trait3'],True)})
    return cs
def sat(cs):
    if not cs:return True
    if any(not c for c in cs):return False
    unit=next((next(iter(c)) for c in cs if len(c)==1),None)
    t,s=unit or next(iter(cs[0]))
    return any(sat([c-{(t,not v)} for c in cs if (t,v) not in c]) for v in ([s] if unit else [False,True]))
def solve(stmts,q):
    who=q[1]['who'];t=q[1]['trait'];cs=clauses(stmts,who)
    assert all(sat(clauses(stmts,p)) for p in {a['who'] for k,a in stmts if 'who'in a}),"inconsistent"
    v=[sat(cs+[{(t,b)}]) for b in (False,True)]
    assert any(v)
    return 'unknown' if all(v) else 'true' if v[1] else 'false'
def render(record,style):
    k,a=record; t=a['trait'];u=a.get('trait2');v=a.get('trait3');n=a.get('who')
    templates={
        'r_fact':[f'It is established that {n} is {t}.',f'{n} certainly counts as {t}.',f'The record classifies {n} as {t}.'],
        'r_not':[f'{n} is known not to be {t}.',f'The record expressly denies that {n} is {t}.',f'It is established that {n} is not {t}.'],
        'r_if':[f'Whenever someone is {t}, they must be {u}.',f'Being {t} suffices for being {u}.',f'If a person is {t}, that person has to be {u}.'],
        'r_ifnot':[f'No person can be both {t} and {u}.',f'Being {t} rules out being {u}.',f'Anyone who is {t} must not be {u}.'],
        'r_and':[f'Anyone satisfying both {t} and {u} must also be {v}.',f'Being {t} together with being {u} suffices for being {v}.',f'The rule requires both qualities, {t} and {u}, to conclude {v}.'],
        'q_logic':[f'Given the records, is the claim that {n} is {t} true, false, or unknown?',f'Is {n} necessarily {t}, necessarily not {t}, or neither? Reply true, false, or unknown.',f'Classify the claim “{n} is {t}” as true, false, or unknown using the facts and rules only.']}
    return templates[k][style]
def make_row(split,i,family,variant,st,q,gold,style,world,depth):
    # Styles assigned to statements independently of variant; identical source slot stays identical.
    actual=solve(st,q);assert actual==gold,(family,variant,actual,gold)
    witness=[j for j,(k,a) in enumerate(st) if k in ('r_if','r_ifnot','r_and') and gold!='unknown' and solve(st[:j]+st[j+1:],q)!=gold]
    texts=[render(s,(style+j)%3) for j,s in enumerate(st)]
    ends=[];offset=0
    for t in texts:offset+=len(t.encode());ends.append(offset);offset+=1
    body=' '.join(texts)+'\n'+render(q,style%3)
    proof=" "+"; ".join(k+"("+", ".join(str(a[x]) for x in SLOTS[k])+")" for k,a in st+[q])+f" => {gold}."
    return {'id':world+'/'+variant,'source_id':world+'/'+variant,'world_id':world,'group_id':world,'index':i,'split':split,'subject':'logic','language':'en','family':variant+'/'+family,'kind':family,'variant':variant,'depth':depth,'prompt':body+'\nAnswer:','question_end':len(body.encode()),'statement_ends':ends,'statements':st,'question':q,'answer':gold,'formal':proof,'worked':' Exact logical replay: '+gold+'.','witness_rules':witness,'licence':'lab-generated','seed':SEED,'writer':'program:hope-conjunct-1230','wordings_writer':'hope','wording':{'language':'en','part':'taught' if split=='train' else 'held','templates':[[k,3000+(style+j)%3,'conjunct-gap'] for j,(k,a) in enumerate(st)]+[['q_logic',3000+style%3,'conjunct-gap']]}}
def build(split):
    names,traits=(TRAIN_NAMES,TRAIN_TRAITS) if split=='train' else (DEV_NAMES,DEV_TRAITS)
    rng=random.Random(f'{SEED}:{split}');rows=[]
    n_worlds=288 if split=='train' else 72
    for w in range(n_worlds):
        family='r_and-fact' if w%2==0 else 'mixed-fact'
        depth=1+(w//2)%6;style=(w//12)%3
        n,o=rng.sample(names,2)
        p=rng.sample(traits,depth+8); chain=p[:depth+1];x=chain[-1]
        b,z,den,d0,d1,d2,irrel=p[depth+1:depth+8]
        a=chain[0]
        common=[rec('r_if',chain[j],chain[j+1]) for j in range(depth)]
        break_idx=(w//12)%depth
        distractor=len(common);common.append(rec('r_if',d0,d1))
        conj=(b,x) if (w//2)%2 else (x,b)
        conj_idx=len(common); common.append(rec('r_and',*conj,z))
        if family=='mixed-fact':common.append(rec('r_ifnot',z,den))
        req=len(common);common.append(rec('r_fact',n,b))
        ir=len(common);common.append(rec('r_fact',o,irrel))
        # Same exact record ordering is applied in every variant.
        perm=list(range(len(common)+1));rng.shuffle(perm)
        def pert(st,which):
            st=copy.deepcopy(st)
            if which=='missing':st[req][1]['who']=o
            elif which=='path':
                aa=st[break_idx][1];bb=st[distractor][1]
                aa['trait2'],bb['trait2']=bb['trait2'],aa['trait2']
            elif which=='irrelevant':st[ir][1]['who']=n
            return [st[i] for i in perm]
        denial=common+[rec('r_not',n,z) if family=='r_and-fact' else rec('r_fact',n,den)]
        positive=common+[rec('r_fact',n,a)]
        world=f'conjunct-gap-1230/{split}/{w:04d}'
        for prefix,st,q in [('denial',denial,rec('q_logic',n,a)),('forward',positive,rec('q_logic',n,z))]:
            settled='false' if prefix=='denial' else 'true'
            for control,label in [('complete',settled),('missing','unknown'),('path','unknown'),('irrelevant',settled)]:
                rows.append(make_row(split,len(rows),family,prefix+'-'+control,pert(st,control),q,label,style,world,depth))
    return rows
def main():
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    manifest={'seed':SEED,'source':'new independent worlds, no source bank rewritten','purpose':'training supplement; dev for QA; original Lab_Train #361/#362 held remains unchanged','files':{}}
    for split in ['train','dev']:
        rs=build(split);data=b''.join((json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode() for r in rs)
        raw=gzip.compress(data,compresslevel=9,mtime=0);p=out/(split+'.jsonl.gz');p.write_bytes(raw)
        manifest['files'][p.name]={'worlds':len({r['world_id'] for r in rs}),'rows':len(rs),'sha256':hashlib.sha256(raw).hexdigest(),'plain_sha256':hashlib.sha256(data).hexdigest(),'families':dict(collections.Counter(r['family'] for r in rs)),'labels':dict(collections.Counter(r['answer'] for r in rs))}
    manifest['catalog_digests']=','.join(f"{s}={manifest['files'][s+'.jsonl.gz']['sha256']}" for s in ('train','dev'))
    (out/'MANIFEST.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
    print(json.dumps(manifest,indent=2))
if __name__=='__main__':main()

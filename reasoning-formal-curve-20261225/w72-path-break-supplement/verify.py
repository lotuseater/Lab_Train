#!/usr/bin/env python3
"""Independent Horn-closure solver and prompt parsing; no import from builder."""
import collections,gzip,hashlib,json,re,sys
from pathlib import Path
PATTERNS=[
 ('r_fact',r'It is established that (\w+) is (\w+)\.'),
 ('r_fact',r'(\w+) certainly counts as (\w+)\.'),
 ('r_fact',r'The record classifies (\w+) as (\w+)\.'),
 ('r_not',r'(\w+) is known not to be (\w+)\.'),
 ('r_not',r'The record expressly denies that (\w+) is (\w+)\.'),
 ('r_not',r'It is established that (\w+) is not (\w+)\.'),
 ('r_if',r'Whenever someone is (\w+), they must be (\w+)\.'),
 ('r_if',r'Being (\w+) suffices for being (\w+)\.'),
 ('r_if',r'If a person is (\w+), that person has to be (\w+)\.'),
 ('r_ifnot',r'No person can be both (\w+) and (\w+)\.'),
 ('r_ifnot',r'Being (\w+) rules out being (\w+)\.'),
 ('r_ifnot',r'Anyone who is (\w+) must not be (\w+)\.'),
 ('r_and',r'Anyone satisfying both (\w+) and (\w+) must also be (\w+)\.'),
 ('r_and',r'Being (\w+) together with being (\w+) suffices for being (\w+)\.'),
 ('r_and',r'The rule requires both qualities, (\w+) and (\w+), to conclude (\w+)\.'),
 ('q_logic',r'Given the records, is the claim that (\w+) is (\w+) true, false, or unknown\?'),
 ('q_logic',r'Is (\w+) necessarily (\w+), necessarily not \2, or neither\? Reply true, false, or unknown\.'),
 ('q_logic',r'Classify the claim “(\w+) is (\w+)” as true, false, or unknown using the facts and rules only\.')]
SLOT={'r_fact':['who','trait'],'r_not':['who','trait'],'q_logic':['who','trait'],'r_if':['trait','trait2'],'r_ifnot':['trait','trait2'],'r_and':['trait','trait2','trait3']}
def parse(t):
    hits=[]
    for k,p in PATTERNS:
        m=re.fullmatch(p,t)
        if m:hits.append([k,dict(zip(SLOT[k],m.groups()))])
    assert len(hits)==1,(t,hits)
    return hits[0]
def feasible(st,person,positive=(),negative=()):
    t=set(positive);f=set(negative);impl=[];excl=[]
    for k,a in st:
        if k=='r_fact' and a['who']==person:t.add(a['trait'])
        elif k=='r_not' and a['who']==person:f.add(a['trait'])
        elif k=='r_if':impl.append(({a['trait']},a['trait2']))
        elif k=='r_and':impl.append(({a['trait'],a['trait2']},a['trait3']))
        elif k=='r_ifnot':excl.append({a['trait'],a['trait2']})
    while True:
        n=len(t)
        for antecedent,consequent in impl:
            if antecedent<=t:t.add(consequent)
        if len(t)==n:break
    return not (t&f or any(x<=t for x in excl))
def answer(st,q):
    who=q[1]['who'];t=q[1]['trait']
    for p in {a['who'] for k,a in st if 'who'in a}:assert feasible(st,p)
    yes=feasible(st,who,[t]);no=feasible(st,who,negative=[t]);assert yes or no
    return 'unknown' if yes and no else 'true' if yes else 'false'
def words(r):
    b=r['prompt'].encode();end=r['statement_ends'];assert b[r['question_end']:]==b'\nAnswer:'
    parts=[b[i:j].decode().strip() for i,j in zip([0]+end,end)]
    q=b[end[-1]:r['question_end']].decode().strip()
    assert [parse(t) for t in parts]==r['statements'] and parse(q)==r['question']
    assert len(end)==len(r['statements']) and len(r['wording']['templates'])==len(end)+1
    return parts,q

def main():
    root=Path(sys.argv[1]);m=json.loads((root/'MANIFEST.json').read_text());sets={}; all_prompts=set(); total=0; worlds_total=0; cells=collections.Counter()
    for split in ['train','dev']:
        raw=(root/(split+'.jsonl.gz')).read_bytes();rs=[json.loads(x) for x in gzip.decompress(raw).splitlines()]
        assert hashlib.sha256(raw).hexdigest()==m['files'][split+'.jsonl.gz']['sha256']
        worlds=collections.defaultdict(dict);names=set();traits=set()
        for r in rs:
            assert r['split']==split and r['prompt'] not in all_prompts;all_prompts.add(r['prompt'])
            parts,q=words(r);st=r['statements'];gold=answer(st,r['question']);assert gold==r['answer']
            witness=[i for i,(k,a) in enumerate(st) if k=='r_if' and gold!='unknown' and answer(st[:i]+st[i+1:],r['question'])!=gold]
            assert r['witness_rules']==witness
            if gold!='unknown':assert len(witness)==r['depth']
            worlds[r['world_id']][r['variant']]=r
            for k,a in st+[r['question']]:
                names.update(v for f,v in a.items() if f=='who');traits.update(v for f,v in a.items() if f.startswith('trait'))
            cells[(split,r['variant'],r['depth'])]+=1;total+=1
        for w,vs in worlds.items():
            assert len(vs)==8
            for pref,settled,alternate in [('denial','false','sign'),('forward','true','missing')]:
                a=vs[pref+'-complete']
                assert a['answer']==settled
                for suffix,label,changes in [('path','unknown',2),('irrelevant',settled,2),(alternate,'unknown',1)]:
                    b=vs[pref+'-'+suffix];assert b['answer']==label and a['question']==b['question']
                    diff=[(x,y) for x,y in zip(a['statements'],b['statements']) if x!=y];assert len(diff)==changes
                    if suffix in ['path','irrelevant']:
                        assert all(x[0]==y[0]=='r_if' and x[1]['trait']==y[1]['trait'] for x,y in diff)
                        assert diff[0][0][1]['trait2']==diff[1][1][1]['trait2'] and diff[1][0][1]['trait2']==diff[0][1][1]['trait2']
                        assert collections.Counter(re.findall(r'\\w+|[^\\w\\s]',a['prompt']))==collections.Counter(re.findall(r'\\w+|[^\\w\\s]',b['prompt']))
                        changed={i for i,(x,y) in enumerate(zip(a['statements'],b['statements'])) if x!=y}
                        assert len(changed&set(a['witness_rules']))==(1 if suffix=='path' else 0)
                    elif suffix=='sign':
                        x,y=diff[0];assert x[0]=='r_not' and y[0]=='r_fact' and x[1]==y[1]
                    else:
                        x,y=diff[0];assert x[0]==y[0]=='r_fact' and x[1]['trait']==y[1]['trait'] and x[1]['who']!=y[1]['who']
            worlds_total+=1
        sets[split]=(set(worlds),names,traits)
    assert all(not x&y for x,y in zip(sets['train'],sets['dev']))
    print(json.dumps({'checked_rows':total,'checked_worlds':worlds_total,'unique_prompts':len(all_prompts),'all_witnesses_exact':True,'train_dev_world_name_trait_overlap':0,'matched_consequent_swaps_lexical_multiset_equal':True,'depth_cells':{str(k):v for k,v in sorted(cells.items())},'label_oracle':'independent Horn closure with query polarity feasibility','text_roundtrip':True},sort_keys=True))
if __name__=='__main__':main()

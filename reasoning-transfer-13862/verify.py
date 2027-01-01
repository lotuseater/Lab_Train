"""Audit clause disjointness, polarity, alignment and exact answers."""
import gzip,json,os,re,subprocess
from collections import Counter,defaultdict
from pathlib import Path

def clause(r):
    i=r['focus']
    bounds=[0]+r['statement_ends']
    return r['prompt'].encode()[bounds[i]:bounds[i+1]].decode().strip()

def mask(text):
    return re.sub(r'\b[a-z]\b','*',text)

seen=set()
ids=set()
train=set()
for split in ('train','held'):
    rows=list(map(json.loads,gzip.open(split+'.jsonl.gz')))
    assert len(rows)==576
    programs=[]
    counts=Counter()
    groups=defaultdict(set)
    for r in rows:
        assert r['split']==split and r['id'] not in ids and r['prompt'] not in seen
        seen.add(r['prompt'])
        ids.add(r['id'])
        text=clause(r)
        if split=='train':
            train.add(mask(text))
            groups[r['pair']].add(r['formal'])
        else:assert mask(text) not in train
        negatives=re.findall(r'\b(?:incorrect|untrue|false|absent|erroneous|not|хибно|хибним|неправильно|помилково|неправда|відсутня)\b',text)
        assert r['statements'][r['focus']][0]==('r_ifnot' if len(negatives)%2 else 'r_if')
        ends=[0]+r['statement_ends']+[r['question_end']]
        for (op,fields),i,j in zip(r['statements']+[r['question']],ends[:-1],ends[1:],strict=True):
            words=re.findall(r'\b[a-z]\b',r['prompt'].encode()[i:j].decode())
            assert sorted(words)==sorted(fields.values())
        seq='; '.join(f"{op}({', '.join(args.values())})" for op,args in r['statements']+[r['question']])
        assert r['formal']==seq+' => '+r['answer']+'.'
        programs.append(seq)
        counts[r['language'],r['answer']]+=1
    assert all(len(v)==1 for v in groups.values())
    out=subprocess.check_output([os.environ['SOLVE']],input='\n'.join(programs)+'\n',text=True)
    assert out.splitlines()==[r['answer'] for r in rows]
    print(split,counts)
# No teaching of the earlier diagnostic's whole focus sentences.
for r in map(json.loads,gzip.open('../reasoning-plain-13855/held.jsonl.gz')):
    assert r['prompt'] not in seen and mask(clause(r)) not in train

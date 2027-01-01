"""Check disjointness, operator semantics, bindings and execution."""
import re,gzip,json,subprocess,os
from collections import Counter

ids=set()
prompts=set()
clauses=set()
for split in ('train','held'):
    rows=list(map(json.loads,gzip.open(split+'.jsonl.gz')))
    programs=[]
    c=Counter()
    for r in rows:
        assert r['id'] not in ids and r['prompt'] not in prompts
        assert r['split']==split and '(' not in r['prompt'] and ')' not in r['prompt']
        ids.add(r['id'])
        prompts.add(r['prompt'])
        raw=r['prompt'].encode()
        ends=[0]+r['statement_ends']+[r['question_end']]
        spans=[raw[a:b].decode().strip() for a,b in zip(ends,ends[1:])]
        for s,(_,fields) in zip(spans,r['statements']+[r['question']],strict=True):
            assert sorted(re.findall(r'\b[a-z]\b',s))==sorted(fields.values())
        clause=spans[r['focus']]
        key=re.sub(r'\b[a-z]\b','*',clause)
        if split=='train':
            assert 'not false' not in clause and 'не є хибним' not in clause
            clauses.add(key)
        else:
            assert key not in clauses
        negatives=re.findall(r'\b(?:false|not|absent|incorrect|хибно|хибним|не|неправда|відсутня|помилково)\b',clause)
        assert r['statements'][r['focus']][0]==('r_ifnot' if len(negatives)%2 else 'r_if')
        seq='; '.join(f"{op}({', '.join(args.values())})" for op,args in r['statements']+[r['question']])
        assert r['formal']==seq+' => '+r['answer']+'.'
        programs.append(seq)
        c[r['language'],r['answer']]+=1
    assert len(rows)==(384 if split=='train' else 320)
    out=subprocess.check_output([os.environ['SOLVE']],text=True,input='\n'.join(programs)+'\n')
    assert out.splitlines()==[r['answer'] for r in rows]
    print(split,c)

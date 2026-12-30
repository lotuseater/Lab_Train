# Leak check: the 1,790 gb1984 bridge rows of mixed-topic-27b/replay-21topic-logic-bridge-20261230 (Lab_Train #401)
# against every glue-bridge evaluation input. Three tests: exact prompt, same prompt after renaming single letters and
# numbers, any shared 13-word run. Run from the Lab_Train root with both folders checked out.
import gzip,json,re,glob,collections
def norm(s):return ' '.join(s.lower().split())
def shape(s):return re.sub(r'\d+','N',re.sub(r'\b[a-z]\b','V',norm(s)))
def runs(s,k=13):
    w=norm(s).split(); return {' '.join(w[i:i+k]) for i in range(len(w)-k+1)}
body=lambda p:p.rsplit('\nAnswer:',1)[0]
gb=[json.loads(l) for l in gzip.open('mixed-topic-27b/replay-21topic-logic-bridge-20261230/data/train.jsonl.gz','rt')]
gb=[r for r in gb if r['group_id'].startswith('gb1984/')]
ex={norm(body(r['prompt'])) for r in gb}; sh={shape(body(r['prompt'])) for r in gb}; rn=set().union(*(runs(r['prompt']) for r in gb))
print('bridge rows',len(gb))
for f in sorted(glob.glob('reasoning-glue-bridge-20261230-induction/*-inputs.jsonl')+glob.glob('reasoning-glue-bridge-20261230-names/*.jsonl')
                +['reasoning-glue-bridge-20261230/native/dev.jsonl','reasoning-glue-bridge-20261230/dev/inputs.jsonl','reasoning-glue-bridge-20261230/challenge/inputs.jsonl']):
    ts=[body(json.loads(l)['prompt']) for l in open(f)]
    print(f"{f}: {len(ts)} rows, exact {sum(norm(t) in ex for t in ts)}, renamed shape {sum(shape(t) in sh for t in ts)}, 13-word run {sum(bool(runs(t)&rn) for t in ts)}")

"""Materialize native bank and text-only replay. Fail closed on drift."""
from build import R,prepare,Path,hashlib,json
import sys,random
def digest():
    return {str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest()
            for d in ['lessons','recursive','reasoning','native','dev','challenge']
            for f in sorted((R/d).iterdir())}
def read(name):
    return list(map(json.loads,(R/name).read_text().splitlines()))
def materialize(out):
    plan=json.loads((R/'PLAN.json').read_text())
    if plan['sha256']!=digest():raise ValueError('bundle changed')
    rows=[r for p in plan['text_train'] for r in read(p)]
    train=rows+read('native/train.jsonl')
    dev=read('native/dev.jsonl')+read('dev/inputs.jsonl')+read('challenge/inputs.jsonl')
    for field in ('id','prompt'):
        if len({r[field] for r in train+dev})!=len(train+dev):raise ValueError('collision '+field)
    random.Random(78003).shuffle(rows)
    prepare(out)
    with (out/'replay.jsonl').open('w') as f:
        for r in rows:
            if r['text']!=r['prompt']+' '+r['response']:raise ValueError(r['id'])
            print(json.dumps({k:r[k] for k in ['id','group_id','language','topic','prompt','response','text']}),file=f)
    print(len(rows),'train replay rows')
if __name__=='__main__':materialize(Path(sys.argv[1]))

#!/usr/bin/env python3
"""Rebuild the conservative W72 refresh. Corpus selection uses only training
source group metadata and predeclared fraction. Held records are used solely
for exact collision exclusion/audit; never copied to train."""
import collections, gzip, hashlib, json, random, re, shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; OUT=Path(__file__).parent/'data'
W=ROOT/'reasoning-formal-curve-20261225/w72'
U=ROOT/'reasoning-formal-curve-20261225/w72-tollens-combined-path/data'
L=ROOT/'reasoning-formal-curve-20261225/w72-long-count-supplement/data'
G=ROOT/'reasoning-glue-bridge-20261230/native'
SPLITS={'dev':W/'dev.jsonl.gz','long':W/'long.jsonl.gz','words':W/'words.jsonl.gz','digits':W/'digits.jsonl.gz','held_all':W/'held_all.jsonl.gz','other':W/'other.jsonl.gz','held_tollens':U/'held_tollens.jsonl.gz','held_tollens_path':U/'held_tollens_path.jsonl.gz','held_longcount':L/'held.jsonl.gz'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    with (gzip.open(p,'rt',encoding='utf-8') if p.suffix=='.gz' else p.open(encoding='utf-8')) as f: return [json.loads(l) for l in f if l.strip()]
def formal(r):return re.sub(r'\s+','',r['formal'].split('=>',1)[0]).lower().strip(';')
def prompt(r):return ' '.join(r['prompt'].casefold().split())
def rows_digest(rows):
    return hashlib.sha256(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n' for r in rows).encode()).hexdigest()
def group(r):return r.get('group_id',r.get('id'))
manifest_path=OUT.parent/'MANIFEST.json'
prior=json.loads(manifest_path.read_text()) if manifest_path.exists() else None
if prior:
    for name,digest in prior['source_sha256'].items():
        assert sha(ROOT/name)==digest, f'source drift: {name}'
held={s:read(p) for s,p in SPLITS.items()}
held_rows=[r for v in held.values() for r in v]; HF={formal(r) for r in held_rows}; HP={prompt(r) for r in held_rows}
base=read(W/'train.jsonl.gz')
assert not any(formal(r) in HF or prompt(r) in HP for r in base)
existingF={formal(r) for r in base};existingP={prompt(r) for r in base}
u=read(U/'train.jsonl.gz'); groups=collections.defaultdict(list)
for r in u:groups[group(r)].append(r)
strata=collections.defaultdict(list)
for k,rows in groups.items():strata[tuple(sorted(x['family'] for x in rows))].append(k)
# Match the size of the long-count supplement to within a group; sample all
# logic families at the same approximately 27.75% group dose, never split twins.
rng=random.Random(1230); selected=[]
for stratum, keys in sorted(strata.items()):
    keys=sorted(keys);rng.shuffle(keys); n=round(len(keys)*4608/16606)
    for k in keys[:n]:selected.extend(groups[k])
candidate=[('union_logic',selected),('long_count',read(L/'train.jsonl.gz')),('glue_bridge',read(G/'train.jsonl'))]
train=list(base); excluded={}; accepted={}
for label,source in candidate:
    gg=collections.defaultdict(list)
    for r in source:gg[group(r)].append(r)
    kept=[];tripped=[]
    for k,rs in gg.items():
        if any(formal(r) in HF or prompt(r) in HP or formal(r) in existingF or prompt(r) in existingP for r in rs):
            tripped.append(k);continue
        assert len({formal(r) for r in rs})==len(rs)
        kept.extend(rs);existingF.update(map(formal,rs));existingP.update(map(prompt,rs))
    excluded[label]=tripped;accepted[label]=kept;train.extend(kept)
assert not any(formal(r) in HF or prompt(r) in HP for r in train)
# Base rows are unchanged and kept in original order; the trainer randomizes.
OUT.mkdir(exist_ok=True)
with (OUT/'train.jsonl.gz').open('wb') as raw:
    with gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0,compresslevel=6) as f:
        for r in train:f.write((json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode())
for s,p in SPLITS.items():shutil.copyfile(p,OUT/(s+'.jsonl.gz'))
source_paths=[W/'train.jsonl.gz',U/'train.jsonl.gz',L/'train.jsonl.gz',G/'train.jsonl',*SPLITS.values()]
manifest={'schema':'w72-refresh-v1','seed':1230,'train_sources':{'w72':len(base),**{k:len(v) for k,v in accepted.items()}},'subject_counts':dict(collections.Counter(r['subject'] for r in train)),'source_sha256':{str(p.relative_to(ROOT)):sha(p) for p in source_paths},'source_exclusion_group_ids':excluded,'train_record_digest':rows_digest(train),'splits':{s:{'rows':len(train) if s=='train' else len(held[s]),'sha256':sha(OUT/(s+'.jsonl.gz'))} for s in ['train',*SPLITS]},'logic_targets':'exact','provenance':'Original W72 plus group-stratified #368 and all #370, #395 native train only; no text replay or #395 public dev. Held files copied byte-for-byte. Exact normalized ordered formal and normalized prompt overlap check; not a proof of graph isomorphism or blind transfer.'}
if prior:
    assert manifest==prior, 'rebuild differs from pinned manifest'
else:
    manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:manifest[k] for k in ['train_sources','subject_counts','splits','source_exclusion_group_ids']},indent=2))

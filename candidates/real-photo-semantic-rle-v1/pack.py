import base64, collections, hashlib, io, itertools, json, pathlib, re, sys
import numpy as np
from PIL import Image
root=pathlib.Path(sys.argv[1])
src=json.load(open(root/'source.json'))
p,masks=src['p'],src['m']
def sha(b): return hashlib.sha256(b).hexdigest()
def jline(o): return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n'
def dump(path,rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(''.join(jline(o) for o in rows),encoding='utf-8')
def runs(a):
    a=a.ravel(); group=[sum(1 for _ in g) for _,g in itertools.groupby(a)]
    return ([0] if a[0] else [])+group
def restore(r,w,h,grid):
    a=np.repeat(np.arange(len(r))%2,r).reshape(grid,grid).astype(np.uint8)*255
    return np.asarray(Image.fromarray(a).resize((w,h),Image.Resampling.NEAREST))>0
stats={}; encoded={}
for x in masks:
    raw=base64.b64decode(''.join(x['b64'].split()),validate=True); assert sha(raw)==x['sha256']
    assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==x['blob']
    im=Image.open(io.BytesIO(raw)).convert('L'); a=np.asarray(im)>0
    assert a.any()
    old=Image.fromarray(a.astype(np.uint8)*255)
    data={}
    for g in (48,64):
        compact=np.asarray(old.resize((g,g),Image.Resampling.BOX))>=128
        r=runs(compact); assert sum(r)==g*g
        ar=restore(r,*im.size,g)
        iou=float((ar&a).sum()/(ar|a).sum())
        data[g]=(r,iou,int(compact.sum()),tuple(im.size))
        stats.setdefault(g,[]).append((x['k'],x['sp'],x['target'],iou,int(compact.sum())))
    encoded[(x['k'],x['sp'],x['target'])]=data
for g,rows in stats.items():
    print(g,'mean',sum(x[3] for x in rows)/len(rows),'min',min(x[3] for x in rows),'below .72',sum(x[3]<.72 for x in rows),'zero',sum(x[4]==0 for x in rows),'lowest',sorted(rows,key=lambda x:x[3])[:4])
grid=64
out=root/'out'; out.mkdir(exist_ok=True)
sources=[]; assets=[]; all_stats=[]; global_ids=set(); photo_splits={}; creator_splits={}
for sp in ('train','held'):
    inp=[]; tgt=[]
    for k in ('v1','sem'):
        src_k='v1' if k=='v1' else 'v2'
        src_dir='real-photo-referents-v1' if k=='v1' else 'real-photo-referents-v2'
        src_pin='16ae203061e5404b5640017f37b4d0c40945f677' if k=='v1' else '36e37729515fc9757e29dbe62e5e433c10686aee'
        sr={x['photo_id']:{**x,'size':x.get('size') or [x['width'],x['height']]} for x in p[src_k]['sources.jsonl'] if x['split']==sp}
        keys={x['id']:x for x in p[k][sp+'/key.jsonl']}
        used=set()
        for row in p[k][sp+'/input.jsonl']:
            key=keys.pop(row['id']); sid=key['photo_id']; s=sr[sid]; used.add(sid)
            assert row['image']==s['image'] and set(row)=={'id','image','prompt'}
            assert row['id'] not in global_ids; global_ids.add(row['id'])
            assert key['language'] in ('en','uk')
            assert not re.search(r'\b\d{1,4}\s*[,;]\s*\d{1,4}\b|0.?1000|\bpoint\b|точк',row['prompt'],re.I)
            prev=photo_splits.setdefault(s['image_sha256'],sp); assert prev==sp
            creator=s['source_rights']['creator_profile']; prev=creator_splits.setdefault(creator,sp); assert prev==sp
            status=key['status']; answer={'status':status}
            if status=='outlined':
                r,iou,occupied,shape=encoded[k,sp,key['target_id']][grid]
                assert list(shape)==s['size'] and iou>=.72 and occupied>0
                answer['runs']=r
                all_stats.append({'id':row['id'],'target_id':key['target_id'],'split':sp,'mask_iou':iou})
            else: assert status in ('target_absent','ambiguous_target')
            extra= (" Return only JSON with status outlined and runs for a 64×64 mask of the original photo (no padding); runs alternate background and foreground in row-major order, starting with background. If absent or ambiguous, return only status target_absent or ambiguous_target."
                    if key['language']=='en' else
                    " Поверніть лише JSON зі статусом outlined і runs для маски 64×64 початкового фото (без рамки); довжини серій чергують фон і об’єкт по рядках, починаючи з фону. Якщо об’єкта немає або він неоднозначний, поверніть лише статус target_absent або ambiguous_target.")
            inp.append({'id':row['id'],'image':row['image'],'prompt':row['prompt']+extra})
            tgt.append({'id':row['id'],'language':key['language'],'photo_id':sid,'pair_group':key['group_id']+'-'+key['language'],'target_id':key.get('target_id'),'answer':answer})
        assert not keys
        for sid in sorted(used):
            s=sr[sid]
            sources.append(s)
            assets.append({'source_dir':src_dir,'source_pin':src_pin,'path':s['image'],'sha256':s['image_sha256']})
    dump(out/sp/'inputs.jsonl',inp);dump(out/sp/'targets.jsonl',tgt)
    print(sp,len(inp),collections.Counter(x['answer']['status'] for x in tgt),'unique sources',len({x['photo_id'] for x in tgt}))
dump(out/'sources.jsonl',sources)
dump(out/'ASSET-SOURCE.jsonl',assets)
dump(out/'CODEC-AUDIT.jsonl',all_stats)
manifest={'format':'semantic-referent-64-rle-v1','grid_size':64,'files':{x['path']:x['sha256'] for x in assets}}
for f in ['sources.jsonl','train/inputs.jsonl','train/targets.jsonl','held/inputs.jsonl','held/targets.jsonl']:
    manifest['files'][f]=sha((out/f).read_bytes())
(out/'MANIFEST.json').write_text(json.dumps(manifest,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('unique assets',len(assets),'unique creators',len(creator_splits),'manifest SHA256',sha((out/'MANIFEST.json').read_bytes()))

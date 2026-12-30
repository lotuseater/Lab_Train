import argparse, collections, hashlib, itertools, json, pathlib, urllib.request
from PIL import Image, ImageOps
P=pathlib.Path(__file__).resolve().parent
a=argparse.ArgumentParser();a.add_argument('--originals',type=pathlib.Path);a.add_argument('--restore',action='store_true');args=a.parse_args()
M=json.loads((P/'manifest.json').read_text());D={d['id']:d for d in M}
def h(b):return hashlib.sha256(b).hexdigest()
assert len(D)==16
assert len({d['original_sha256'] for d in M})==len(D)
assert len({d['decoded_sha256'] for d in M})==len(D)
assert len({d['derivative_sha256'] for d in M})==len(D)
assert len({d['source_page'] for d in M})==len(D)
train=[d for d in M if d['split']=='train'];held=[d for d in M if d['split']=='held']
assert set(d['credit'] for d in train).isdisjoint(d['credit'] for d in held)
assert all(collections.Counter(d['category'] for d in split)==dict.fromkeys(['animals','forest','landscape','building'], n) for split,n in [(train,3),(held,1)])
assert min((int(x['dhash'],16)^int(y['dhash'],16)).bit_count() for x,y in itertools.product(train,held))>=10
for d in M:
 assert d['rights']=='Public Domain' and d['source_page'].startswith('https://www.fws.gov/media/') and d['credit']
 f=P/'images'/d['derivative_file']; assert h(f.read_bytes())==d['derivative_sha256']
 im=Image.open(f).convert('RGB'); assert im.size==(448,448) and h(im.tobytes())==d['derivative_pixel_sha256']
 if args.originals:
  q=args.originals/d['original_file']
  if args.restore and not q.exists():
   args.originals.mkdir(parents=True,exist_ok=True)
   assert d['original_url'].startswith('https://www.fws.gov/')
   with urllib.request.urlopen(d['original_url'], timeout=60) as r: b=r.read(d['original_bytes']+1)
   assert len(b)==d['original_bytes'] and h(b)==d['original_sha256'];q.write_bytes(b)
  b=q.read_bytes();assert len(b)==d['original_bytes'] and h(b)==d['original_sha256']
  im=ImageOps.exif_transpose(Image.open(q)).convert('RGB');assert list(im.size)==d['original_size'] and h(im.tobytes())==d['decoded_sha256']
all_ids=set()
for s,n in [('train',92),('held',32)]:
 R=[json.loads(l) for l in (P/(s+'.jsonl')).read_text().splitlines()]
 assert len(R)==n
 for r in R:
  assert r['id'] not in all_ids;all_ids.add(r['id'])
  d=D[r['photo_id']];assert d['split']==s and r['image']=='images/'+d['derivative_file']
  assert r['answer']=={'en':{'1':'yes','0':'no'},'uk':{'1':'так','0':'ні'}}[r['language']][d['attributes'][r['attribute']]]
 g=collections.defaultdict(list)
 for r in R:g[(r['photo_id'],r['attribute'])].append(r)
 assert all({r['language'] for r in v}=={'en','uk'} and len(v)==2 for v in g.values())
 for k in {r['attribute'] for r in R}:
  assert {r['answer'] for r in R if r['language']=='en' and r['attribute']==k}=={'yes','no'}
C=[json.loads(l) for l in (P/'no_image_controls.jsonl').read_text().splitlines()]
assert len(C)==8 and all(r['image'] is None and r['photo_id'] is None and r['answer']==('unknown' if r['language']=='en' else 'невідомо') for r in C)
print('PASS: 16 photo hashes and pixel hashes; 12/4 grouped; 92/32 paired EN/UK; 8 separate no-image controls; originals:',bool(args.originals))

"""Resolve only the four already-reviewed parent data packs using exact pins."""
import gzip,hashlib,json,pathlib,sys
if len(sys.argv)!=4:raise SystemExit('usage prepare.py LAB_TRAIN_ROOT MANIFEST WORK_DIR')
root=pathlib.Path(sys.argv[1]);m=json.load(open(sys.argv[2]));out=pathlib.Path(sys.argv[3]);out.mkdir(parents=True,exist_ok=True)
for tag,spec in m['sources'].items():
 for name,expected in spec['files'].items():
  p=root/spec['root']/name;raw=p.read_bytes()
  if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError(f'digest differs: {p}')
  (out/(tag+'-'+pathlib.Path(name).name.removesuffix('.gz'))).write_bytes(gzip.decompress(raw))

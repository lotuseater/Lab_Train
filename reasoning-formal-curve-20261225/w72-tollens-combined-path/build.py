"""Assemble immutable source gzip members and held files without reserializing."""
import hashlib,json,sys
from pathlib import Path
root=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
m=json.loads(Path(__file__).with_name('MANIFEST.json').read_text())
def check(blob,sha):assert hashlib.sha256(blob).hexdigest()==sha;return blob
raw={k:check((root/v['path']).read_bytes(),v['sha256']) for k,v in m['inputs'].items()}
for key,v in m['files'].items():
 if key=='train':b=b''.join(raw[x] for x in m['train_order'])
 else:b=check((root/v['path']).read_bytes(),v['sha256'])
 (out/(key+'.jsonl.gz')).write_bytes(check(b,v['sha256']))

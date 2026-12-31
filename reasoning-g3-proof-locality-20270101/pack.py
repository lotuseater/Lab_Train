#!/usr/bin/env python3
"""Partition generated rows on complete world boundaries; canonical raw SHA."""
import gzip, hashlib, json, pathlib, sys
src=pathlib.Path(sys.argv[1]); out=pathlib.Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
lines=src.read_bytes().splitlines(keepends=True)
assert len(lines)==6144
worlds=[json.loads(l)["world_id"] for l in lines]
assert len(set(worlds))==256 and all(len(set(worlds[i:i+24]))==1 for i in range(0,len(lines),24))
digest=lambda x:hashlib.sha256(x).hexdigest()
shards=[]
for k in range(4):
    keys=worlds[k*1536:(k+1)*1536]; raw=b"".join(lines[k*1536:(k+1)*1536])
    name=f"train-{k:02}.jsonl.gz"; data=gzip.compress(raw,compresslevel=9,mtime=0);(out/name).write_bytes(data)
    shards.append({"file":name,"rows":1536,"worlds":64,"first_world":keys[0],"last_world":keys[-1],"sha256":digest(data),"raw_sha256":digest(raw),"bytes":len(data),"git_blob":hashlib.sha1(("blob "+str(len(data))+"\0").encode()+data).hexdigest()})
manifest={"split":"train","seed":202701010425,"license":"CC0-1.0","worlds":256,"rows":6144,"raw_sha256":digest(b"".join(lines)),
    "purpose":"CPU-qualified graph-locality replacement for #423 candidate; Native tokenizer/registration required before use; never a held set","shards":shards}
(out/"MANIFEST.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
assert b"".join(gzip.decompress((out/s["file"]).read_bytes()) for s in shards)==src.read_bytes()

"""Reformat only the already-frozen #415/#416 prompt-only inputs.
Usage: python3 build.py SOURCE_DIR OUTPUT_DIR (the four source filenames below).
Never read labels; this pack is evaluation-only and must not enter CE replay.
"""
from pathlib import Path
from collections import defaultdict
import gzip, hashlib, io, itertools, json, re, sys

PIN = {
    "orig-en": "68143f800cc44d5767a45458b7f5049b98ff04f50eff7386241f7476e1bb8753",
    "orig-uk": "4ad18961368d2ce2e8ccb4cfe4d01283d30f51db0d5c04248f9ccfbb3c513904",
    "swap-en": "832d519549626b9c470af7973ab465cb96fe3d9f1c1f35f1cea2bded988107b4",
    "swap-uk": "52e247eb346cee7306666593ad214ddd59f1b95d1db31286bc04793da68ff60c",
}
SALT = b"learning-lab-g3-free-panel-20261231-v1\x00"
CAP = 64
def sha(b): return hashlib.sha256(b).hexdigest()
def serialize(x): return json.dumps(x, ensure_ascii=False, separators=(",", ":")).encode() + b"\n"
def compress(b):
    out=io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=out, mtime=0, compresslevel=9) as f: f.write(b)
    return out.getvalue()

def build(src, out):
    out.mkdir(parents=True, exist_ok=True)
    by_world = defaultdict(dict)
    all_ids = set()
    for arm, expected in PIN.items():
        raw=(src / f"{arm}.jsonl.gz").read_bytes()
        assert sha(raw)==expected, f"{arm}: wrong frozen input digest"
        rows=gzip.decompress(raw).splitlines()
        assert len(rows)==1152
        mode, lang=arm.split("-")
        for line in rows:
            r=json.loads(line)
            assert set(r)=={"id","prompt"} and isinstance(r["prompt"],str) and r["prompt"].strip()
            parts=r["id"].split("/")
            assert len(parts)==(5 if mode=="swap" else 4)
            world, l, sign, style=parts[:4]
            assert re.fullmatch("g3unseen-[a-f0-9]{16}",world)
            assert l==lang and sign in {"0","1"} and style in {"neutral","interrogative","double"}
            assert mode=="orig" or parts[4]=="swap"
            assert r["id"] not in all_ids and len(r["id"])<=128
            all_ids.add(r["id"])
            by_world[world][(mode,l,sign,style)]={**r,"max_new_tokens":CAP}
    assert len(by_world)==192 and len(all_ids)==4608
    expected=set(itertools.product(("orig","swap"),("en","uk"),("0","1"),("neutral","interrogative","double")))
    assert all(set(rows)==expected for rows in by_world.values())
    worlds=sorted(by_world,key=lambda w:(sha(SALT+w.encode()),w))
    manifest={"schema":"lab-g3-prompt-only-shards.v1","eval_only":True,"source_commits":{"#415":"aa2d9167dfffa09d68912577ec61077605273415","#416":"92e9bb86f7fe607a1c21126acc3dc4111261527d"},"source_sha256":PIN,"order_salt":SALT[:-1].decode(),"worlds":len(worlds),"rows":len(all_ids),"cap":CAP,"shards":[]}
    for s,i in enumerate(range(0,len(worlds),10)):
        group=worlds[i:i+10]
        rows=[by_world[w][k] for w in group for k in sorted(by_world[w])]
        assert len(rows)<=256 and len(rows)*CAP<=32768
        data=b"".join(map(serialize,rows))
        gz=compress(data)
        assert len(gz)<=4*1024*1024
        file=f"held-{s:02d}.jsonl.gz"
        (out/file).write_bytes(gz)
        manifest["shards"].append({"file":file,"worlds":group,"rows":len(rows),"cap_total":len(rows)*CAP,"sha256":sha(gz),"decoded_sha256":sha(data),"id_order_sha256":sha(b"".join((r["id"]+"\n").encode() for r in rows))})
    (out/"MANIFEST.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n")
    print(f"generated {len(worlds)} worlds in {len(manifest['shards'])} shards, {len(all_ids)} rows")
if __name__=="__main__":
    build(Path(sys.argv[1]),Path(sys.argv[2]))

"""Check tokenizer identity, round-trip and exact prompt IDs for the prose rows."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from tokenizers import Tokenizer

PIN = "fe000e3ed39ed12b8d2481d527d44f93c65d37e87645d2dcc80d1bf9d50d2927"


def audit(args):
    rows = [json.loads(r) for r in gzip.decompress(args.prose.read_bytes()).splitlines()]
    payload = "".join(json.dumps({"prompt": text},ensure_ascii=False)+"\n"
                      for row in rows for text in (row["prompt"]," "+row["answer"]))
    expected = None
    models = {}
    for label,directory in (("2B",args.b2),("9B",args.b9)):
        raw=(directory/"tokenizer.json").read_bytes()
        assert sha256(raw).hexdigest()==PIN
        model=Tokenizer.from_str(raw.decode())
        proc=subprocess.run([args.native.resolve(),directory.resolve()],input=payload,
                            text=True,capture_output=True,check=True)
        ids=[json.loads(line) for line in proc.stdout.splitlines()]
        texts=[t for row in rows for t in (row["prompt"]," "+row["answer"])]
        assert ids==[model.encode(text,add_special_tokens=False).ids for text in texts]
        assert [model.decode(i,skip_special_tokens=False) for i in ids]==texts
        assert len({tuple(line) for line in ids[::2]})==len(rows)
        assert expected is None or expected==ids
        expected=ids
        models[label]={"tokenizer_sha256":PIN,"roundtrip_prompts":len(rows),"exact_prompt_collisions":0,
                       "native_tokenizers_parity":True}
    count = [len(p) for p in expected[::2]]
    return dict(models=models,prompt_min=min(count),prompt_max=max(count),prompt_tokens=sum(count),
                answers_tokens=sum(map(len,expected[1::2])),
                native_ids_sha256=sha256(json.dumps(expected,separators=(",",":")).encode()).hexdigest())


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    for name in ("prose","b2","b9","native"):
        parser.add_argument(f"--{name}",type=Path,required=True)
    print(json.dumps(audit(parser.parse_args()),indent=2,sort_keys=True))

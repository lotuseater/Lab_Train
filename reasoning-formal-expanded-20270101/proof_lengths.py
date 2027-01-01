import argparse
from collections import Counter,defaultdict
import gzip,json
import hashlib
from tokenizers import Tokenizer
from pathlib import Path
cli = argparse.ArgumentParser(description="Audit proof worlds without truncating either language")
cli.add_argument("proof", type=Path, help="bytewise concatenation of the four pinned #425 gzip shards")
cli.add_argument("tokenizer", type=Path)
args = cli.parse_args()
p, t = args.proof, args.tokenizer
assert hashlib.sha256(p.read_bytes()).hexdigest() == "d853446963797d2691da41a118ac1b4a31d5afcb002b06ad84bbf7457fb4e64b"
assert hashlib.sha256(t.read_bytes()).hexdigest() == "fe000e3ed39ed12b8d2481d527d44f93c65d37e87645d2dcc80d1bf9d50d2927"
rows=list(map(json.loads,gzip.open(p,"rt")))
codec=Tokenizer.from_file(str(t))
limits=(384,512,576,640,704)
buckets=defaultdict(Counter)
maxima=Counter()
world=Counter()
for row,enc in zip(rows,codec.encode_batch([r["prompt"]+"\n"+r["answer"] for r in rows],add_special_tokens=False),strict=True):
    lang=row["wording"]["language"]
    n=len(enc.ids)
    buckets[lang][next(end for end in limits if n<=end)]+=1
    maxima[lang]=max(maxima[lang],n)
    world[row["world_id"]]+=n>512
print(json.dumps(dict(tokenizer_sha256=hashlib.sha256(t.read_bytes()).hexdigest(),
   proof_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),rows=len(rows),worlds=len(world),
   inclusive_bucket_upper_bounds=limits,rows_by_language_and_bucket_end=buckets,max_prompt_newline_answer=maxima,
   complete_worlds_at_512=sum(v==0 for v in world.values()),complete_worlds_at_704=len(world)),indent=2,sort_keys=True))

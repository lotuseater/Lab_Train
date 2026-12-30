"""w72-longcount: the w72 bank with the long counting supplement (Lab_Train #370) added to train.

train = w72 train (20,000 rows, byte for byte as lines) followed by #370 train (4,608 rows); every w72 held split copied
byte for byte; #370 dev as lcdev, #370 held split by statement count as lch2528 (25-28, inside the trained lengths) and
lch2932 (29-32, past them). Deterministic: gzip with mtime 0.

python build.py  (from this folder; reads ../w72 and ../w72-long-count-supplement/data)
"""
import gzip, hashlib, json, os, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
W72 = os.path.join(HERE, "..", "w72")
SUP = os.path.join(HERE, "..", "w72-long-count-supplement", "data")
OUT = os.path.join(HERE, "data")


def lines(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return [l if l.endswith("\n") else l + "\n" for l in f if l.strip()]


def write(name, rows):
    path = os.path.join(OUT, name + ".jsonl.gz")
    with open(path, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as g:
        g.write("".join(rows).encode("utf-8"))


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


os.makedirs(OUT, exist_ok=True)
write("train", lines(os.path.join(W72, "train.jsonl.gz")) + lines(os.path.join(SUP, "train.jsonl.gz")))
for split in ("dev", "words", "long", "digits", "held_all", "other"):
    shutil.copyfile(os.path.join(W72, split + ".jsonl.gz"), os.path.join(OUT, split + ".jsonl.gz"))
write("lcdev", lines(os.path.join(SUP, "dev.jsonl.gz")))
held = lines(os.path.join(SUP, "held.jsonl.gz"))
write("lch2528", [l for l in held if json.loads(l)["statement_count"] <= 28])
write("lch2932", [l for l in held if json.loads(l)["statement_count"] > 28])
manifest = {f[:-9]: {"sha256": sha(os.path.join(OUT, f)), "rows": sum(1 for _ in gzip.open(os.path.join(OUT, f), "rt"))}
            for f in sorted(os.listdir(OUT)) if f.endswith(".jsonl.gz")}
manifest["sources"] = {"w72_train": sha(os.path.join(W72, "train.jsonl.gz")), "supplement_train": sha(os.path.join(SUP, "train.jsonl.gz")),
                       "supplement_dev": sha(os.path.join(SUP, "dev.jsonl.gz")), "supplement_held": sha(os.path.join(SUP, "held.jsonl.gz"))}
with open(os.path.join(OUT, "MANIFEST.json"), "w") as f:
    json.dump(manifest, f, indent=1, sort_keys=True)
    f.write("\n")
print(json.dumps(manifest, indent=1, sort_keys=True))

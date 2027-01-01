import gzip
import json
from pathlib import Path


def read(p):
    with gzip.open(p) as f:
        return list(map(json.loads, f))


primary = read(Path("../reasoning-matched-14199/dev.jsonl.gz"))
primary = [r for r in primary if r["header"] == "plain"]
swap = read(Path("../reasoning-signed-14220/swap-dev.jsonl.gz"))


def transfer(r):
    text = ""
    ends = []
    start = 0
    raw = r["prompt"].encode()
    for end in r["statement_ends"]:
        sentence = raw[start:end].decode()
        if "Кожен зі значком " in sentence:
            sentence = sentence.replace(
                "Кожен зі значком ", "Людина зі значком "
            ).replace(" має ", " одержує ")
        text += sentence
        ends.append(len(text.encode()))
        start = end
    text += raw[start:].decode()
    return dict(
        r,
        id=r["id"] + "/cross",
        prompt=text,
        statement_ends=ends,
        question_end=r["question_end"] + ends[-1] - start,
    )


cross = [transfer(r) for r in primary + swap if r["language"] == "uk"]
assert len({r["prompt"] for r in cross}) == 36
Path("cross.jsonl.gz").write_bytes(
    gzip.compress(
        "".join(json.dumps(r, sort_keys=True) + "\n" for r in cross).encode(), mtime=0
    )
)

"""Additional B2 read-only W72 twin. Reuse unmodified files from w72-trait."""
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

assert __debug__
here = Path(__file__).resolve().parent
solver, output = sys.argv[1:]
out = Path(output)
out.mkdir()
seen = set()
for k in ("train", "digits", "held_all", "other", "long"):
    target = out / (k + ".jsonl.gz")
    shutil.copyfile(here / "w72-trait" / target.name, target)
    with gzip.open(target) as f:
        seen.update(json.loads(line)["prompt"] for line in f)
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run([sys.executable, here / "build.py", tmp], check=True)
    subprocess.run([sys.executable, here / "direct_unknown.py", tmp, solver], check=True)
    for split, names in (("dev", ("direct", "gap")), ("words", ("front", "broken"))):
        rows = []
        for panel in names:
            with gzip.open(Path(tmp) / (panel + ".jsonl.gz")) as f:
                for row in map(json.loads, f):
                    assert row["prompt"] not in seen
                    seen.add(row["prompt"])
                    row.update(index=len(rows), split=split, panel=panel)
                    rows.append(row)
        assert len(rows) == 128
        for a, b in zip(rows[:64], rows[64:], strict=True):
            assert a["group_id"] == b["group_id"]
            assert a["question"][1]["who"] == b["question"][1]["who"]
            assert a["wording"]["language"] == b["wording"]["language"]
        data = "".join(json.dumps(r, sort_keys=True)+"\n" for r in rows).encode()
        (out / (split + ".jsonl.gz")).write_bytes(gzip.compress(data, mtime=0))
for file in out.glob("*.jsonl.gz"):
    if file.stem.split(".")[0] not in {"dev", "words", "long"}:
        continue
    with gzip.open(file) as f:
        rows = list(map(json.loads, f))
    predicted = subprocess.check_output([solver], input="".join(r["formal"]+"\n" for r in rows), text=True)
    assert predicted.splitlines() == [r["answer"] for r in rows]

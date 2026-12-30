"""Offer each assembled row to the existing native chance-evidence checker."""
import gzip
import json
from pathlib import Path


def quoted(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\t") + '"'


if __name__ == "__main__":
    root = Path(__file__).resolve().parent / "data"
    for path in sorted(root.glob("*.jsonl.gz")):
        for index, line in enumerate(gzip.decompress(path.read_bytes()).splitlines()):
            row = json.loads(line)
            print(f"{path.stem}/{index}", *(quoted(row[key]) for key in ("formal", "answer", "prompt")))

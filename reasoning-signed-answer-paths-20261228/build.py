"""Freeze exact response token paths for the #251 signed-verdict dev panel."""

import argparse
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PANEL = HERE.parent/"reasoning-signed-rendering-dev-20261228/data"
TOKENIZER_SHA = "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42"
LABELS = {"en": {"true": "true", "false": "false", "unknown": "unknown"},
          "uk": {"true": "істина", "false": "хиба", "unknown": "невідомо"}}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",",":"))+"\n").encode()


def token_sha(tokens):
    return sha(json_bytes(tokens))


def trie(candidates):
    nodes = [{"parent": None, "token": None}]
    edges = {}
    for label, surface, tokens, canonical in candidates:
        at = 0
        for token in tokens:
            if "label" in nodes[at]:
                raise ValueError("completed path is a prefix")
            key = at, token
            if key not in edges:
                edges[key] = len(nodes)
                nodes.append({"parent": at, "token": token})
            at = edges[key]
        if "label" in nodes[at] or any(parent == at for parent, _ in edges):
            raise ValueError("duplicate or prefix completion")
        nodes[at].update(label=label, canonical=canonical, surface=surface)
    return nodes


def paths(tokenizer, labels):
    candidates = []
    for label, word in labels.items():
        for form, prefix, ending in product((word, word.capitalize(), word.upper()), ("", " "), ("", ".")):
            surface = prefix + form + ending + "\n"
            tokens = tokenizer.encode(surface, add_special_tokens=False).ids
            if not tokens or tokenizer.decode(tokens, skip_special_tokens=False) != surface:
                raise ValueError("candidate changes after token round-trip")
            candidates.append((label, surface, tokens, surface == word+"\n"))
    return trie(candidates)


def load_panel():
    recorded = json.loads((PANEL/"MANIFEST.json").read_bytes())
    files = {}
    for name in ("dev-input.jsonl.gz", "dev-key.jsonl.gz"):
        raw = (PANEL/name).read_bytes()
        if sha(raw) != recorded["files"][name]:
            raise ValueError("panel hash changed")
        files[name] = [json.loads(line) for line in gzip.decompress(raw).splitlines()]
    return files, recorded["files"]


def build(tokenizer_path, out):
    from tokenizers import Tokenizer
    if sha(tokenizer_path.read_bytes()) != TOKENIZER_SHA:
        raise ValueError("unexpected tokenizer")
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    trees = {lang: paths(tokenizer, labels) for lang, labels in LABELS.items()}
    bundles, panel_hashes = load_panel()
    keys = {r["id"]: r for r in bundles["dev-key.jsonl.gz"]}
    rows = []
    for row in bundles["dev-input.jsonl.gz"]:
        prompt = row["prompt"] + "\n"
        tokens = tokenizer.encode(prompt, add_special_tokens=False).ids
        if tokenizer.decode(tokens, skip_special_tokens=False) != prompt:
            raise ValueError("prompt round-trip changed")
        rows.append({"id": row["id"], "language": keys[row["id"]]["language"],
                     "prompt_tokens": len(tokens), "prompt_token_sha256": token_sha(tokens)})
    out.mkdir(parents=True, exist_ok=True)
    stored = {"trees.json": json_bytes(trees),
              "prompts.jsonl.gz": gzip.compress(b"".join(map(json_bytes, rows)), mtime=0)}
    for name, metadata in stored.items():
        (out/name).write_bytes(metadata)
    result = {"tokenizer_sha256": TOKENIZER_SHA, "prompt_protocol": "raw prompt plus LF, separately encoded without specials",
              "completion_protocol": "exact separately encoded continuation token path including terminal LF",
              "files": {name: sha(raw) for name, raw in stored.items()}, "panel": panel_hashes,
              "prompt_rows": len(rows),
              "trees": {lang: {"edges": len(nodes)-1, "paths": sum("label" in n for n in nodes)}
                        for lang, nodes in trees.items()}}
    (out/"MANIFEST.json").write_text(json.dumps(result, indent=2, sort_keys=True)+"\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument("--out", type=Path, default=HERE/"data")
    a = p.parse_args()
    build(a.tokenizer, a.out)

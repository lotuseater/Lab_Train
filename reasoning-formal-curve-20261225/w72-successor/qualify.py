"""Check all successor views and emit the stream for the native B2 target check."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

from tokenizers import Tokenizer

from build import HERE, read

TOKENIZER_SHA = "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42"
NATIVE_LAB = "299fae2137dfb2a2caef19edbae0106c996fa9d4"


def quoted(text):
    if "\t" in text or "\r" in text:
        raise ValueError("unsupported fixture separator")
    return json.dumps(text, ensure_ascii=False).replace(r"\n", "\t")


def qualify(data, tokenizer_path):
    if hashlib.sha256(tokenizer_path.read_bytes()).hexdigest() != TOKENIZER_SHA:
        raise ValueError("unexpected tokenizer")
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    stats = {}
    for split in ("train", "train_pairs", "held_transfer"):
        counts = Counter()
        for row in read(data / f"{split}.jsonl.gz"):
            prompt = row["prompt"]
            encoding = tokenizer.encode(prompt, add_special_tokens=False)
            size = len(encoding.ids)
            counts.update(rows=1, fits_512=size <= 512)
            counts["max_raw_tokens"] = max(counts["max_raw_tokens"], size)
            byte_ends = [0]
            for char in prompt:
                byte_ends.append(byte_ends[-1] + len(char.encode()))
            offsets = [byte_ends[end] for _, end in encoding.offsets]
            print(split + "/" + row["world_id"], quoted(row["formal"]), quoted(row["answer"]),
                  quoted(prompt), row["question_end"], len(row["statement_ends"]),
                  *row["statement_ends"], *offsets)
        stats[split] = counts
    print(json.dumps(dict(native_lab=NATIVE_LAB, tokenizer_sha256=TOKENIZER_SHA, contexts=stats),
                     indent=2, sort_keys=True), file=sys.stderr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=HERE / "data")
    parser.add_argument("--tokenizer", type=Path, required=True)
    args = parser.parse_args()
    qualify(args.data, args.tokenizer)

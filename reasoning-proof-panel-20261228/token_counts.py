"""Measure raw Qwen token lengths without applying a chat template."""

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path

from score import read_rows


def main():
    from tokenizers import Tokenizer

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tokenizer", type=Path)
    parser.add_argument("--data", type=Path, default=Path("data"))
    args = parser.parse_args()
    tokenizer = Tokenizer.from_file(str(args.tokenizer))
    results = {
        "tokenizer_sha256": hashlib.sha256(args.tokenizer.read_bytes()).hexdigest(),
        "format": "Raw prompt; train also raw prompt plus LF plus raw response; no special tokens or chat template.",
        "counts": {},
    }
    keys = {row["id"]: row for row in read_rows(args.data / "held-key.jsonl.gz")}
    for bank in ("train", "held-input"):
        rows = read_rows(args.data / (bank + ".jsonl.gz"))
        counts = defaultdict(list)
        for start in range(0, len(rows), 512):
            batch = rows[start:start + 512]
            prompts = tokenizer.encode_batch([row["prompt"] for row in batch], add_special_tokens=False)
            combined = tokenizer.encode_batch([row["prompt"] + "\n" + row["response"] for row in batch],
                                              add_special_tokens=False) if bank == "train" else None
            for index, (row, prompt) in enumerate(zip(batch, prompts)):
                language = (row if bank == "train" else keys[row["id"]])["language"]
                counts[language, "prompt"].append(len(prompt.ids))
                if combined is not None:
                    counts[language, "prompt-and-response"].append(len(combined[index].ids))
        for (language, field), values in counts.items():
            values.sort()
            n = len(values)
            results["counts"][f"{bank}/{language}/{field}"] = {
                "rows": n,
                "min": values[0],
                "median": values[n // 2],
                "p95": values[(n * 95 + 99) // 100 - 1],
                "max": values[-1],
                "sum": sum(values),
                "over_512": sum(value > 512 for value in values),
                "over_1024": sum(value > 1024 for value in values),
            }
    print(json.dumps(results, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()

"""Check actual Qwen tokenizers without loading model weights."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import statistics

from tokenizers import Tokenizer

from audit import read


def audit(path):
    codec = Tokenizer.from_file(str(path))
    prompts, keys = read("held-input.jsonl"), read("held-key.jsonl")
    counts, answers = defaultdict(list), defaultdict(list)
    seen = set()
    transcript = hashlib.sha256()
    for row, key in zip(prompts, keys, strict=True):
        lang = key["lang"]
        text = row["prompt"]
        ids = codec.encode(text, add_special_tokens=False).ids
        assert codec.decode(ids, skip_special_tokens=False) == text
        assert tuple(ids) not in seen
        seen.add(tuple(ids))
        counts[lang].append(len(ids))
        answer = "\n" + key["answer"]
        target = codec.encode(answer, add_special_tokens=False).ids
        assert codec.decode(target, skip_special_tokens=False) == answer
        answers[lang].append(len(target))
        transcript.update((json.dumps(ids, separators=(",", ":")) + "\n").encode())
    for value in {n for row in keys for n in row["source_pair"]}:
        for literal in (str(value), str(-value)):
            ids = codec.encode(literal, add_special_tokens=False).ids
            assert codec.decode(ids, skip_special_tokens=False) == literal
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), roundtrip=len(seen),
                prompt_token_id_sha256=transcript.hexdigest(),
                by_language={lang: dict(rows=len(v), minimum=min(v), median=statistics.median(v),
                                        maximum=max(v), tokens_over_256=sum(n > 256 for n in v),
                                        max_newline_plus_answer=max(answers[lang])) for lang, v in counts.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("qwen2b", type=Path)
    parser.add_argument("qwen9b", type=Path)
    args = parser.parse_args()
    results = {label: audit(file) for label, file in (("2B", args.qwen2b), ("9B", args.qwen9b))}
    print(json.dumps(results, indent=2, sort_keys=True))

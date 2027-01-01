"""Cross-check episode metadata with a Native JSONL encoder and round-trip verifier."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess


def digest_tokens(tokens):
    return hashlib.sha256(json.dumps(tokens, separators=(",", ":")).encode("ascii")).hexdigest()


def check(bank, index, executable, tokenizer_dir):
    bank_rows = list(map(json.loads, gzip.decompress(bank.read_bytes()).splitlines()))
    entries = list(map(json.loads, index.read_bytes().splitlines()))
    by_id = {row["id"]: row for row in entries}
    if not (len(bank_rows) == 3200 and len(entries) == len(by_id) == 800):
        raise ValueError("unexpected bank or index size")
    expected = [i for i, row in enumerate(bank_rows) if row["topic"].startswith("memory-history-")]
    if expected != [row["ordinal"] for row in entries]:
        raise ValueError("index must cover all and only history rows in bank order")

    strings = []
    for e in entries:
        row = bank_rows[e["ordinal"]]
        p = row["prompt"].encode("utf-8")
        split = e["history_end_byte"]
        head, tail = p[:split].decode(), p[split:].decode()
        if not head.endswith("\n") or "\n" in tail or not tail:
            raise ValueError("not a last-line split")
        if (row["id"], row["group_id"], row["language"]) != (e["id"], e["group_id"], e["language"]):
            raise ValueError("bank identity mismatch")
        strings.extend((row["prompt"], head, tail, "\n" + row["response"]))
        strings.extend(re.findall(r"[0-9]+", row["response"]))
    encoded = subprocess.run([str(executable.resolve()), str(tokenizer_dir)],
                             input="".join(json.dumps({"prompt": s}) + "\n" for s in strings),
                             encoding="utf-8", capture_output=True, check=True)
    native = list(map(json.loads, encoded.stdout.splitlines()))
    if len(native) != 6 * len(entries):
        raise ValueError("unexpected Native record count")
    audit = Counter()
    position = {row["id"]: 6 * i for i, row in enumerate(entries)}
    for i, e in enumerate(entries):
        whole, history, query, answer, first, last = native[6 * i:6 * i + 6]
        donor = by_id[e["donor_id"]]
        j = position[donor["id"]]
        if (e["donor_ordinal"] != donor["ordinal"] or donor["donor_id"] != e["id"]
                or donor["language"] != e["language"] or donor["group_id"] != e["group_id"]
                or native[j + 2] != query or native[j + 3] == answer or native[j + 1] == history):
            raise ValueError("Native donor constraints failed")
        start, end = e["answer_token_span"]
        if (whole != history + query or len(history) != e["history_end_token"]
                or start != e["prompt_token_count"] or start != len(whole) or end != start + len(answer)
                or digest_tokens(query) != e["query_token_sha256"] or digest_tokens(answer) != e["answer_token_sha256"]):
            raise ValueError("Native token boundary or hash mismatch")
        counts = (first, last)
        different_fields = [k for k, count in enumerate(counts) if count != native[j + 4 + k]]
        mask = e["history_dependent_token_spans"]
        if not different_fields or [s["answer_field"] for s in mask] != different_fields:
            raise ValueError("incorrect changed fields")
        for s in mask:
            lo, hi = s["tokens"]
            if not start <= lo < hi <= end or answer[lo - start:hi - start] != counts[s["answer_field"]]:
                raise ValueError("mask disagrees with Native numeric tokenization")
            audit[e["language"]] += hi - lo
    print(json.dumps({"native_round_trips": len(native), "native_rows": len(entries),
                      "native_pairs": len(entries) // 2, "native_changed_answer_tokens": audit},
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("bank", "index", "native_encoder", "tokenizer_dir"):
        parser.add_argument(arg, type=Path)
    a = parser.parse_args()
    check(a.bank, a.index, a.native_encoder, a.tokenizer_dir)

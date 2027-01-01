"""Index the #439 history rows for token-exact split and donor interventions."""
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re

from tokenizers import Tokenizer

BANK_SHA = "38a892497bf70a3389e3f1cf59f1254f9484392a8adf679a3eaafa00a2abfcb8"
TOKENIZER_SHA = "fe000e3ed39ed12b8d2481d527d44f93c65d37e87645d2dcc80d1bf9d50d2927"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def blob(path, expected):
    data = path.read_bytes()
    if sha(data) != expected:
        raise ValueError(f"unexpected hash for {path}")
    return data


def token_digest(ids):
    return sha(json.dumps(ids, separators=(",", ":")).encode("ascii"))


def encode(tokenizer, text):
    seq = tokenizer.encode(text, add_special_tokens=False)
    if tokenizer.decode(seq.ids, skip_special_tokens=False) != text:
        raise ValueError("tokenizer round trip changed text")
    return seq


def answer_parts(answer, encoded):
    parts = []
    for index, match in enumerate(re.finditer(r"[0-9]+", answer)):
        spans = [(i, lo, hi) for i, (lo, hi) in enumerate(encoded.offsets)
                 if lo < match.end() and hi > match.start()]
        if (not spans or spans[0][1] != match.start() or spans[-1][2] != match.end()
                or any(hi != nxt_lo for (_, _, hi), (_, nxt_lo, _) in zip(spans, spans[1:]))):
            raise ValueError("number is not an exact token span")
        parts.append((index, match.group(), spans[0][0], spans[-1][0] + 1))
    if len(parts) != 2:
        raise ValueError("expected two requested counts")
    return parts


def build(bank, tokenizer):
    groups = defaultdict(list)
    ids = set()
    ordered = {}
    rows = list(map(json.loads, gzip.decompress(bank).splitlines()))
    for ordinal, row in enumerate(rows):
        uid = row["id"]
        if uid in ids:
            raise ValueError(f"duplicate input ID {uid}")
        ids.add(uid)
        if not row["topic"].startswith("memory-history-"):
            continue
        prompt, response = row["prompt"], row["response"]
        before_query, sep, query = prompt.rpartition("\n")
        history = before_query + sep
        answer = "\n" + response
        whole, head, tail, target = (encode(tokenizer, text) for text in (prompt, history, query, answer))
        if not history or not query or whole.ids != head.ids + tail.ids or len(whole.ids) + len(target.ids) > 384:
            raise ValueError(f"inexact history/query split for {uid}")
        item = {
            "id": uid, "ordinal": ordinal, "group_id": row["group_id"], "language": row["language"],
            "history_end_byte": len(history.encode("utf-8")), "history_end_token": len(head.ids),
            "prompt_token_count": len(whole.ids), "answer_token_span": [len(whole.ids), len(whole.ids) + len(target.ids)],
            "query_token_sha256": token_digest(tail.ids), "answer_token_sha256": token_digest(target.ids),
        }
        groups[row["group_id"]].append((item, history, tail.ids, target.ids, answer_parts(answer, target)))
        ordered[ordinal] = item
    if len(rows) != 3200 or len(ordered) != 800 or len(groups) != 400:
        raise ValueError("unexpected replay shape")

    changed = Counter()
    for pair in groups.values():
        if len(pair) != 2:
            raise ValueError("expected exactly one donor per row")
        for current, donor in (pair, pair[::-1]):
            item, history, query, answer, numbers = current
            other, donor_history, donor_query, donor_answer, donor_numbers = donor
            if item["language"] != other["language"] or history == donor_history or query != donor_query or answer == donor_answer:
                raise ValueError("invalid donor")
            mask = [{"answer_field": field, "tokens": [item["prompt_token_count"] + start,
                                                      item["prompt_token_count"] + end]}
                    for (field, value, start, end), (_, other_value, _, _) in zip(numbers, donor_numbers)
                    if value != other_value]
            if not mask:
                raise ValueError("donor changes no numeric target")
            item.update(donor_id=other["id"], donor_ordinal=other["ordinal"], history_dependent_token_spans=mask)
            changed[item["language"]] += sum(s["tokens"][1] - s["tokens"][0] for s in mask)
    return list(ordered.values()), changed


def main(args):
    tokenizer = Tokenizer.from_str(blob(args.tokenizer, TOKENIZER_SHA).decode("utf-8"))
    index, changed = build(blob(args.bank, BANK_SHA), tokenizer)
    args.output.write_bytes("".join(json.dumps(row, separators=(",", ":"), sort_keys=True) + "\n"
                                    for row in index).encode("utf-8"))
    print(json.dumps({"episodes": len(index), "pairs": len(index) // 2, "changed_answer_tokens": changed,
                      "index_sha256": sha(args.output.read_bytes())}, indent=2, sort_keys=True))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("bank", "tokenizer", "output"):
        cli.add_argument(arg, type=Path)
    main(cli.parse_args())

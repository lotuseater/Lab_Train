"""Check byte lineage, reconstruct gold from text, and verify episode spans on Native."""
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unicodedata

from tokenizers import Tokenizer

BASE_SHA = '38a892497bf70a3389e3f1cf59f1254f9484392a8adf679a3eaafa00a2abfcb8'
EXCLUDES_SHA = '5541f19a68eee79326dd15f7f082ea9de95c1bdc2194998054954a0365f7d404'
HELD_SHA = {
    '020481835c36f445ed4bbb134476437ac42198086969eb08890358a2d07323c1',
    '0b629f29dd5060f2e0f3a8d8fe3fef41ee2c2aff18b6afe9a8d611ad0c30cf85',
    'a4708897a05d45bcf2af07cae6db34dd66d2597f1d0d741b68facd1ccf8b0cb6',
    'e29c9687c7adca26b8ec055c4bca986bb821e7effc5ccf4979e204c83670cfa0',
    'c4ccba4f3a5b7cd4f2612b16a8b36043a82c6c22bb4be135298021d8139e6598',
    'b7e23b00be8b31585675f39e9dcc2d9005fb6463c85b46aa219fa073afd47360',
    '1b47fc43403ecbb5f1d632b3f3efbf1ded282dd1b1ce32bedb3042801a5c1291',
}
TOKENIZER_SHA = "fe000e3ed39ed12b8d2481d527d44f93c65d37e87645d2dcc80d1bf9d50d2927"
VECTOR = r"((?:[0-9]+, ){5}[0-9]+)"
LABELS = r"((?:[A-Z]{2}, ){5}[A-Z]{2})"
PATTERNS = {
    "en": {
        "bins": rf"Bin order: {LABELS}\.",
        "open": rf"Opening counts: {VECTOR}\.",
        "replace": rf"Replace the counts with: {VECTOR}\.",
        "add": rf"Add to the counts: {VECTOR}\.",
        "final": rf"Add the final arrivals: {VECTOR}\.",
        "restore": r"Restore all opening counts\.",
        "double": r"Double every count\.",
        "rotate": r"Shift counts one bin forward, wrapping last to first\.",
        "query": (rf"Final counts for {LABELS}, in order and comma-separated\?",
                  rf"List final counts for {LABELS}, in order, with commas\."),
    },
    "uk": {
        "bins": rf"Порядок контейнерів: {LABELS}\.",
        "open": rf"Початкові залишки: {VECTOR}\.",
        "replace": rf"Замініть залишки на: {VECTOR}\.",
        "add": rf"Додайте до залишків: {VECTOR}\.",
        "final": rf"Додайте останні надходження: {VECTOR}\.",
        "restore": r"Відновіть початкові залишки\.",
        "double": r"Подвойте всі залишки\.",
        "rotate": r"Зсуньте залишки на один контейнер уперед, останній — у перший\.",
        "query": (rf"Кінцеві залишки для {LABELS} у цьому порядку, через кому\?",
                  rf"Запишіть кінцеві залишки для {LABELS} у цьому порядку через кому\."),
    },
}


def require(test, message):
    if not test:
        raise ValueError(message)


def raw(path):
    data = path.read_bytes()
    return gzip.decompress(data) if path.suffix == ".gz" else data


def records(path):
    return list(map(json.loads, raw(path).splitlines()))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def token_hash(ids):
    return sha(json.dumps(ids, separators=(",", ":")).encode("ascii"))


def id_keys(row):
    return {row[key] for key in ("id", "group_id", "world_id") if row.get(key)}


def prompt_key(row):
    return " ".join(unicodedata.normalize("NFC", row["prompt"]).casefold().split())


def oracle(row):
    lang = row["language"]
    grammar = PATTERNS[lang]
    heading, bins, initial, first, second, arrivals, question = row["prompt"].splitlines()
    family = row["topic"].removeprefix("memory-history-revision-")
    match = lambda key, text: re.fullmatch(grammar[key], text)
    before = match("add", first) is not None
    delta_line, edit_line = (first, second) if before else (second, first)
    rule = match(family, edit_line)
    query = next((m for q in grammar["query"] if (m := re.fullmatch(q, question))), None)
    require(heading and rule and query, "unknown revision or query")
    labels = match("bins", bins)[1].split(", ")
    requested = query[1].split(", ")
    require(len(set(labels)) == 6 and set(labels) == set(requested), "query labels do not match ledger")
    numbers = lambda m: list(map(int, m[1].split(", ")))
    opening = numbers(match("open", initial))
    increments = numbers(match("add", delta_line))
    tail = numbers(match("final", arrivals))
    recorded = []
    for label in requested:
        slot = labels.index(label)
        original, advance = opening[slot], increments[slot]
        if family in {"replace", "restore"}:
            reference = numbers(rule)[slot] if family == "replace" else original
            value = reference if before else reference + advance
        elif family == "double":
            value = 2 * original + (2 if before else 1) * advance
        else:
            prior = (slot - 1) % 6
            value = opening[prior] + increments[prior if before else slot]
        recorded.append(value + tail[slot])
    require(row["response"] == ", ".join(map(str, recorded)), "independent oracle disagrees")
    return recorded


def main(args):
    require(sha(args.tokenizer.read_bytes()) == TOKENIZER_SHA, "tokenizer pin")
    require(sha(args.base.read_bytes()) == BASE_SHA and sha(args.excludes.read_bytes()) == EXCLUDES_SHA,
            "base or exclusion checksum mismatch")
    require(len(args.held) == len(HELD_SHA) and {sha(p.read_bytes()) for p in args.held} == HELD_SHA,
            "wrong held bank pins")
    tok = Tokenizer.from_file(str(args.tokenizer))
    bank, base = records(args.bank), records(args.base)
    held = [r for path in args.held for r in records(path)]
    blocked = set().union(*(id_keys(r) for r in held + records(args.excludes)))
    held_prompts = {prompt_key(r) for r in held if r.get("prompt")}
    old_history = [r for r in base if r["topic"].startswith("memory-history-")]
    old_ids, old_prompts = set().union(*(id_keys(r) for r in old_history)), {prompt_key(r) for r in old_history}
    require(len(bank) == len(base) == len({r["id"] for r in bank}) == len({prompt_key(r) for r in bank}) == 3200,
            "bank count, unique IDs or prompt count")
    groups = defaultdict(list)
    source_texts = []
    items = []
    for i, (row, original) in enumerate(zip(bank, base, strict=True)):
        require(not id_keys(row) & blocked and prompt_key(row) not in held_prompts, "held or exclusion collision")
        if not original["topic"].startswith("memory-history-"):
            require(row == original, "ordinary row changed")
            continue
        require(row["language"] == original["language"] and not id_keys(row) & old_ids
                and prompt_key(row) not in old_prompts, "new history lineage")
        counts = oracle(row)
        history, _, query = row["prompt"].rpartition("\n")
        fields = [str(c) for c in counts]
        source_texts.extend([row["prompt"], history + "\n", query, "\n" + row["response"], *fields])
        item = {"id": row["id"], "ordinal": i, "group_id": row["group_id"], "language": row["language"],
                "history_end_byte": len((history + "\n").encode())}
        groups[row["group_id"]].append((len(items), row))
        items.append(item)
    require(len(items) == 800 and len(groups) == 400, "episode counts")
    for pair in groups.values():
        require(len(pair) == 2, "missing donor")
        (i, left), (j, right) = pair
        a, b = left["prompt"].splitlines(), right["prompt"].splitlines()
        require(a[:3] == b[:3] and a[-2:] == b[-2:] and a[3:5] == b[3:5][::-1] and a[3] != b[3],
                "donor edits more than operation order")
        for own, other in [(i, j), (j, i)]:
            items[own].update(donor_id=items[other]["id"], donor_ordinal=items[other]["ordinal"])
    proc = subprocess.run([str(args.native.resolve()), str(args.tokenizer.parent)],
                          input="".join(json.dumps({"prompt": s}) + "\n" for s in source_texts),
                          text=True, capture_output=True, check=True)
    ids = list(map(json.loads, proc.stdout.splitlines()))
    require(len(ids) == len(source_texts) == 8000, "Native readback count")
    require(all(seq == tok.encode(s, add_special_tokens=False).ids for seq, s in zip(ids, source_texts, strict=True)),
            "Native and tokenizer-library IDs differ")
    by_id = {item["id"]: i for i, item in enumerate(items)}
    changed_fields, changed_positions, answer_totals = Counter(), Counter(), Counter()
    longest_by_language = Counter()
    for i, item in enumerate(items):
        start_at = i * 10
        whole, history, query, answer, *fields = ids[start_at:start_at + 10]
        donor_at = by_id[item["donor_id"]] * 10
        _, d_history, d_query, d_answer, *d_fields = ids[donor_at:donor_at + 10]
        require(whole == history + query and d_query == query and d_history != history and d_answer != answer,
                "Native split or donor error")
        require(len(whole) + len(answer) <= 384, "length cap")
        item.update(history_end_token=len(history), prompt_token_count=len(whole),
                    answer_token_span=[len(whole), len(whole) + len(answer)], query_token_sha256=token_hash(query),
                    answer_token_sha256=token_hash(answer))
        spans, positions = [], []
        at = 0
        for field, (own, other) in enumerate(zip(fields, d_fields, strict=True)):
            require(own != other and len(own) == len(other), "a queried field did not change or changed width")
            matches = [n for n in range(at, len(answer) - len(own) + 1) if answer[n:n + len(own)] == own]
            require(matches, "numeric field absent")
            start = matches[0]
            require(0 < start - at <= 2, "unexpected answer framing")
            at = start + len(own)
            spans.append({"answer_field": field, "tokens": [len(whole) + start, len(whole) + at]})
            positions.extend(len(whole) + start + k for k, (a, b) in enumerate(zip(own, other, strict=True)) if a != b)
        require(at == len(answer), "trailing answer tokens")
        item.update(history_dependent_token_spans=spans, donor_changed_token_positions=positions)
        lang = item["language"]
        changed_fields[lang] += sum(s["tokens"][1] - s["tokens"][0] for s in spans)
        changed_positions[lang] += len(positions)
        answer_totals[lang] += len(answer)
        longest_by_language[lang] = max(longest_by_language[lang], len(whole) + len(answer))
    args.index.write_text("".join(json.dumps(item, sort_keys=True, separators=(",", ":")) + "\n" for item in items))
    print(json.dumps({"rows": 3200, "history_pairs": 400, "native_roundtrips": len(ids), "checked_held_rows": len(held),
                      "exact_held_or_exclusion_overlap": 0, "unchanged_ordinary_rows": 2400,
                      "changed_field_tokens": changed_fields, "changed_token_positions": changed_positions,
                      "history_answer_tokens": answer_totals, "history_max_length": longest_by_language,
                      "index_sha256": sha(args.index.read_bytes())}, indent=2, sort_keys=True))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("base", "bank", "tokenizer", "native", "excludes", "index"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("held", type=Path, nargs="+")
    main(cli.parse_args())

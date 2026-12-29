"""Measure lexical overlap, prompt budgets and simple posterior shortcuts."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unicodedata

from jinja2 import Environment, StrictUndefined
from tokenizers import Tokenizer

from panel import HERE, LABELS, read, score

SOURCE_REV = "123d0c682d04c59856c7ea0a768a36bc21f40a06"
SOURCES = (
    "mixed-topic-27b/candidates/ce-pilot-20261228/selection.jsonl.gz",
    "mixed-topic-27b/replay-21topic-20261225/train.jsonl.gz",
    "reasoning-conditional-joint-20261228/data/train.jsonl.gz",
    "reasoning-conditional-joint-20261228/data/held-input.jsonl.gz",
    "reasoning-conditional-diagnostic-20261228/data/dev-input.jsonl.gz",
    "reasoning-conditional-surface-order-20261228/data/held-input.jsonl.gz",
    "reasoning-probability-coverage-20261228/data/train.jsonl.gz",
    "reasoning-probability-coverage-20261228/data/held-input.jsonl.gz",
    "reasoning-formal-curve-20261225/w72-chance-evidence/data/train.jsonl.gz",
    "reasoning-formal-curve-20261225/w72-chance-evidence/data/held-input.jsonl.gz",
)
WORD = re.compile(r"\w+")
WINDOW = 12


def words(text):
    return tuple(WORD.findall(unicodedata.normalize("NFC", text).casefold()))


def windows(tokens):
    return {tokens[i:i + WINDOW] for i in range(len(tokens) - WINDOW + 1)}


def run(token_path, chat_path):
    inputs = read(HERE / "data/held-input.jsonl.gz")
    keys = read(HERE / "data/held-key.jsonl.gz")
    ids = {r["id"] for r in inputs}
    groups = {r["world_id"] for r in keys}
    normalized = {words(r["prompt"]) for r in inputs}
    distinctive = set().union(*(windows(x) for x in normalized))
    sources = {}
    for path in SOURCES:
        raw = subprocess.check_output(["git", "show", f"{SOURCE_REV}:{path}"], cwd=HERE)
        counts = Counter()
        for row in map(json.loads, gzip.decompress(raw).splitlines()):
            counts.update(rows=1, id_hits=row.get("id") in ids,
                          group_hits=row.get("group_id") in groups)
            if isinstance(row.get("prompt"), str):
                text = words(row["prompt"])
                counts.update(text_rows=1, exact_prompt_hits=text in normalized,
                              window_hits=bool(distinctive & windows(text)))
        sources[path] = dict(counts, sha256=hashlib.sha256(raw).hexdigest())
    tokenizer = Tokenizer.from_file(str(token_path))
    chat = Environment(undefined=StrictUndefined).from_string(chat_path.read_text())
    text_by_id = {x["id"]: x["prompt"] for x in inputs}
    sizes, per_language = defaultdict(list), defaultdict(list)
    for row in keys:
        wrapped = chat.render(messages=[dict(role="user", content=text_by_id[row["id"]])],
                              enable_thinking=False, tools=None, add_generation_prompt=True)
        length = len(tokenizer.encode(wrapped, add_special_tokens=False).ids) + 64
        sizes[row["world_id"], row["language"], row["effect"]].append(length)
        per_language[row["language"]].append(length)
    shortcuts = defaultdict(list)
    for row in keys:
        pa, pb = row["priors"]
        rates = row["table"] if row["effect"] else [20 - x for x in row["table"]]
        off = (20 - pa) * rates[0] + pa * rates[2]
        on = (20 - pa) * rates[1] + pa * rates[3]
        marginal = Fraction(pb * on, pb * on + (20 - pb) * off)
        prior = Fraction(pb, 20)
        lang = row["language"]
        for name, probability in (("ignore_effect", prior), ("ignore_cause_observation", marginal)):
            text = f"{probability.numerator}/{probability.denominator}"
            shortcuts[name].append(dict(id=row["id"], answer=f"{text}\n{text}\n{LABELS[lang][2]}"))
    results = {}
    for name, predictions in shortcuts.items():
        data = score(keys, predictions)
        results[name] = dict(data["fields"]["all"], complete_pairs=data["pairs"]["complete"],
                             complete_worlds=data["worlds"]["complete"])
    return dict(source_revision=SOURCE_REV, sources=sources, lexical_window=WINDOW,
                template_sha256=hashlib.sha256(chat_path.read_bytes()).hexdigest(),
                tokenizer_sha256=hashlib.sha256(token_path.read_bytes()).hexdigest(),
                max_context={lang: max(v) for lang, v in per_language.items()}, reply_reserve=64,
                matched_pairs=sum(len(v) == 2 and len(set(v)) == 1 for v in sizes.values()),
                pairs=len(sizes), shortcuts=results)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--tokenizer", required=True, type=Path)
    cli.add_argument("--template", required=True, type=Path)
    args = cli.parse_args()
    print(json.dumps(run(args.tokenizer, args.template), sort_keys=True, indent=2))

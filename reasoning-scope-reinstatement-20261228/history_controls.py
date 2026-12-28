"""Matched held histories with older decisions before or after current text."""

import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import re

from build import HERE, read_facts, sql_oracle
from score import index, read
from text_controls import parent, recode, FORMER_UK, MATCHED_UK, PINNED, sha

OUT = HERE / "history-controls"
WIDTHS = (8, 32, 128)
OFFSET = 200


def shift(text, lang):
    slot = (
        r"(?m)^Issue (\d+)(?= gives)"
        if lang == "en"
        else r"(?m)^Випуск (\d+)(?= встановлює)"
    )
    prefix = "Issue " if lang == "en" else "Випуск "
    text = re.sub(slot, lambda m: prefix + str(int(m[1]) + OFFSET), text)
    query = (
        r"(?m)^At issue (\d+)(?=, consider)"
        if lang == "en"
        else r"(?m)^Станом на випуск (\d+)(?= розгляньте)"
    )
    prefix = "At issue " if lang == "en" else "Станом на випуск "
    return re.sub(query, lambda m: prefix + str(int(m[1]) + OFFSET), text)


def old_block(ids, lang, width, deny):
    for n in range(1, width + 1):
        for i, ident in enumerate(ids):
            notice = f"D{1000+2*n+i}"
            if lang == "en":
                yield f"Issue {n} gives {notice} for {ident}: {'leave out' if deny else 'keep in'}."
            else:
                yield f"Випуск {n} встановлює {notice} для {ident}: {MATCHED_UK if deny else 'залишити у списку'}."


def export(out, tokenizer_path, template_path):
    from jinja2 import Environment, StrictUndefined
    from tokenizers import Tokenizer
    from spans import TOKENIZER_SHA, TEMPLATE_SHA

    if (
        sha(tokenizer_path.read_bytes()) != TOKENIZER_SHA
        or sha(template_path.read_bytes()) != TEMPLATE_SHA
    ):
        raise ValueError("wrong tokenizer/template")
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    template = Environment(undefined=StrictUndefined).from_string(
        template_path.read_text()
    )
    sources, keys = parent()
    keys = index(keys)
    budget = defaultdict(Counter)
    exports = defaultdict(list)
    length_match = {}
    for row in sources:
        key = keys[row["id"]]
        if key["final"] != [True, False] or key["phase"] not in (1, 2):
            continue
        lang = key["language"]
        text = shift(row["prompt"], lang)
        if lang == "uk":
            text = text.replace(FORMER_UK, MATCHED_UK)
        _, _, _, ids = read_facts(recode(text, lang), "held", lang)
        lines = text.splitlines()
        conditions = [(0, "none", "none")]
        conditions.extend(
            (count, pos, policy)
            for count in WIDTHS
            for pos in ("before", "after")
            for policy in ("include", "exclude")
        )
        for count, pos, policy in conditions:
            block = list(old_block(ids, lang, count, policy == "exclude"))
            split = 4 if pos == "before" else len(lines) - 2
            prompt = "\n".join([*lines[:split], *block, *lines[split:]])
            gold = key["included"], key["total"], key["support"]
            if sql_oracle(recode(prompt, lang), "held", lang) != gold:
                raise ValueError("older block changed expected oracle")
            rendered = template.render(
                messages=[{"role": "user", "content": prompt}],
                add_generation_prompt=True,
                enable_thinking=False,
                tools=None,
            )
            n = len(tokenizer.encode(rendered, add_special_tokens=False).ids)
            scope = budget[f"{lang}/{count}"]
            scope.update(
                rows=1,
                fits_512=n + 64 <= 512,
                fits_2048=n + 64 <= 2048,
                fits_8192=n + 64 <= 8192,
            )
            scope["max_chat_with_reserve"] = max(n + 64, scope["max_chat_with_reserve"])
            cell = row["id"], count, pos
            reference = length_match.setdefault(cell, n)
            if n != reference:
                raise ValueError("include/exclude differ in token count")
            ident = f"{row['id']}-history-{count}-{pos}-{policy}"
            exports["input"].append({"id": ident, "prompt": prompt})
            exports["key"].append(
                {
                    **key,
                    "id": ident,
                    "parent": row["id"],
                    "history_per_id": count,
                    "placement": pos,
                    "policy": policy,
                    "chat_tokens": n,
                }
            )
    out.mkdir(exist_ok=True, parents=True)
    files = {}
    for name, rows in exports.items():
        payload = "".join(
            json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n" for row in rows
        )
        data = gzip.compress(payload.encode(), mtime=0)
        filename = f"{name}.jsonl.gz"
        (out / filename).write_bytes(data)
        files[filename] = sha(data)
    manifest = {
        "source": "Matched additions to public #268 held ledgers",
        "license": "CC0-1.0",
        "worlds": 12,
        "rows": len(exports["input"]),
        "files": files,
        "parent_files": PINNED,
        "tokenizer_sha256": TOKENIZER_SHA,
        "template_sha256": TEMPLATE_SHA,
        "reserve": 64,
        "context": budget,
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )


def score(keys, predictions):
    keys, outputs = index(keys), index(predictions)
    if keys.keys() != outputs.keys():
        raise ValueError("prediction inventory must match exactly")
    strata, twins, worlds = defaultdict(Counter), defaultdict(dict), defaultdict(list)
    for ident, k in keys.items():
        first = [
            line.strip()
            for line in outputs[ident]["answer"].splitlines()
            if line.strip()
        ]
        included, total, support = (first + [""] * 3)[:3]
        choices = (
            included in ("-", "—")
            if not k["included"]
            else included.upper().split() == k["included"]
        )
        amount = bool(re.fullmatch(r"[0-9]{1,8}", total)) and int(total) == k["total"]
        provenance = support.upper().split() == k["support"]
        older = any(len(code) > 3 for code in re.findall(r"\bD\d+\b", support.upper()))
        exact = choices and amount and provenance
        count, position, policy = k["history_per_id"], k["placement"], k["policy"]
        for bucket in (
            "all",
            f"count/{count}",
            f"{count}/{position}/{policy}",
            f"phase/{k['phase']}",
        ):
            strata[bucket].update(
                rows=1,
                selected=choices,
                total=amount,
                support=provenance,
                older_citation=older,
                complete=exact,
            )
        twins[k["parent"], count, position][policy] = exact
        worlds[k["group_id"]].append(exact)
    paired = defaultdict(Counter)
    baseline = defaultdict(Counter)
    for (parent, count, pos), cell in twins.items():
        if count:
            if set(cell) != {"include", "exclude"}:
                raise ValueError("missing policy twin")
            paired[f"{count}/{pos}"].update(pairs=1, both_correct=all(cell.values()))
            before = twins[parent, 0, "none"]["none"]
            for policy, after in cell.items():
                baseline[f"{count}/{pos}/{policy}"].update(
                    pairs=1,
                    both_correct=before and after,
                    lost=before and not after,
                    gained=after and not before,
                )
    if len(worlds) != 12 or any(len(values) != 52 for values in worlds.values()):
        raise ValueError("incomplete world")
    return {
        "rows": strata,
        "policy_pairs": paired,
        "baseline_pairs": baseline,
        "worlds": 12,
        "complete_worlds": sum(all(values) for values in worlds.values()),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build")
    build.add_argument("--tokenizer", type=Path, required=True)
    build.add_argument("--chat-template", type=Path, required=True)
    build.add_argument("--out", type=Path, default=OUT)
    evaluate = sub.add_parser("score")
    evaluate.add_argument("--predictions", type=Path, required=True)
    args = p.parse_args()
    if args.command == "build":
        export(args.out, args.tokenizer, args.chat_template)
    else:
        manifest = json.loads((OUT / "MANIFEST.json").read_text())
        for name, expected in manifest["files"].items():
            if sha((OUT / name).read_bytes()) != expected:
                raise ValueError("history export changed")
        report = score(read(OUT / "key.jsonl.gz"), read(args.predictions))
        print(json.dumps(report, indent=2, sort_keys=True))

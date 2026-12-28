"""Matched changes to query wording, keeping as-of evidence and operation fixed."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re

from build import HERE, QUERY, sql_oracle
from score import encode, grade, index, read

DATA = HERE / "data"
OUT = HERE / "paraphrases"
PINNED = {
    "held-input.jsonl.gz": "7bfe12a78da703a803a36b07dc8d3d93667125be8d9b9b6ad6cfe98802dd62f5",
    "held-key.jsonl.gz": "8e63301ec7a6fe5787bf7e5193e4d22214ea49c5fb1cff1a434f6484edea68e5",
}
WORDING = {
    (
        "en",
        "desk",
        "one",
    ): "The desk is working from bulletins through {cutoff}. What amount belongs on the line for {a}?",
    (
        "en",
        "desk",
        "sum",
    ): "The desk is working from bulletins through {cutoff}. What single figure covers both {a} and {b}?",
    (
        "en",
        "review",
        "one",
    ): "Set aside material published after bulletin {cutoff}. How much is recorded under {a} alone?",
    (
        "en",
        "review",
        "sum",
    ): "Set aside material published after bulletin {cutoff}. How much do {a} and {b} come to together?",
    (
        "uk",
        "desk",
        "one",
    ): "На стійці мають бюлетені лише до номера {cutoff} включно. Яку суму вписати в рядок для {a}?",
    (
        "uk",
        "desk",
        "sum",
    ): "На стійці мають бюлетені лише до номера {cutoff} включно. Якою однією сумою можна підсумувати виплати за {a} та {b}?",
    (
        "uk",
        "review",
        "one",
    ): "Відкладіть усе, що оприлюднили після бюлетеня {cutoff}. Скільки записано лише за {a}?",
    (
        "uk",
        "review",
        "sum",
    ): "Відкладіть усе, що оприлюднили після бюлетеня {cutoff}. Скільки разом виходить за {a} та {b}?",
}
FORMS = ("desk", "review")


def sha(payload):
    return hashlib.sha256(payload).hexdigest()


def frozen():
    for name, pin in PINNED.items():
        if sha((DATA / name).read_bytes()) != pin:
            raise ValueError("parent artifacts changed")
    return read(DATA / "held-input.jsonl.gz"), read(DATA / "held-key.jsonl.gz")


def build(out):
    inputs, keys = frozen()
    by_id = index(keys)
    exports = defaultdict(list)
    for row in inputs:
        key = by_id[row["id"]]
        lang, op = key["language"], key["operation"]
        prefix, question = row["prompt"].rsplit("\n", 1)
        cutoff, a, b = re.fullmatch(QUERY["held", lang], question).groups()
        for form in FORMS:
            wording = WORDING[lang, form, op].format(cutoff=cutoff, a=a, b=b)
            match = re.fullmatch(
                re.escape(WORDING[lang, form, op])
                .replace(r"\{cutoff\}", r"(\d+)")
                .replace(r"\{a\}", r"(R\d+)")
                .replace(r"\{b\}", r"(R\d+)"),
                wording,
            )
            parsed = match.groups()
            if parsed != ((cutoff, a) if b is None else (cutoff, a, b)):
                raise ValueError("paraphrase has different visible references")
            # Reparse the preserved ledger with the same independently checked query arguments.
            if sql_oracle(f"{prefix}\n{question}", "held", lang) != (
                key["state"],
                key["amount"],
                key["support"],
            ):
                raise ValueError("source key disagrees with visible ledger")
            ident = f"{row['id']}-{form}"
            exports["input"].append({"id": ident, "prompt": f"{prefix}\n{wording}"})
            exports["key"].append(
                {**key, "id": ident, "parent": row["id"], "form": form}
            )
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for name, rows in exports.items():
        filename = f"{name}.jsonl.gz"
        payload = "".join(
            json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows
        )
        data = gzip.compress(payload.encode(), mtime=0)
        (out / filename).write_bytes(data)
        files[filename] = sha(data)
    manifest = {
        "license": "CC0-1.0",
        "source": "Original operation paraphrases over #263 held ledgers",
        "parent_files": PINNED,
        "worlds": 18,
        "rows": len(exports["input"]),
        "files": files,
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, sort_keys=True, indent=2) + "\n"
    )


def score(keys, answers, baseline):
    _, original_keys = frozen()
    keys, predictions, original, base = (
        index(keys),
        index(answers),
        index(original_keys),
        index(baseline),
    )
    if keys.keys() != {f"{parent}-{form}" for parent in original for form in FORMS}:
        raise ValueError("paraphrase key inventory differs from frozen parent")
    if predictions.keys() != keys.keys() or base.keys() != original.keys():
        raise ValueError("complete original and paraphrase inventories required")
    metrics, cutoffs, op_pairs, worlds = (
        defaultdict(Counter),
        defaultdict(dict),
        defaultdict(dict),
        defaultdict(list),
    )
    for ident, key in keys.items():
        if ident != f"{key['parent']}-{key['form']}":
            raise ValueError("wrong parent or form binding")
        parent = original[key["parent"]]
        if any(
            key[field] != parent[field]
            for field in (
                "state",
                "amount",
                "support",
                "group_id",
                "language",
                "operation",
                "mode",
                "time",
            )
        ):
            raise ValueError("derived key differs from parent")
        before = all(grade(parent, base[key["parent"]]["answer"]))
        state, amount, support = grade(key, predictions[ident]["answer"])
        after = state and amount and support
        form, lang, op, time, mode = (
            key["form"],
            key["language"],
            key["operation"],
            key["time"],
            key["mode"],
        )
        for bucket in (
            "all",
            form,
            lang,
            op,
            key["state"],
            f"{form}/{op}",
            f"{form}/{key['state']}",
        ):
            metrics[bucket].update(
                rows=1,
                state=state,
                amount=amount,
                support=support,
                complete=after,
                both_correct=before and after,
                lost=before and not after,
                gained=after and not before,
            )
        group = key["group_id"]
        cutoffs[group, lang, form, mode, op][time] = after
        op_pairs[group, lang, form, mode, time][op] = (after, key["state"] == "known")
        worlds[group].append(before and after)
    paired = defaultdict(Counter)
    for (_, _, form, _, _), cell in cutoffs.items():
        if set(cell) != {"early", "late"}:
            raise ValueError("incomplete cutoff cell")
        paired[f"{form}/cutoff"].update(pairs=1, both_correct=all(cell.values()))
    for (_, _, form, _, _), cell in op_pairs.items():
        if set(cell) != {"one", "sum"} or cell["one"][1] != cell["sum"][1]:
            raise ValueError("incomplete operation cell")
        state = "known" if cell["one"][1] else "refusal"
        paired[f"{form}/operation/{state}"].update(
            pairs=1, both_correct=all(v[0] for v in cell.values())
        )
    if len(worlds) != 18 or any(len(v) != 48 for v in worlds.values()):
        raise ValueError("incomplete paraphrase world")
    return {
        "rows": metrics,
        "pairs": paired,
        "worlds": 18,
        "complete_original_and_paraphrased_worlds": sum(
            all(v) for v in worlds.values()
        ),
    }


def check_exports():
    manifest = json.loads((OUT / "MANIFEST.json").read_text())
    for name, expected in manifest["files"].items():
        if sha((OUT / name).read_bytes()) != expected:
            raise ValueError(f"derived artifact changed: {name}")


def audit(tokenizer_path, template_path):
    from jinja2 import Environment, StrictUndefined
    from tokenizers import Tokenizer
    from context_budget import TEMPLATE_SHA, TOKENIZER_SHA, checked

    check_exports()
    checked(tokenizer_path, TOKENIZER_SHA)
    template = Environment(undefined=StrictUndefined).from_string(
        checked(template_path, TEMPLATE_SHA).decode()
    )
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    keys = index(read(OUT / "key.jsonl.gz"))
    count = defaultdict(Counter)
    for row in read(OUT / "input.jsonl.gz"):
        key = keys[row["id"]]
        text = template.render(
            messages=[{"role": "user", "content": row["prompt"]}],
            add_generation_prompt=True,
            enable_thinking=False,
            tools=None,
        )
        n = len(tokenizer.encode(text, add_special_tokens=False).ids) + 64
        bucket = count[f"{key['language']}/{key['form']}"]
        bucket.update(rows=1, fits_at_512=n <= 512)
        bucket["max_with_reserve"] = max(n, bucket["max_with_reserve"])
    return {
        "by_language_form": count,
        "reserve_tokens": 64,
        "template_sha256": TEMPLATE_SHA,
        "tokenizer_sha256": TOKENIZER_SHA,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    make = sub.add_parser("build")
    make.add_argument("--out", type=Path, default=OUT)
    run = sub.add_parser("score")
    run.add_argument("--original", type=Path, required=True)
    run.add_argument("--paraphrased", type=Path, required=True)
    check = sub.add_parser("context")
    check.add_argument("--tokenizer", type=Path, required=True)
    check.add_argument("--chat-template", type=Path, required=True)
    args = p.parse_args()
    if args.command == "build":
        build(args.out)
    elif args.command == "score":
        check_exports()
        result = score(
            read(OUT / "key.jsonl.gz"), read(args.paraphrased), read(args.original)
        )
        print(json.dumps(result, sort_keys=True, indent=2))
    else:
        print(
            json.dumps(
                audit(args.tokenizer, args.chat_template), sort_keys=True, indent=2
            )
        )

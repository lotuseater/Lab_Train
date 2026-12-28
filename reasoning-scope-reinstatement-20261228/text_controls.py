"""Fixed-position matched text interventions for reinstatement queries."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re

from build import HERE, read_facts, sql_oracle
from score import index, read

DATA = HERE / "data"
OUT = HERE / "text-controls"
PINNED = {
    "held-input.jsonl.gz": "dcdc8b60ce9dd46fbdc4fdf0f2c08ed87c9c5665c5c3fc6b234f7ddc1e7ab125",
    "held-key.jsonl.gz": "a598da4e874bbab40a17df5ab722b2bef6015873d5065caf7cc3c5b45565f502",
}
ARMS = ("retained", "unrelated", "swapped")
FORMER_UK = "вилучити зі списку"
MATCHED_UK = "зняти зі списку"


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def parent():
    for name, pin in PINNED.items():
        if sha((DATA / name).read_bytes()) != pin:
            raise ValueError("frozen #268 file changed")
    return read(DATA / "held-input.jsonl.gz"), read(DATA / "held-key.jsonl.gz")


def token_sha(ids):
    return sha(json.dumps(ids, separators=(",", ":")).encode())


def recode(prompt, lang):
    return prompt.replace(MATCHED_UK, FORMER_UK) if lang == "uk" else prompt


def build(out, tokenizer_path, template_path):
    from jinja2 import Environment, StrictUndefined
    from tokenizers import Tokenizer
    from spans import TOKENIZER_SHA, TEMPLATE_SHA, offsets_for

    if (
        sha(tokenizer_path.read_bytes()) != TOKENIZER_SHA
        or sha(template_path.read_bytes()) != TEMPLATE_SHA
    ):
        raise ValueError("wrong tokenizer or chat template")
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    template = Environment(undefined=StrictUndefined).from_string(
        template_path.read_text()
    )

    def tokenize(prompt):
        text = template.render(
            messages=[{"role": "user", "content": prompt}],
            add_generation_prompt=True,
            enable_thinking=False,
            tools=None,
        )
        return text, tokenizer.encode(text, add_special_tokens=False)

    source, source_keys = parent()
    keys = index(source_keys)
    exports = defaultdict(list)
    budget = Counter()
    for row in source:
        key = keys[row["id"]]
        if key["phase"] == 0 or not key["final"][0]:
            continue
        lang = key["language"]
        prompt = row["prompt"]
        _, notices, cutoff, _ = read_facts(prompt, "held", lang)
        owner = key["reinstated_id"]
        available = sorted(n for n in notices if n[0] == owner and n[1] <= cutoff)
        stale, current = available[-2:]
        if stale[3] == current[3]:
            raise ValueError("expected opposing directives")
        text = prompt if lang == "en" else prompt.replace(FORMER_UK, MATCHED_UK)
        lines = text.splitlines()
        stale_line, current_line = stale[-1], current[-1]
        neutral = lines.copy()
        neutral[stale_line] = re.sub(rf"\b{stale[2]}\b", "D99", neutral[stale_line])
        neutral[stale_line] = re.sub(rf"\b{owner}\b", "V99", neutral[stale_line])
        moved = lines.copy()
        moved[stale_line], moved[current_line] = moved[current_line], moved[stale_line]
        baseline, encoded = tokenize(text)
        start = baseline.index(text)
        if baseline.count(text) != 1:
            raise ValueError("chat prompt not unique")
        starts = [start]
        for line in lines[:-1]:
            starts.append(starts[-1] + len(line) + 1)
        stale_span = offsets_for(
            encoded,
            baseline,
            starts[stale_line],
            starts[stale_line] + len(lines[stale_line]),
        )
        current_span = offsets_for(
            encoded,
            baseline,
            starts[current_line],
            starts[current_line] + len(lines[current_line]),
        )
        s, e = stale_span
        c, d = current_span
        if e - s != d - c:
            raise ValueError("opposing notices do not occupy equal token widths")
        for arm, changed in zip(ARMS, (lines, neutral, moved), strict=True):
            candidate = "\n".join(changed)
            chat, tokens = tokenize(candidate)
            expected = encoded.ids.copy()
            if arm == "unrelated":
                if (
                    len(tokens.ids) != len(expected)
                    or tokens.ids[:s] != expected[:s]
                    or tokens.ids[e:] != expected[e:]
                ):
                    raise ValueError(
                        "unrelated replacement changed token layout outside stale notice"
                    )
            elif arm == "swapped":
                expected[s:e], expected[c:d] = expected[c:d], expected[s:e]
                if tokens.ids != expected:
                    raise ValueError("notice swap changed token positions elsewhere")
            gold = key["included"], key["total"], key["support"]
            if sql_oracle(recode(candidate, lang), "held", lang) != gold:
                raise ValueError("intervention changed existing ground truth")
            arm_stale = {
                "retained": stale_span,
                "unrelated": None,
                "swapped": current_span,
            }[arm]
            arm_current = stale_span if arm == "swapped" else current_span
            budget[lang] = max(budget[lang], len(tokens.ids) + 64)
            ident = f"{row['id']}-{arm}"
            exports["input"].append({"id": ident, "prompt": candidate})
            exports["key"].append(
                {
                    **key,
                    "id": ident,
                    "parent": row["id"],
                    "arm": arm,
                    "stale_directive": stale[2],
                }
            )
            exports["positions"].append(
                {
                    "id": ident,
                    "rendered_sha256": sha(chat.encode()),
                    "input_ids_sha256": token_sha(tokens.ids),
                    "prompt_tokens": len(tokens.ids),
                    "stale": arm_stale,
                    "current": arm_current,
                    "unrelated_replacement": stale_span if arm == "unrelated" else None,
                }
            )
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for name, rows in exports.items():
        payload = "".join(
            json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows
        )
        zipped = gzip.compress(payload.encode(), mtime=0)
        filename = f"{name}.jsonl.gz"
        (out / filename).write_bytes(zipped)
        files[filename] = sha(zipped)
    manifest = {
        "license": "CC0-1.0",
        "source": "Matched interventions on original #268 held scope ledgers",
        "parent_files": PINNED,
        "worlds": 12,
        "rows": len(exports["input"]),
        "files": files,
        "tokenizer_sha256": TOKENIZER_SHA,
        "template_sha256": TEMPLATE_SHA,
        "range": "zero-based half-open token indices",
        "reserve": 64,
        "max_chat_plus_reserve": budget,
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )


def score(keys, predictions):
    keys, outputs = index(keys), index(predictions)
    if keys.keys() != outputs.keys():
        raise ValueError("provide one prediction per control")
    metrics, cells, worlds = defaultdict(Counter), defaultdict(dict), defaultdict(list)
    for ident, key in keys.items():
        lines = [x.strip() for x in outputs[ident]["answer"].splitlines() if x.strip()]
        ids, value, notices = (lines + [""] * 3)[:3]
        included = (
            ids in ("-", "—")
            if not key["included"]
            else ids.upper().split() == key["included"]
        )
        total = bool(re.fullmatch(r"[0-9]{1,8}", value)) and int(value) == key["total"]
        provenance = notices.upper().split() == key["support"]
        stale = key["stale_directive"] in notices.upper().split()
        right = included and total and provenance
        phase = "historical_exclusion" if key["phase"] == 1 else "late_reinstatement"
        arm = key["arm"]
        cell = cells[key["parent"]]
        if arm in cell:
            raise ValueError("duplicate control arm")
        cell[arm] = right
        worlds[key["group_id"]].append(right)
        for scope in (arm, f"{arm}/{phase}", f"{arm}/{key['language']}"):
            metrics[scope].update(
                rows=1,
                included=included,
                total=total,
                support=provenance,
                stale_citation=stale,
                complete=right,
            )
    pairs = defaultdict(Counter)
    for cell in cells.values():
        if set(cell) != set(ARMS):
            raise ValueError("incomplete control arms")
        a = cell["retained"]
        for arm in ARMS[1:]:
            b = cell[arm]
            pairs[arm].update(
                pairs=1, both_correct=a and b, lost=a and not b, gained=b and not a
            )
    if len(worlds) != 12 or any(len(value) != 24 for value in worlds.values()):
        raise ValueError("incomplete worlds")
    return {
        "rows": metrics,
        "pairs": pairs,
        "worlds": len(worlds),
        "complete_worlds": sum(all(rows) for rows in worlds.values()),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    export = sub.add_parser("build")
    export.add_argument("--out", type=Path, default=OUT)
    export.add_argument("--tokenizer", type=Path, required=True)
    export.add_argument("--chat-template", type=Path, required=True)
    evaluate = sub.add_parser("score")
    evaluate.add_argument("--predictions", type=Path, required=True)
    args = p.parse_args()
    if args.command == "build":
        build(args.out, args.tokenizer, args.chat_template)
    else:
        manifest = json.loads((OUT / "MANIFEST.json").read_text())
        for name, expected in manifest["files"].items():
            if sha((OUT / name).read_bytes()) != expected:
                raise ValueError("frozen control artifacts changed")
        print(
            json.dumps(
                score(read(OUT / "key.jsonl.gz"), read(args.predictions)),
                sort_keys=True,
                indent=2,
            )
        )

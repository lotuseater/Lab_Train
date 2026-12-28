"""Pin full prompt tokens and locate stale, future, current and unrelated directives."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path

from jinja2 import Environment, StrictUndefined
from tokenizers import Tokenizer

from build import HERE, read_facts
from score import index, read

TEMPLATE_SHA = "a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715"
TOKENIZER_SHA = "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42"
RESERVE = 64


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def offsets_for(encoding, text, start, end):
    # Tokenizer offsets use Python character indices. Strip any boundary-only space.
    hits = [i for i, (a, b) in enumerate(encoding.offsets) if a < end and b > start]
    if not hits or hits != list(range(hits[0], hits[-1] + 1)):
        raise ValueError("unmapped or noncontiguous notice span")
    lo = encoding.offsets[hits[0]][0]
    hi = encoding.offsets[hits[-1]][1]
    if lo > start or hi < end or text[lo:start].strip() or text[end:hi].strip():
        raise ValueError("notice shares tokens with another nonspace span")
    return [hits[0], hits[-1] + 1]


def export(out, tokenizer_path, template_path):
    if (
        digest(tokenizer_path.read_bytes()) != TOKENIZER_SHA
        or digest(template_path.read_bytes()) != TEMPLATE_SHA
    ):
        raise ValueError("wrong tokenizer or template")
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    template = Environment(undefined=StrictUndefined).from_string(
        template_path.read_text()
    )
    data = HERE / "data"
    manifest = json.loads((data / "MANIFEST.json").read_text())
    for name, pin in manifest["files"].items():
        if digest((data / name).read_bytes()) != pin["sha256"]:
            raise ValueError("fixture digest mismatch")
    keys = index(read(data / "held-key.jsonl.gz"))
    metrics = defaultdict(Counter)
    records = []
    for row in read(data / "held-input.jsonl.gz"):
        prompt = row["prompt"]
        key = keys[row["id"]]
        _, notices, cutoff, ids = read_facts(prompt, "held", key["language"])
        rendered = template.render(
            messages=[{"role": "user", "content": prompt}],
            add_generation_prompt=True,
            enable_thinking=False,
            tools=None,
        )
        origin = rendered.index(prompt)
        if rendered.count(prompt) != 1:
            raise ValueError("prompt not uniquely located in template")
        encoding = tokenizer.encode(rendered, add_special_tokens=False)
        spans = []
        lines = prompt.splitlines(keepends=True)
        starts = [origin]
        for line in lines[:-1]:
            starts.append(starts[-1] + len(line))
        for ident, issue, directive, _, line in notices:
            if ident not in ids:
                role = "unrelated"
            elif issue > cutoff:
                role = "future"
            elif directive in key["support"]:
                role = "current"
            else:
                role = "stale"
            start = starts[line]
            end = start + len(lines[line].rstrip("\n"))
            span = offsets_for(encoding, rendered, start, end)
            spans.append({"directive": directive, "role": role, "token_span": span})
        sorted_spans = sorted((r["token_span"] for r in spans))
        if any(
            left[1] > right[0] for left, right in zip(sorted_spans, sorted_spans[1:])
        ):
            raise ValueError("overlapping notice token spans")
        if {r["directive"] for r in spans if r["role"] == "current"} != set(
            key["support"]
        ):
            raise ValueError("span roles do not cover exact supporting notices")
        n = len(encoding.ids)
        report = metrics[key["language"]]
        report.update(rows=1, fits_512=n + RESERVE <= 512)
        report["max_chat_plus_reserve"] = max(
            report["max_chat_plus_reserve"], n + RESERVE
        )
        records.append(
            {
                "id": row["id"],
                "rendered_sha256": digest(rendered.encode()),
                "input_ids_sha256": digest(
                    json.dumps(encoding.ids, separators=(",", ":")).encode()
                ),
                "prompt_tokens": n,
                "spans": spans,
            }
        )
    out.mkdir(parents=True, exist_ok=True)
    payload = "".join(
        json.dumps(record, sort_keys=True) + "\n" for record in records
    ).encode()
    zipped = gzip.compress(payload, mtime=0)
    (out / "held-spans.jsonl.gz").write_bytes(zipped)
    report = {
        "tokenizer_sha256": TOKENIZER_SHA,
        "template_sha256": TEMPLATE_SHA,
        "reserve": RESERVE,
        "metrics": metrics,
        "held_input_sha256": manifest["files"]["held-input.jsonl.gz"]["sha256"],
        "held_key_sha256": manifest["files"]["held-key.jsonl.gz"]["sha256"],
        "spans_sha256": digest(zipped),
        "range": "zero-based half-open token indices",
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(report, sort_keys=True, indent=2) + "\n"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument("--chat-template", type=Path, required=True)
    p.add_argument("--out", type=Path, default=HERE / "spans")
    args = p.parse_args()
    export(args.out, args.tokenizer, args.chat_template)

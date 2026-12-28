"""Count the held prompts under a pinned Qwen chat template with an answer reserve."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random

from jinja2 import Environment, StrictUndefined
from tokenizers import Tokenizer

from build import HERE, SEED, frozen_rows
from score import index, read

TEMPLATE_REV = "c202236235762e1c871ad0ccb60c8ee5ba337b9a"
TEMPLATE_SHA = "a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715"
TOKENIZER_SHA = "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42"


def checked(path, digest):
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != digest:
        raise ValueError(f"input digest mismatch: {path}")
    return content


def measure(tokenizer_path, template_path):
    checked(tokenizer_path, TOKENIZER_SHA)
    source = checked(template_path, TEMPLATE_SHA).decode()
    template = Environment(undefined=StrictUndefined).from_string(source)
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    manifest = json.loads((HERE / "data" / "MANIFEST.json").read_text())
    held_path = HERE / "data" / "held-input.jsonl.gz"
    checked(held_path, manifest["files"][held_path.name]["sha256"])
    held = index(read(held_path))
    rng = random.Random(SEED)
    for _ in frozen_rows("train", rng):
        pass
    result = {
        "template_revision": TEMPLATE_REV,
        "template_sha256": TEMPLATE_SHA,
        "tokenizer_sha256": TOKENIZER_SHA,
        "template": "single user, assistant prefix, thinking disabled",
        "reserve_tokens": 64,
        "language": {"en": Counter(), "uk": Counter()},
    }
    for row, key, worked in frozen_rows("held", rng):
        if held.pop(row["id"]) != row:
            raise ValueError("held prompt disagrees with deterministic generator")
        text = template.render(
            messages=[{"role": "user", "content": row["prompt"]}],
            add_generation_prompt=True,
            enable_thinking=False,
            tools=None,
        )
        prompt_tokens = len(tokenizer.encode(text, add_special_tokens=False).ids)
        answer_tokens = len(tokenizer.encode(worked, add_special_tokens=False).ids)
        lang = result["language"][key["language"]]
        lang.update(
            rows=1,
            fits_at_512=prompt_tokens + 64 <= 512,
            fits_at_576=prompt_tokens + 64 <= 576,
        )
        lang["max_chat_prompt"] = max(lang["max_chat_prompt"], prompt_tokens)
        lang["max_worked_answer"] = max(lang["max_worked_answer"], answer_tokens)
        lang["max_chat_plus_reserve"] = max(
            lang["max_chat_plus_reserve"], prompt_tokens + 64
        )
        if answer_tokens >= 64:
            raise ValueError("answer reserve must also accommodate the stop token")
    if held:
        raise ValueError("unscanned held rows")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument("--chat-template", type=Path, required=True)
    args = p.parse_args()
    print(
        json.dumps(
            measure(args.tokenizer, args.chat_template), indent=2, sort_keys=True
        )
    )

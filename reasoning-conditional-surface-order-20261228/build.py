"""Held bilingual test for the distinction between textual and logical order."""

import argparse
from collections import Counter
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
import random
import re

HERE = Path(__file__).resolve().parent
SEED = 80388127
N_WORLDS = 48
FORMS = ("if", "whenever", "only_if")
LABELS = {
    "en": ("false", "true", "unknown"),
    "uk": ("хиба", "істина", "невідомо"),
}
HEAD = {
    "en": "The note describes one label card. Each window shows either 2 or 7.",
    "uk": "У нотатці йдеться про одну картку. У кожному віконці стоїть 2 або 7.",
}
RULE = {
    "en": (
        "If window {a} shows {s}, window {b} shows {t}.",
        "Window {b} shows {t} whenever window {a} shows {s}.",
        "Window {a} shows {s} only if window {b} shows {t}.",
    ),
    "uk": (
        "Якщо у віконці {a} стоїть {s}, то у віконці {b} стоїть {t}.",
        "У віконці {b} стоїть {t} щоразу, коли у віконці {a} стоїть {s}.",
        "У віконці {a} стоїть {s} лише за умови, що у віконці {b} стоїть {t}.",
    ),
}
FACT = {
    "en": "The recorded reading in window {a} is {s}.",
    "uk": "У віконці {a} зафіксовано число {s}.",
}
QUERY = {
    "en": "Does window {b} show {t}? Answer true, false or unknown.",
    "uk": "Чи стоїть у віконці {b} число {t}? Відповідайте «істина», «хиба» або «невідомо».",
}
BITS = (2, 7)
FIELDS = {
    "a": "[RUV][CGM][0-9]{2}",
    "b": "[RUV][CGM][0-9]{2}",
    "s": "[27]",
    "t": "[27]",
}


def other(value):
    return 9 - value


def read_fields(template, text):
    pattern = re.sub(
        r"\\\{([abst])\\\}",
        lambda m: f"(?P<{m[1]}>{FIELDS[m[1]]})",
        re.escape(template),
    )
    match = re.fullmatch(pattern, text)
    return match.groupdict() if match else None


def solve_visible(prompt, language, position_only=False):
    header, *body, question = prompt.splitlines()
    if header != HEAD[language]:
        raise ValueError("unexpected card context")
    facts, conditions = [], []
    for line in body:
        fact = read_fields(FACT[language], line)
        if fact:
            facts.append((fact["a"], int(fact["s"])))
            continue
        for template in RULE[language]:
            rule = read_fields(template, line)
            if rule:
                a = rule["a"], int(rule["s"])
                b = rule["b"], int(rule["t"])
                if position_only and template == RULE[language][1]:
                    a, b = b, a
                conditions.append((a, b))
                break
        else:
            raise ValueError("unrecognized rule")
    if len(conditions) != 1 or len(facts) != 1:
        raise ValueError("expected a rule and one observation")
    q = read_fields(QUERY[language], question)
    (a, s), (b, t) = conditions[0]
    seen, value = facts[0]
    possibilities = set()
    for av, bv in product(BITS, repeat=2):
        state = {a: av, b: bv}
        if state[seen] == value and (av != s or bv == t):
            possibilities.add(state[q["b"]] == int(q["t"]))
    return {frozenset({False}): 0, frozenset({True}): 1, frozenset({False, True}): 2}[
        frozenset(possibilities)
    ]


def rows():
    rng = random.Random(SEED)
    pool = [f"{x}{y}{n:02}" for x in "RUV" for y in "CGM" for n in range(12, 90)]
    for world in range(N_WORLDS):
        a, b = rng.sample(pool, 2)
        s, t = rng.choices(BITS, k=2)
        beginning = rng.randrange(2)
        ident = hashlib.sha256(
            f"surface-order-world/{SEED}/{world}".encode()
        ).hexdigest()
        for lang, reverse, flip, negative, form in product(
            LABELS, range(2), range(2), range(2), range(3)
        ):
            pre, post = ((b, t), (a, s)) if reverse else ((a, s), (b, t))
            prediction = RULE[lang][form].format(
                a=pre[0], s=pre[1], b=post[0], t=post[1]
            )
            fact = FACT[lang].format(a=a, s=other(s) if flip else s)
            body = (prediction, fact) if beginning else (fact, prediction)
            query = QUERY[lang].format(b=b, t=other(t) if negative else t)
            prompt = "\n".join((HEAD[lang], *body, query))
            verdict = 2 if flip != reverse else int(reverse == negative)
            if solve_visible(prompt, lang) != verdict:
                raise ValueError("case analysis disagrees with enumeration")
            guess = solve_visible(prompt, lang, position_only=True)
            row_id = hashlib.sha256(
                ("surface-order-row/" + prompt).encode()
            ).hexdigest()
            yield {"id": row_id, "prompt": prompt}, {
                "id": row_id,
                "world_id": ident,
                "language": lang,
                "direction": reverse,
                "observation": flip,
                "query_polarity": negative,
                "form": FORMS[form],
                "verdict": LABELS["en"][verdict],
                "answer": LABELS[lang][verdict],
                "position_only": LABELS[lang][guess],
            }


def build(out):
    data = sorted(rows(), key=lambda pair: pair[0]["id"])
    if len({row["id"] for row, _ in data}) != len(data):
        raise ValueError("duplicate prompts")
    out.mkdir(parents=True, exist_ok=True)
    manifest = {
        "license": "CC0-1.0",
        "source": "Original bilingual label-card prompts",
        "seed": SEED,
        "worlds": N_WORLDS,
        "files": {},
        "labels": Counter(key["verdict"] for _, key in data),
    }
    for slot, filename in enumerate(("held-input.jsonl.gz", "held-key.jsonl.gz")):
        raw = "".join(
            json.dumps(pair[slot], ensure_ascii=False, sort_keys=True) + "\n"
            for pair in data
        ).encode()
        payload = gzip.compress(raw, mtime=0)
        (out / filename).write_bytes(payload)
        manifest["files"][filename] = {
            "rows": len(data),
            "sha256": hashlib.sha256(payload).hexdigest(),
        }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, sort_keys=True, indent=2) + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=HERE / "data", type=Path)
    build(parser.parse_args().out)

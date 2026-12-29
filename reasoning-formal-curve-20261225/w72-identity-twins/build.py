"""Build held identity contrasts over frozen w72-alias background worlds."""

import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import random
import re

from tokenizers import Tokenizer

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "w72-alias" / "alias-held-control.jsonl.gz"
TOKENIZER_SHA = "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42"
SEED = 9304
NAMES = (
    "Alba",
    "Anouk",
    "Bran",
    "Cato",
    "Cora",
    "Dara",
    "Etta",
    "Faye",
    "Gita",
    "Hale",
    "Imani",
    "Jada",
    "Kato",
    "Leda",
    "Mara",
    "Niko",
    "Oren",
    "Pia",
    "Rhea",
    "Suri",
    "Tova",
    "Vega",
    "Xara",
    "Yara",
    "Ziva",
)
TRAITS = ("punctual", "observant", "diligent", "orderly", "attentive", "frugal")
ROLES = ("baker", "librarian", "gardener", "printer", "carpenter", "clerk")
ARMS = ("same_name_alias", "distinct_person", "qualified_role", "unresolved_role")
MENTIONS = (
    (
        "{name}",
        "The person called {name}",
        "The worker called {name}",
        "The one called {name}",
        "The person listed as {name}",
        "The worker who goes by {name}",
        "The person who goes by {name}",
        "The one known by the name {name}",
    ),
    (
        "The {shift}-shift {role}",
        "The {role} on the {shift} shift",
        "The {role} listed for the {shift} shift",
        "The {role} who is on the {shift} shift",
        "The person listed as the {shift}-shift {role}",
        "The person who works as the {role} on the {shift} shift",
    ),
    (
        "One {role}",
        "One of the {role}s",
        "One of the two {role}s",
        "One of the {role}s on the roster",
        "One of the two {role}s on the roster",
        "One of the people listed as {role}s on the roster",
    ),
)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        yield from map(json.loads, f)


def front(row):
    prompt = row["prompt"].encode()
    cutoff = row["statement_ends"][-1]
    if (
        prompt[cutoff : cutoff + 1] != b"\n"
        or prompt[row["question_end"] :] != b"\nAnswer:"
    ):
        raise ValueError("misaligned original premise")
    return prompt[:cutoff].decode()


def roster(a, b, names, roles, order):
    return "\n".join(
        f"{p} goes by {name} and is the {shift}-shift {role}."
        for p, name, (shift, role) in (
            [a, names[0], roles[0]],
            [b, names[1], roles[1]],
        )[::order]
    )


def select_prompts(tokenizer, body, question, suffix, rosters, variables):
    streams = []
    for i, forms in enumerate((MENTIONS[0], MENTIONS[0], MENTIONS[1], MENTIONS[2])):
        prefix = f"{rosters[i]}\n{body}\n"
        choices = [template.format(**variables) for template in forms]
        prompts = [
            f"{prefix}{choice}{suffix}\n{question}\nAnswer:" for choice in choices
        ]
        encoded = tokenizer.encode_batch(prompts, add_special_tokens=False)
        streams.append(
            {
                (j, len(entry.ids)): (choices[j], prompt, len(prefix.encode()))
                for j, (entry, prompt) in enumerate(zip(encoded, prompts, strict=True))
            }
        )
    lengths = [{n for _, n in x} for x in streams]
    common = set.intersection(*lengths)
    if not common:
        raise ValueError(f"no exact token-length match: {lengths}")
    # Alias twins must also share the exact probe noun phrase, not merely length.
    candidate = sorted(set(streams[0]) & set(streams[1]), key=lambda k: (k[1], k[0]))
    legal = [k for k in candidate if k[1] in common]
    if not legal:
        raise ValueError("no exact token-length match with fixed name surface")
    key = legal[0]
    n = key[1]
    return n, [
        streams[0][key],
        streams[1][key],
        *(next(v for (_, m), v in stream.items() if m == n) for stream in streams[2:]),
    ]


def assemble(row, n, subject_index, tokenizer, rng):
    body = front(row)
    canon = row["question"][1]["who"]
    seen = {
        fields[key]
        for _, fields in row["statements"]
        for key in ("who", "other")
        if key in fields
    }
    if canon not in seen:
        raise ValueError("canonical question person absent from background")
    occupied = set(re.findall(r"\w+", body.casefold()))
    fresh = [name for name in NAMES if name.casefold() not in occupied]
    other = sorted(seen - {canon})
    alias, extra, reserve = rng.sample(fresh, 3)
    second = other[0] if other else reserve
    role = rng.choice([r for r in ROLES if r not in occupied])
    targets = (canon, second)
    # The author and roster order are balanced independent of the gold ref.
    shifts = ("early", "late") if n % 2 else ("late", "early")
    role_side = subject_index // 2 % 2
    roles = tuple((s, role) for s in shifts)
    first = roster(canon, second, (alias, extra), roles, 1 if n // 4 % 2 else -1)
    flipped = roster(canon, second, (extra, alias), roles, 1 if n // 4 % 2 else -1)
    old_formal = row["formal"].rsplit(" => ", 1)[0].rsplit("; ", 1)[0]
    if row["subject"] == "logic":
        trait = rng.choice([t for t in TRAITS if t not in occupied])
        positive = subject_index % 2 == 0
        fact = "r_fact" if positive else "r_not"
        suffix = f" is {'not ' if not positive else ''}{trait}."
        question = f"Is {canon} {trait}? Answer true, false, or unknown."
        formal_question = f"q_logic({canon}, {trait})"
        ground = [f"{fact}({name}, {trait})" for name in targets]
        answers = ["true" if positive else "false", "unknown"]
    elif row["subject"] == "counts":
        addition = rng.randrange(2, 8)
        item = row["question"][1]["items"]
        suffix = f" finds {addition} more {item}."
        question = f"How many {item} does {canon} have now? Give a whole number, or unknown if the number cannot be determined."
        formal_question = f"q_count({canon}, {item})"
        ground = [f"c_find({name}, {addition})" for name in targets]
        answers = [str(int(row["answer"]) + addition), row["answer"]]
    else:
        raise ValueError("unimplemented subject")
    alternatives = [
        {
            "formal": f"{old_formal}; {fact}; {formal_question} => {answer}",
            "answer": answer,
            "entity_id": f"E{i}",
        }
        for i, (fact, answer) in enumerate(zip(ground, answers, strict=True))
    ]
    length, prompts = select_prompts(
        tokenizer,
        body,
        question,
        suffix,
        [first, flipped, first, first],
        {"name": alias, "role": role, "shift": shifts[role_side]},
    )
    world = f"w72-id-{n:04d}"
    for (arm, (surface, prompt, start)), i in zip(
        zip(ARMS, prompts, strict=True), (0, 1, role_side, None), strict=True
    ):
        ident = hashlib.sha256(("identity-twins/" + prompt).encode()).hexdigest()
        options = alternatives if i is None else [alternatives[i]]
        answer = "unknown" if i is None else answers[i]
        entity = None if i is None else f"E{i}"
        yield {"id": ident, "prompt": prompt}, {
            "id": ident,
            "world_id": world,
            "source_index": row["index"],
            "source_seed": row["seed"],
            "source_split": row["wording"]["from_split"],
            "subject": row["subject"],
            "arm": arm,
            "answer": answer,
            "prompt_tokens": length,
            "entities": {"E0": canon, "E1": second},
            "mention_entity": [
                {
                    "mention_id": "focal",
                    "text": surface,
                    "start_byte": start,
                    "end_byte": start + len(surface.encode()),
                    "entity_id": entity,
                    "candidate_ids": [x["entity_id"] for x in options],
                }
            ],
            "possible_records": options,
        }


def build(tokenizer_path, out):
    if sha(tokenizer_path) != TOKENIZER_SHA:
        raise ValueError("expected the pinned Qwen3.5-9B tokenizer")
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    rng = random.Random(SEED)
    records = []
    counts = Counter()
    maximum = 0
    for n, row in enumerate(rows(PARENT)):
        quartet = list(assemble(row, n, counts[row["subject"]], tokenizer, rng))
        maximum = max(maximum, max(k["prompt_tokens"] for _, k in quartet))
        counts[row["subject"]] += 1
        records.extend(quartet)
    if len(records) != 2052 or len({a["id"] for a, _ in records}) != len(records):
        raise ValueError("incomplete or duplicate held quartet")
    out.mkdir(parents=True, exist_ok=True)
    ordered = sorted(records, key=lambda pair: pair[0]["id"])
    files = {}
    for i, name in enumerate(("held-input.jsonl.gz", "held-key.jsonl.gz")):
        blob = gzip.compress(
            "".join(
                json.dumps(r[i], sort_keys=True, ensure_ascii=False) + "\n"
                for r in ordered
            ).encode(),
            mtime=0,
        )
        (out / name).write_bytes(blob)
        files[name] = {"rows": len(ordered), "sha256": sha(out / name)}
    manifest = {
        "source": "CC0-1.0 w72-alias held controls with original English roster and binding probes",
        "source_path": str(PARENT.relative_to(HERE.parent)),
        "source_sha256": sha(PARENT),
        "seed": SEED,
        "license": "CC0-1.0",
        "split": "held_only",
        "worlds": sum(counts.values()),
        "worlds_by_subject": counts,
        "max_raw_prompt_tokens": maximum,
        "tokenizer_sha256": TOKENIZER_SHA,
        "equal_token_length_quartets": sum(counts.values()),
        "mention_entity_schema": {
            "span": "UTF-8 bytes, zero-based, end-exclusive",
            "scope": "focal probe subject only; both roster entities retained",
            "unresolved": "entity_id null, candidate_ids gives finite possibilities",
        },
        "files": files,
    }
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--tokenizer", type=Path, required=True)
    cli.add_argument("--out", type=Path, default=HERE / "data")
    args = cli.parse_args()
    build(args.tokenizer, args.out)

"""Build matched retry replay arms from the frozen dated-arithmetic training rows."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import random
import unicodedata

from tokenizers import Tokenizer

HERE = Path(__file__).resolve().parent
TRAIN = HERE.parent / "data/train.jsonl.gz"
TRAIN_SHA = "9a095c5c80606749b960d5202a919ed8f7cd22f5d46c06ff97ed76926c2511b7"
HELD_PINS = {
    "held-input.jsonl.gz": "375dcf80a8c07e9537ee8a4b86ca0992835355959c63a7b738b9f53cf1264c98",
    "held-key.jsonl.gz": "bfedf3c9bedcc9a8c6538606f2694e687ad79d5b64c867eb9b55e7b72fd9f3a7",
}
TOKENIZER_SHA = "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42"
CAP = 1024
ANSWER_CAP = 512
ARMS = {"p00": ("control", 0), "stale-p20": ("stale", 2), "stale-p50": ("stale", 5),
        "order-p20": ("order", 2), "order-p50": ("order", 5)}
TEXT = {
    "en": ("You may show brief checks first. In trial lines, write X with two decimal digits and use P, Q, T, V for successive results.", "Trial", "Check", "Retry", "Use", "First step"),
    "uk": ("Спочатку можна записати короткі перевірки. У пробних рядках запишіть X двома десятковими цифрами, а проміжні результати позначте P, Q, T, V.", "Спроба", "Перевірка", "Виправлення", "Беріть", "Перший крок"),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        yield from map(json.loads, f)


def write(path, rows):
    with path.open("wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as stream:
        for row in rows:
            stream.write((json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n").encode())
    return dict(rows=len(rows), sha256=sha(path))


def token_count(tokenizer, text):
    return len(tokenizer.encode(unicodedata.normalize("NFC", text), add_special_tokens=False).ids)


def variants(row, tokenize):
    prefix, trial, check, retry, use, first = TEXT[row["language"]]
    current = next(s for s in row["worked"] if s["id"] == "X")
    old = next(s for s in row["statements"] if s["field"] == "X" and s["id"] in {"Q1", "LOG1"})
    if old["value"] == current["value"] or old["id"] in row["evidence"]:
        return None
    if not any(s["supersedes"] == old["id"] for s in row["changes"]):
        return None
    current_copy = f"X = {current['value']:02d} [{current['support'][0]}]"
    stale_copy = f"X = {old['value']:02d} [{old['id']}]"
    first_eq = row["equations"][0]
    # Reuse a dependency from a later operation without introducing a
    # numerically invalid equation or extra number digits.
    symbols = {f"S{index}": name for index, name in enumerate("PQTV", 1)}
    steps = [s for s in row["worked"] if s["kind"] == "derived" and "inputs" in s]
    def symbolic(step):
        a, b = (symbols.get(n, n) for n in step["inputs"])
        return f"{symbols[step['id']]} = {a} {step['operator']} {b}"
    first_symbolic = symbolic(steps[0])

    def answer(attempt_value, value_marker, attempt_step, step_marker):
        return "\n".join((
            f"{trial}: {attempt_value}.", f"{value_marker}.", f"{use}: {current_copy}.",
            f"{trial}: {attempt_step}.", f"{step_marker}.", f"{first}: {first_eq}.", row["response"],
        ))

    prompt = row["prompt"] + "\n" + prefix
    control = answer(current_copy, check, first_symbolic, check)
    stale = answer(stale_copy, retry, first_symbolic, check)
    prompt_size = tokenize(prompt)
    answer_size = tokenize("\n" + control)
    if prompt_size + answer_size > CAP or answer_size > ANSWER_CAP:
        return None
    if tokenize("\n" + stale) != answer_size:
        return None
    for index, step in enumerate(steps[1:], 2):
        order = answer(current_copy, check, symbolic(step), retry)
        if tokenize("\n" + order) == answer_size:
            return dict(prompt=prompt, response=dict(control=control, stale=stale, order=order),
                        stage_c_prompt_tokens=prompt_size, stage_c_answer_tokens=answer_size,
                        stale_id=old["id"], current_ids=current["support"], later_step=index)
    return None


def build(tokenizer_path, output):
    if sha(tokenizer_path) != TOKENIZER_SHA or sha(TRAIN) != TRAIN_SHA:
        raise ValueError("unexpected tokenizer or #330 training payload")
    for name, pin in HELD_PINS.items():
        if sha(HERE.parent / "data" / name) != pin:
            raise ValueError("unexpected #330 held payload")
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    def count(text):
        return token_count(tokenizer, text)
    training = defaultdict(list)
    for row in read(TRAIN):
        if row["arm"] == "base" and row["mode"] != "stable":
            training[row["world_id"]].append(row)
    held_worlds = {row["world_id"] for row in read(HERE.parent / "data/held-key.jsonl.gz")}
    if held_worlds & training.keys():
        raise ValueError("held world in candidate")
    worlds = defaultdict(list)
    for world, rows in sorted(training.items()):
        if len(rows) != 8:
            raise ValueError("missing language/cutoff arms")
        pairs = [(row, variants(row, count)) for row in sorted(rows, key=lambda r: r["id"])]
        if all(variant is not None for _, variant in pairs):
            worlds[rows[0]["mode"]].append((world, pairs))

    rng = random.Random(9925)
    # Keep equal mode sizes, each a multiple of ten, for exact nested doses.
    keep = min(len(worlds[m]) for m in ("retro", "prospective", "expiry", "withdraw")) // 10 * 10
    if keep == 0:
        raise ValueError("no balanced ten-world blocks after the length screen")
    population = []
    for mode in sorted(worlds):
        rng.shuffle(worlds[mode])
        population.extend((mode, i, world, rows) for i, (world, rows) in enumerate(worlds[mode][:keep]))
    rng.shuffle(population)
    by_arm = defaultdict(list)
    totals = defaultdict(Counter)
    for mode, index, world, rows in population:
        for source, candidate in rows:
            for name, (mechanism, tenths) in ARMS.items():
                applied = index < keep * tenths // 10
                treatment = mechanism if applied else "control"
                record = dict(id="retry/" + source["id"], group_id=world, source_id=source["id"],
                              language=source["language"], topic="mathematics", mode=mode,
                              prompt=candidate["prompt"], response=candidate["response"][treatment],
                              treatment=treatment, stale_id=candidate["stale_id"],
                              current_ids=candidate["current_ids"], later_step=candidate["later_step"],
                              prompt_tokens=candidate["stage_c_prompt_tokens"],
                              answer_tokens=candidate["stage_c_answer_tokens"])
                by_arm[name].append(record)
                totals[name].update(rows=1, retry_rows=applied, prompt_tokens=record["prompt_tokens"],
                                    answer_tokens=record["answer_tokens"])
    output.mkdir(exist_ok=True, parents=True)
    files = {name + ".jsonl.gz": write(output / (name + ".jsonl.gz"), rows)
             for name, rows in by_arm.items()}
    manifest = dict(license="CC0-1.0", source_train_sha256=TRAIN_SHA,
                    held_pins=HELD_PINS, tokenizer_sha256=TOKENIZER_SHA,
                    split="candidate_train_only", source_revised_worlds=len(training),
                    equal_token_eligible_worlds={m: len(v) for m, v in worlds.items()},
                    worlds_per_mode=keep, matched_worlds=keep * 4, context_cap=CAP,
                    answer_cap=ANSWER_CAP, totals=totals, files=files)
    (output / "MANIFEST.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=HERE / "data")
    args = parser.parse_args()
    build(args.tokenizer, args.out)

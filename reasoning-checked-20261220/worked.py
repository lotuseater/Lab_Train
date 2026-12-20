"""Verify the published source first. Only then derive a separate training selection."""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import unicodedata

import bayes
import logic
import probability

SOURCE = Path(__file__).resolve().parent.parent / "reasoning-worked-v2"
SHA = "cd19de7f91143f42d21f6de512f2aab8dce60af1ef9c8ecd8cc57cdb96b6b335"
MANIFEST_SHA = "539f7e8a3ed1d14ce2d429bfa4032968d6f4c57c308f12e30ab0cb5bc212abcf"
SPLITS = {"train": 34696, "dev-select": 1200, "dev-unseen": 413}
SPATIAL = "program:spatial-worked-prefix-1216-v1"
TARIFF = "program:tariff-worked-prefix-1216-v1"
OLD_DIGIT = ("\nAnswer with one digit from 0 to 8, the nearest number of cases out of eight. "
             "Round exact ties up.\nAnswer:")
NEW_DIGIT = ("\nShow the calculation of P and 8P. On the last line write only the digit from 0 to 8 "
             "nearest to 8P, rounding exact ties up.\nAnswer:\n")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def prompt_hash(text):
    # Same identity convention as worked_v2.prompt_hash, distinct from overlap normalization.
    return sha256(" ".join(text.lower().split()).encode()).hexdigest()


def load(source=SOURCE):
    manifest = (source / "MANIFEST.json").read_bytes()
    require(sha256(manifest).hexdigest() == MANIFEST_SHA, "wrong worked-v2 manifest")
    with gzip.open(source / "rows-00000.jsonl.gz", "rb") as f:
        data = f.read()
    require(sha256(data).hexdigest() == SHA, "wrong worked-v2 payload")
    rows = [json.loads(line) for line in data.splitlines()]
    require(Counter(r["split"] for r in rows) == SPLITS, "unexpected split counts")
    return rows, json.loads(manifest)["licence_evidence"]


def check_fld(row):
    """Reference integrity only. This cannot establish natural-language entailment."""
    known = set(re.findall(r"(fact\d+):", row["prompt"]))
    *steps, verdict = row["answer"].split("; ")
    require(verdict in {"__PROVED__", "__DISPROVED__", "__UNKNOWN__"}, "bad FLD verdict")
    require(steps and steps[-1].endswith(" -> hypothesis"), "missing FLD conclusion")
    for step in steps:
        inputs, _, output = step.partition(" -> ")
        label = output.partition(":")[0]
        require(re.fullmatch(r"int\d+|assump\d+|hypothesis", label) and label not in known,
                "invalid FLD step")
        require(set(re.findall(r"(?:fact|int|assump)\d+", inputs)) <= known, "unknown FLD reference")
        known.add(label)
    return verdict


def checked_key(row):
    if row["writer"] == bayes.WRITER:
        bayes.verify(row)
        return ("bayes", bayes.core_key(row["prompt"]))
    probability.verify(row)
    return probability.core_key(row)


def format_prompt(row):
    """Only change response instructions or ambiguous conditioning. Never derive a prompt from its label."""
    text, uk = row["prompt"], row["lang"] == "uk"
    if row["writer"] == bayes.WRITER:
        require(text.endswith(OLD_DIGIT), "unexpected lights instruction")
        return text[:-len(OLD_DIGIT)] + NEW_DIGIT
    if row["family"] == "chance-conditioning" and uk:
        require(text.endswith(probability.OLD_QUESTION), "unexpected conditioning instruction")
        return text[:-len(probability.OLD_QUESTION)] + probability.NEW_QUESTION
    if row["writer"] not in (SPATIAL, TARIFF):
        return text
    # The input hash pins the source. Retain the complete problem, including the list of valid choices.
    instruction = re.split(r"(?<=[.?!]) ", text)[-1]
    prefix = text[:-len(instruction)]
    require(prefix and "\n" in row["answer"], "expected final instruction and worked solution")
    if row["writer"] == TARIFF:
        if re.search(r"below|Вибери", instruction):
            end = ("один варіант (нижче, у межах або вище)" if uk else
                   "one case (below, inside or above)")
        else:
            require(re.search(r"amount|суму", instruction), "unknown fee instruction")
            end = "точну суму числом" if uk else "the exact amount as a number"
    elif ": " in instruction:
        choices = instruction.split(": ", 1)[1].removesuffix(".")
        require(len(choices.split(", ")) == 8, "bad compass")
        end = ("один напрямок зі списку: " if uk else "one direction from this list: ") + choices
    elif "(x, y)" in instruction:
        end = "координати у вигляді (x, y)" if uk else "the coordinates as (x, y)"
    elif re.search(r"digits|цифри", instruction):
        end = "цифри без пробілів" if uk else "the digits without spaces"
    else:
        require(re.search(r"number|число", instruction), "unknown spatial instruction")
        end = "число" if uk else "the number"
    lead = ("Покажіть хід розв’язання. В останньому рядку запишіть лише " if uk else
            "Show your steps. On the last line write only ")
    return prefix + lead + end + ".\n"


def rewrite(row):
    if row["split"] != "train":
        return row
    prompt = format_prompt(row)
    if prompt == row["prompt"]:
        return row
    digest = prompt_hash(prompt)
    new = dict(row, prompt=prompt, question_sha256=digest, id="checked/" + digest,
               parent_id=row["id"], parent_question_sha256=row["question_sha256"])
    if row["topic"] == "probability":
        require(checked_key(new) == checked_key(row), "changed probability question")
    return new


def select(rows):
    """Exclude whole source clusters, never choose a row by looking at a held-out answer."""
    keys, checks, verdicts = {}, Counter(), Counter()
    for r in rows:
        if r["topic"] == "probability":
            keys[r["id"]] = checked_key(r)
            checks["bayes" if r["writer"] == bayes.WRITER else "other_probability"] += 1
        elif r["topic"] == "logic":
            if r["family"] == "fld":
                verdicts[check_fld(r)] += 1
                checks["fld_references"] += 1
            else:
                logic.verify(r)
                checks["logic_templates"] += 1

    held = {keys[r["id"]] for r in rows if r["split"] != "train" and r["id"] in keys}
    hits = {r["id"] for r in rows if r["split"] == "train" and keys.get(r["id"]) in held}
    excluded = {r["cluster"] for r in rows if r["id"] in hits}
    kept, dropped, edits = [], [], Counter()
    for row in rows:
        if row["split"] == "train" and row["cluster"] in excluded:
            dropped.append(dict(id=row["id"], cluster=row["cluster"], family=row["family"],
                                reason="matching_calculation" if row["id"] in hits else "same_cluster"))
            continue
        new = rewrite(row)
        if new is not row:
            edits[new["family"], new["lang"]] += 1
        kept.append(new)
    overlap = {}
    for name in ("bayes", "other_probability"):
        subset = [(r, keys[r["id"]]) for r in rows
                  if r["id"] in keys and (keys[r["id"]][0] == "bayes") == (name == "bayes")]
        train = {k for r, k in subset if r["split"] == "train"}
        dev = {k for r, k in subset if r["split"] != "train"}
        final = {k for r, k in subset if r["split"] == "train" and r["cluster"] not in excluded}
        require(not final & dev, "probability overlap survived selection")
        overlap[name] = dict(
            train_keys_before=len(train), train_keys_after=len(final), held_keys=len(dev),
            shared_keys_before=len(train & dev), shared_keys_after=len(final & dev),
            held_rows_matched=sum(r["split"] != "train" and k in train for r, k in subset),
            train_rows_matched=sum(r["id"] in hits for r, k in subset),
            train_rows_removed=sum(r["split"] == "train" and r["cluster"] in excluded for r, k in subset))
    report = dict(checks=checks, fld_markers=verdicts, probability_overlap=overlap,
                  dropped_clusters=len(excluded), rewritten_rows=sum(edits.values()),
                  edits={f"{f}/{lang}": n for (f, lang), n in edits.items()})
    return kept, dropped, report

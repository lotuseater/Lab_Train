"""Transfer the locked w12m intervention onto matching w72 statements."""

import argparse
from collections import Counter
import gzip
import hashlib
from itertools import chain
import json
from pathlib import Path
import re
import shutil

HERE = Path(__file__).resolve().parent
CURVE = HERE.parent
FROZEN = ("dev", "digits", "held_all", "long", "other", "words")
LOGIC = {"r_fact", "r_not", "r_if", "r_ifnot", "r_and"}
NEGATIVE = {"r_not", "r_ifnot"}
NOTE_220 = LOGIC - {"r_and"}
CUE = re.compile(r"\b(not|no|none|never|nobody|neither|nor|without)\b|n't\b", re.I)
TOKEN = re.compile(r"\{[^}]+\}|\w+")
COMPOSITE = "merged: model:gemini-4-neon + agent:gluetrain + reasoning-agent"


def load(path):
    return json.loads(path.read_text())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        yield from map(json.loads, stream)


def template_tables(manifest):
    return {
        slot: {item["index"]: item for item in lists["taught"]}
        for slot, lists in manifest["templates"].items()
    }


def rendered(row, tables):
    metadata = row["wording"]["templates"]
    items = list(chain(row["statements"], [row["question"]]))
    texts = []
    for (slot, values), (recorded, index, axis) in zip(items, metadata, strict=True):
        candidate = tables[slot][index]
        if recorded != slot or candidate["axis"] != axis:
            raise ValueError("template metadata does not match semantic slot")
        sentence = candidate["text"].format(**values)
        if sentence and "a" <= sentence[0] <= "z":
            sentence = sentence[0].upper() + sentence[1:]
        texts.append(sentence)
    check_layout(row, texts)
    return texts


def layout(texts):
    end, ends = 0, []
    for sentence in texts[:-1]:
        end += len(sentence.encode("utf-8"))
        ends.append(end)
        end += 1
    question_end = end + len(texts[-1].encode("utf-8"))
    prompt = " ".join(texts[:-1]) + "\n" + texts[-1] + "\nAnswer:"
    return prompt, ends, question_end


def check_layout(row, texts):
    if layout(texts) != (row["prompt"], row["statement_ends"], row["question_end"]):
        raise ValueError(
            f"rendered source or byte offsets do not match row {row['index']}"
        )


def cue(slot, template):
    negative = slot in NEGATIVE
    word = bool(CUE.search(template))
    return f"{'negative' if negative else 'positive'}_{'cue' if word else 'no_cue'}"


def check_held(manifest, additions):
    other = load(CURVE / "gluesol-held-en.json")["slots"]
    comparisons, highest = 0, 0.0
    for slot, items in additions.items():
        held = manifest["templates"][slot]["held"] + other[slot]
        for item in items:
            left = set(TOKEN.findall(item["text"].casefold()))
            for template in held:
                value = template["text"] if isinstance(template, dict) else template
                right = set(TOKEN.findall(value.casefold()))
                similarity = len(left & right) / len(left | right)
                comparisons += 1
                highest = max(highest, similarity)
                if similarity >= 0.70:
                    raise ValueError(
                        f"new extra too close to a fixed held template in {slot}"
                    )
    return {
        "jaccard_threshold": 0.70,
        "maximum": highest,
        "comparisons": comparisons,
        "collisions": 0,
    }


def build(out):
    base = load(CURVE / "w72/WORDINGS.json")
    dose = load(CURVE / "w12m/WORDINGS.json")
    source = CURVE / "wordings-minimal-pairs-en.json"
    minimal = load(source)
    baseline_table = template_tables(base)
    dose_table = template_tables(dose)
    target = {}
    inputs = {
        "w72/WORDINGS.json": digest(CURVE / "w72/WORDINGS.json"),
        "w12m/WORDINGS.json": digest(CURVE / "w12m/WORDINGS.json"),
        source.name: digest(source),
        "gluesol-held-en.json": digest(CURVE / "gluesol-held-en.json"),
    }
    for slot, texts in minimal["slots"].items():
        original = [t for t in dose_table[slot].values() if t.get("extra")]
        if [t["text"] for t in original] != texts:
            raise ValueError(f"unrecognized minimal-pair dose in {slot}")
        index = 1 + max(t["index"] for t in chain(*base["templates"][slot].values()))
        if set(texts) & {t["text"] for t in baseline_table[slot].values()}:
            raise ValueError(f"duplicate w72 template in {slot}")
        target[slot] = {
            t["index"]: {**t, "index": index + j, "source": minimal["writer"]}
            for j, t in enumerate(original)
        }

    overlap = check_held(base, {s: t.values() for s, t in target.items()})
    manifest = base
    for slot, templates in manifest["templates"].items():
        templates["taught"] += list(target.get(slot, {}).values())
        if slot in LOGIC:
            for item in templates["taught"]:
                item["cue_class"] = cue(slot, item["text"])
    base_extra = manifest["extra"]
    manifest["extra"] = {
        "file": base_extra["file"],
        "writer": COMPOSITE,
        "minimal_pairs": source.name,
        "minimal_pair_writer": minimal["writer"],
        "selection": "exact per-position w12m draw",
        "w12m_nominal_share": dose["extra"]["share"],
    }
    manifest["license"] = "CC0-1.0"
    manifest["held_template_check"] = overlap
    manifest["cue_definition"] = CUE.pattern
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for split in FROZEN:
        name = split + ".jsonl.gz"
        original = CURVE / "w72" / name
        shutil.copyfile(original, out / name)
        inputs["w72/" + name] = digest(original)
        files[name] = {"sha256": inputs["w72/" + name], "rows": manifest["rows"][split]}

    for split in ("train", "shown"):
        name = split + ".jsonl.gz"
        a, b = (CURVE / x / name for x in ("w72", "w12m"))
        inputs["w72/" + name], inputs["w12m/" + name] = digest(a), digest(b)
        stats, transferred, eligible = Counter(), Counter(), Counter()
        with (out / name).open("wb") as output, gzip.GzipFile(
            filename="", mode="wb", fileobj=output, mtime=0
        ) as stream:
            for original, reference in zip(read(a), read(b), strict=True):
                identity = (
                    "answer",
                    "formal",
                    "index",
                    "seed",
                    "split",
                    "statements",
                    "question",
                    "subject",
                    "worked",
                    "licence",
                    "writer",
                )
                if any(original[k] != reference[k] for k in identity):
                    raise ValueError(
                        f"dose and target are different worlds at {original['index']}"
                    )
                baseline = rendered(original, baseline_table)
                donor = rendered(reference, dose_table)
                triples = []
                texts = []
                row_changed = False
                for n, (baseline_key, dose_key) in enumerate(
                    zip(
                        original["wording"]["templates"],
                        reference["wording"]["templates"],
                        strict=True,
                    )
                ):
                    slot, source_index, axis = baseline_key
                    if dose_key[0] != slot:
                        raise ValueError("slot mismatch")
                    replacement = target.get(slot, {}).get(dose_key[1])
                    if slot in target:
                        eligible[slot] += 1
                    if replacement is not None:
                        triples.append(
                            [slot, replacement["index"], replacement["axis"]]
                        )
                        texts.append(donor[n])
                        transferred[slot] += 1
                        row_changed = True
                    else:
                        triples.append(baseline_key)
                        texts.append(baseline[n])
                    if slot in LOGIC:
                        for arm, text in (
                            ("w72", baseline_table[slot][source_index]["text"]),
                            ("w12m", dose_table[slot][dose_key[1]]["text"]),
                            (
                                "w72m",
                                (
                                    replacement["text"]
                                    if replacement is not None
                                    else baseline_table[slot][source_index]["text"]
                                ),
                            ),
                        ):
                            label = cue(slot, text)
                            stats[f"{arm}/{label}"] += 1
                            if slot in NOTE_220:
                                stats[f"note220/{arm}/{label}"] += 1
                        stats["logic_statements"] += 1
                        stats["note220_logic_statements"] += slot in NOTE_220
                stats.update(
                    rows=1, rows_changed=row_changed, statements=len(texts) - 1
                )
                if row_changed:
                    (
                        original["prompt"],
                        original["statement_ends"],
                        original["question_end"],
                    ) = layout(texts)
                    original["wording"]["templates"] = triples
                    original["wording"]["extra_writer"] = COMPOSITE
                stream.write(
                    (
                        json.dumps(
                            original,
                            ensure_ascii=False,
                            sort_keys=True,
                            separators=(",", ":"),
                        )
                        + "\n"
                    ).encode()
                )
        if stats["rows"] != manifest["rows"][split]:
            raise ValueError(f"unexpected {split} count")
        files[name] = {"sha256": digest(out / name), "rows": stats["rows"]}
        manifest[f"{split}_dose"] = {
            "counts": stats,
            "transferred": transferred,
            "eligible": eligible,
        }

    total = manifest["train_dose"]["counts"]
    for arm in ("w72", "w12m", "w72m"):
        right = (
            total[f"note220/{arm}/negative_cue"]
            + total[f"note220/{arm}/positive_no_cue"]
        )
        manifest.setdefault("train_cue_accuracy_note220", {})[arm] = (
            right / total["note220_logic_statements"]
        )
    manifest["cue_definition_source"] = (
        "Lab #4494: results/literature/note-220-cue/polarity_cue.py"
    )
    manifest["source_sha256"], manifest["files"] = inputs, files
    (out / "WORDINGS.json").write_text(
        json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=1) + "\n"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=HERE)
    build(cli.parse_args().out)

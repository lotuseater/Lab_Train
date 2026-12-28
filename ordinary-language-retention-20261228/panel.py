"""Build and score an evaluation-only bilingual ordinary-language panel."""

import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import json
import re
from pathlib import Path
import unicodedata

ROOT = Path(__file__).resolve().parent
LANGUAGES = {"en", "uk"}
TASKS = {"referent", "latest-plan", "instruction"}
FORMAT = {
    "en": "Reply with the answer only, on one line.",
    "uk": "Напишіть лише відповідь одним рядком.",
}


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def load(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as file:
        for line in file:
            yield json.loads(line)


def make_rows(casefile):
    prompts, keys = {}, {}
    seen, groups = set(), defaultdict(set)
    with casefile.open(encoding="utf-8", newline="") as file:
        for case in csv.DictReader(file, delimiter="\t"):
            group, task, language = (case[field] for field in ("id", "task", "language"))
            slot = case["passage"]
            if task not in TASKS or language not in LANGUAGES or not group:
                raise ValueError(f"unknown group, language or task: {group}")
            if slot.count("{clue}") != 1 or "?" not in case["question"]:
                raise ValueError(f"one clue slot and a question required: {group}/{language}")
            if language in groups[group, task]:
                raise ValueError(f"duplicate language: {group}/{language}")
            groups[group, task].add(language)
            if normalize(case["answer_a"]) == normalize(case["answer_b"]):
                raise ValueError(f"matched edit must change the answer: {group}/{language}")
            if case["change_a"] == case["change_b"] or not case["change_a"] or not case["change_b"]:
                raise ValueError(f"matched edit must change the passage: {group}/{language}")
            for arm in ("a", "b"):
                identifier = "language28-" + hashlib.sha256(f"{group}/{language}/{arm}".encode()).hexdigest()[:20]
                passage = slot.replace("{clue}", case[f"change_{arm}"])
                prompt = "\n\n".join((passage, case["question"], FORMAT[language]))
                norm = normalize(prompt)
                if not case[f"answer_{arm}"] or norm in seen or identifier in prompts:
                    raise ValueError(f"missing target or duplicate row: {group}/{language}/{arm}")
                seen.add(norm)
                prompts[identifier] = {"id": identifier, "prompt": prompt}
                keys[identifier] = {"id": identifier, "group_id": group, "task": task, "language": language,
                                    "variant": arm, "answer": case[f"answer_{arm}"]}
    if len({group for group, _ in groups}) != len(groups) or any(value != LANGUAGES for value in groups.values()):
        raise ValueError("one task and two languages required for each group")
    return [prompts[key] for key in sorted(prompts)], [keys[key] for key in sorted(keys)]


def build(output, source=ROOT / "cases.tsv"):
    output.mkdir(parents=True, exist_ok=True)
    inputs, keys = make_rows(source)
    sources = {str(file.name): hashlib.sha256(file.read_bytes()).hexdigest()
               for file in (source, Path(__file__))}
    files = {}
    for name, rows in (("input.jsonl", inputs), ("key.jsonl", keys)):
        raw = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows).encode()
        (output / name).write_bytes(raw)
        files[name] = {"rows": len(rows), "sha256": hashlib.sha256(raw).hexdigest()}
    manifest = {
        "schema": "lab_train.ordinary_language_retention.v1",
        "split": "public_held_only",
        "licence": "CC0-1.0",
        "provenance": "Original bilingual examples authored for this release in Codex, without source documents.",
        "groups": len({row["group_id"] for row in keys}),
        "rows_by_language": dict(Counter(row["language"] for row in keys)),
        "rows_by_task": dict(Counter(row["task"] for row in keys)),
        "source_sha256": sources,
        "files": files,
    }
    (output / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def answer_line(text):
    for line in text.strip().splitlines():
        if line.strip():
            return normalize(line.strip().removesuffix(".").strip('“”«»"'))
    return ""


def score(key, predictions):
    labels = {row["id"]: row for row in key}
    if len(labels) != len(key):
        raise ValueError("duplicate key id")
    outputs = {}
    for row in predictions:
        identifier = row["id"]
        if identifier in outputs or identifier not in labels:
            raise ValueError(f"unexpected or duplicate prediction: {identifier}")
        outputs[identifier] = answer_line(row["answer"])
    metrics = defaultdict(Counter)
    paired = defaultdict(dict)
    for identifier, row in labels.items():
        expected = normalize(row["answer"])
        right = outputs.get(identifier) == expected
        task, language = row["task"], row["language"]
        for stratum in ("overall", f"{task}/{language}"):
            metrics[stratum].update({"rows": 1, "right": int(right)})
        pair = paired[task, language, row["group_id"]]
        if row["variant"] in pair:
            raise ValueError("duplicate paired variant in key")
        pair[row["variant"]] = right
    worst = defaultdict(list)
    pair_scores = defaultdict(Counter)
    for (task, language, group), pair in paired.items():
        if set(pair) != {"a", "b"}:
            raise ValueError("incomplete pair in key")
        correct = all(pair.values())
        pair_scores[f"{task}/{language}"].update({"pairs": 1, "both_right": int(correct)})
        worst[group].append(correct)
    if any(len(result) != 2 for result in worst.values()):
        raise ValueError("each case needs a pair per language")
    return {
        "missing": len(key) - len(outputs),
        "rows": metrics,
        "pairs": pair_scores,
        "both_variants_and_languages": sum(all(result) for result in worst.values()),
        "independent_groups": len(worst),
    }


def windows(text):
    words = re.findall(r"[^\W_]+", normalize(text))
    return {" ".join(words[start:start + 13]) for start in range(len(words) - 12)}


def check_overlap(panel, sources):
    joined = set()
    held_prompts = set()
    for row in load(panel):
        joined.update(windows(row["prompt"]))
        held_prompts.add(normalize(row["prompt"]))
    results = {}
    for label, filename in sources:
        path = Path(filename)
        count = exact = shared = 0
        for row in load(path):
            count += 1
            exact += normalize(row["prompt"]) in held_prompts
            for field in ("prompt", "response", "worked", "answer"):
                if isinstance(row.get(field), str) and joined & windows(row[field]):
                    shared += 1
                    break
        results[label] = {"rows": count, "exact_prompt_matches": exact, "rows_sharing_a_13_word_window": shared,
                          "file_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    export = commands.add_parser("build")
    export.add_argument("--out", required=True, type=Path)
    measure = commands.add_parser("score")
    measure.add_argument("--key", required=True, type=Path)
    measure.add_argument("--predictions", required=True, type=Path)
    overlap = commands.add_parser("overlap")
    overlap.add_argument("--input", type=Path, required=True)
    overlap.add_argument("--source", nargs=2, required=True, action="append", metavar=("LABEL", "FILE"))
    args = parser.parse_args()
    if args.command == "build":
        build(args.out)
    elif args.command == "score":
        result = score(list(load(args.key)), load(args.predictions))
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        result = check_overlap(args.input, args.source)
        print(json.dumps(result, indent=2, sort_keys=True))
        if any(row["exact_prompt_matches"] or row["rows_sharing_a_13_word_window"] for row in result.values()):
            raise SystemExit(1)


if __name__ == "__main__":
    main()

"""Paired alias-permutation controls over the immutable #255 development panel."""

import argparse
from collections import Counter, defaultdict
import gzip
from itertools import permutations
import json
from pathlib import Path
import re

from build import LABELS
from receipts import DATA, HERE, PINNED, digest, gold_rows, normalized, parsed_record
from score import index, read

OUT = HERE / "renames"
CODES = "ABC"
ALIASES = "XYZ"
TOKENIZER_SHA256 = "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42"


def build(out, tokenizer_path):
    from tokenizers import Tokenizer

    if digest(tokenizer_path.read_bytes()) != TOKENIZER_SHA256:
        raise ValueError("wrong tokenizer")
    typed = index(gold_rows())
    keys = index(read(DATA / "dev-key.jsonl.gz"))
    prompts = index(read(DATA / "dev-input.jsonl.gz"))
    new, metadata = [], []
    for number, perm in enumerate(permutations(ALIASES)):
        alias = dict(zip(CODES, perm, strict=True))
        inverse = dict(zip(perm, CODES, strict=True))
        for ident, row in prompts.items():
            swapped = re.sub(r"\b[ABC]\b", lambda match: alias[match[0]], row["prompt"])
            restored = re.sub(r"\b[XYZ]\b", lambda match: inverse[match[0]], swapped)
            if (
                restored != row["prompt"]
                or parsed_record(restored) != typed[ident]["record"]
            ):
                raise ValueError("noninvertible rename or changed typed ledger")
            new_id = f"{ident}-rename-{number}"
            new.append({"id": new_id, "prompt": swapped})
            key = keys[ident]
            metadata.append(
                {
                    "id": new_id,
                    "parent": ident,
                    "permutation": "".join(perm),
                    "alias": alias[key["target"]],
                    "verdict": key["verdict"],
                    "language": key["language"],
                    "layout": key["layout"],
                    "group_id": key["group_id"],
                }
            )

    tok = Tokenizer.from_file(str(tokenizer_path))
    original_lengths = {
        row["id"]: len(token.ids)
        for row, token in zip(
            prompts.values(),
            tok.encode_batch(
                [r["prompt"] for r in prompts.values()], add_special_tokens=False
            ),
            strict=True,
        )
    }
    maxima = Counter()
    for key, token in zip(
        metadata,
        tok.encode_batch([r["prompt"] for r in new], add_special_tokens=False),
        strict=True,
    ):
        length = len(token.ids)
        if length != original_lengths[key["parent"]]:
            raise ValueError(f"unmatched raw prompt length: {key['id']}")
        lang = key["language"]
        maxima[lang] = max(maxima[lang], length)
    out.mkdir(exist_ok=True, parents=True)
    manifest = {
        "source": "Consistent aliases for original CC0-1.0 #255 development rows",
        "rows": len(new),
        "source_rows": len(prompts),
        "worlds": 72,
        "parent_files": PINNED,
        "tokenizer_sha256": TOKENIZER_SHA256,
        "raw_prompt_maxima": maxima,
        "length_matched_to_original": len(new),
        "alias_by_verdict": Counter(f"{k['alias']}/{k['verdict']}" for k in metadata),
        "files": {},
    }
    for filename, rows in (("input.jsonl.gz", new), ("key.jsonl.gz", metadata)):
        payload = "".join(
            json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows
        )
        data = gzip.compress(payload.encode(), mtime=0)
        (out / filename).write_bytes(data)
        manifest["files"][filename] = digest(data)
    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, sort_keys=True, indent=2) + "\n"
    )


def predicted_class(answer, language):
    reverse = {label: verdict for verdict, label in LABELS[language].items()}
    return reverse.get(normalized(answer), "unclassified")


def evaluate(original, renamed, key):
    baseline_keys, keys = index(read(DATA / "dev-key.jsonl.gz")), index(key)
    original, renamed = index(original), index(renamed)
    if original.keys() != baseline_keys.keys() or renamed.keys() != keys.keys():
        raise ValueError("both prediction inventories must match their frozen IDs")
    strata, row_sets, triples, worlds = (
        defaultdict(Counter),
        defaultdict(list),
        defaultdict(list),
        defaultdict(list),
    )
    for ident, key in keys.items():
        parent = key["parent"]
        base = baseline_keys[parent]
        verdict, lang = base["verdict"], base["language"]
        before = predicted_class(original[parent]["answer"], lang)
        after = predicted_class(renamed[ident]["answer"], lang)
        a, b = before == verdict, after == verdict
        for bucket in ("all", lang, verdict, f"{verdict}/{key['alias']}"):
            strata[bucket].update(
                rows=1,
                original_correct=a,
                renamed_correct=b,
                both_correct=a and b,
                changed=before != after,
                recovered=not a and b,
                regressed=a and not b,
                renamed_unclassified=after == "unclassified",
            )
        strata[f"confusion/{verdict}"][after] += 1
        strata[f"confusion/{verdict}/{key['alias']}"][after] += 1
        row_sets[parent].append((after, b))
        triples[key["group_id"], lang, key["layout"], key["permutation"]].append(b)
        worlds[key["group_id"]].append(a and b)

    if (
        any(len(values) != 6 for values in row_sets.values())
        or len(row_sets) != len(baseline_keys)
        or any(len(values) != 3 for values in triples.values())
        or any(len(values) != 72 for values in worlds.values())
    ):
        raise ValueError("incomplete rename groups")
    return {
        "strata": strata,
        "triplets": len(triples),
        "complete_triplets": sum(all(v) for v in triples.values()),
        "source_rows_all_renames_correct": sum(
            all(ok for _, ok in v) for v in row_sets.values()
        ),
        "source_rows_all_renames_same_prediction": sum(
            len({prediction for prediction, _ in v}) == 1 for v in row_sets.values()
        ),
        "worlds": len(worlds),
        "complete_original_and_renamed_worlds": sum(all(v) for v in worlds.values()),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("build")
    make.add_argument("--tokenizer", type=Path, required=True)
    make.add_argument("--out", type=Path, default=OUT)
    score = commands.add_parser("score")
    score.add_argument("--original", type=Path, required=True)
    score.add_argument("--renamed", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "build":
        build(args.out, args.tokenizer)
    else:
        manifest = json.loads((OUT / "MANIFEST.json").read_text())
        if any(
            digest((DATA / name).read_bytes()) != expected
            for name, expected in PINNED.items()
        ):
            raise ValueError("frozen source files changed")

        for name, expected in manifest["files"].items():
            if digest((OUT / name).read_bytes()) != expected:
                raise ValueError(f"frozen rename file changed: {name}")
        result = evaluate(
            read(args.original), read(args.renamed), read(OUT / "key.jsonl.gz")
        )
        print(json.dumps(result, sort_keys=True, indent=2))

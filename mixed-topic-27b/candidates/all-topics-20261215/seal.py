#!/usr/bin/env python3
"""Build and verify a fresh direct27b pack on lab-cpu. No submission or GPU use.

Run under the existing pod controller in its owned scratch, with the Lab's
Python >=3.11, numpy, tokenizers, GNU tar, zstd, ft-format and installed mc.
Usage: python3 -IB seal.py TRAIN_JSONL EXPECTED_SHA256 WEIGHTS_JSON NEW_DIR
       --tokenizer PATH/tokenizer.json [--lab LAB_ROOT] [--ft-format BINARY] [--publish]
WEIGHTS_JSON is an ordered topic-to-positive-number object in a file. Pass its
keys in the same order to direct27b as 'topics'. Scratch expires after handoff.
Copy manifest.json into results/mixed-topic-27b/ before native submission.
"""
import argparse
from collections import Counter
from hashlib import file_digest, sha256
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
from unicodedata import normalize
from uuid import uuid4

MODEL = "Qwen3.8-27B-37561816e66b5b9153b1b64c10968c18c1e6f4a0"
TOKENIZER = dict(sha256="0997f410c57a1f4e53b09e4be8f4a172d90edd9564368fb0847030937229b9f3",
                 config_sha256="207c03c41a06a9c3b0cc527d8a56115159c1eac6b59a4ffae85b646e773d074e",
                 vocab_size=248077)
LENGTH, SEED, UPDATES = 8192, 0, 3600
TEMPLATE = {"kind": "chat", "think": "none"}
TRAIN, ARCHIVE = "train.jsonl", "packed-27b.tar.zst"
STORE = "myminio/zlydni/gorobchyk/learning-lab/mixed-topic-27b/pack-1215"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def write(path, doc):
    with path.open("x", encoding="utf-8") as out:
        json.dump(doc, out, indent=2, ensure_ascii=False, allow_nan=False)
        out.write("\n")


def selection(path, expected_hash, weights):
    require(digest(path) == expected_hash, "wrong training JSONL hash")
    require(isinstance(weights, dict) and weights, "empty weights")
    for topic, weight in weights.items():
        require(re.fullmatch("[a-zA-Z0-9_-]+", topic) and type(weight) in (int, float)
                and math.isfinite(weight) and weight > 0, "bad topic or weight")
    remaining, authors, counts = {}, set(), Counter()
    with path.open(encoding="utf-8") as stream:
        for line, raw in enumerate(stream, 1):
            row = json.loads(raw)
            required = ["id", "source", "topic", "author", "prompt", "response"]
            if "system" in row:
                required.append("system")
            require(all(isinstance(row.get(k), str) and row[k].strip() for k in required)
                    and row["author"].isascii() and row.get("split") == "train"
                    and row["id"] not in remaining, f"invalid, duplicate or unselected row {line}")
            remaining[row["id"]] = row
            authors.add(row["author"])
            counts[row["topic"]] += 1
    require(set(counts) == set(weights), "topic mismatch between training file and draw weights")
    return remaining, sorted(authors), counts


def expected(row, start, end):
    def clean(key):
        return normalize("NFC", row[key].strip())
    system = start + "system\n" + clean("system") + end + "\n" if "system" in row else ""
    user = start + "user\n" + clean("prompt") + end + "\n"
    answer = clean("response") + end
    return system + user + start + "assistant\n" + answer + "\n", answer


def verify(pack, tokenizer, remaining, expected_hash):
    import numpy as np
    files = pack.verify_hashes()
    require(pack.splits() == ["train"] and pack.seq_len == LENGTH, "wrong pack layout")
    require([item["sha256"] for item in pack.manifest["inputs"]] == [expected_hash],
            "ft-format used a different input")
    require(all(pack.manifest["tokenizer"][k] == v for k, v in TOKENIZER.items()),
            "wrong packed tokenizer")
    split = pack.split("train")
    stats = pack.manifest["splits"]["train"]
    require(len(split) == len(split.records()) > 0 and
            stats["records_read"] == stats["records_packed"] == len(remaining) and
            stats["dropped_too_long"] == stats["dropped_empty"] == stats["boundary_tokens"] == 0,
            "missing records, boundary tokens or dropped content")
    start, end = (tokenizer.id_to_token(i) for i in (248045, 248046))
    used = targets = 0
    by_source = Counter()
    for seq, refs in enumerate(split.records()):
        ids, mask, segments = split[seq]
        cursor, records, answers = 0, [], []
        for segment, ref in enumerate(refs, 1):
            span = slice(cursor, cursor + ref.length)
            flags = mask[span]
            require(ref.seq == seq and ref.start == cursor and span.stop <= LENGTH and
                    np.all(segments[span] == segment) and np.all(flags <= 1) and
                    0 < ref.targets == int(flags.sum()) < ref.length and
                    np.all(flags[-ref.targets - 1:-1] == 1),
                    f"wrong position, segment or mask for {ref.id}")
            records.append(ids[span].tolist())
            answers.append(ids[span][flags.astype(bool)].tolist())
            used += ref.length
            targets += ref.targets
            cursor = span.stop
        require(np.all(mask[cursor:] == 0) and np.all(segments[cursor:] == 0) and
                np.all(ids[cursor:] == pack.pad_id), f"bad padding at sequence {seq}")
        decoded = tokenizer.decode_batch(records, skip_special_tokens=False)
        supervised = tokenizer.decode_batch(answers, skip_special_tokens=False)
        for ref, message, answer in zip(refs, decoded, supervised, strict=True):
            row = remaining.pop(ref.id)
            require((message, answer) == expected(row, start, end),
                    f"ChatML or assistant target mismatch for {ref.id}")
            by_source[row["source"]] += 1
    require(not remaining and used == stats["tokens"] and targets == stats["target_tokens"],
            "incomplete round trip")
    preview = split.batch([0], isolate_records=True)
    require(int(preview["cu_seq_lens"][-1]) == LENGTH and preview["position_ids"][0, 0] == 0,
            "invalid isolated batch")
    return dict(files=files, nonpadding_tokens=used, assistant_target_tokens=targets,
                packed_sequences=len(split), checked_records_by_source=by_source)


def preview_draws(reader, split, index, weights):
    order = list(weights)
    rows = reader.RecordRows(split, index, order, weights, seed=SEED, count=2 * UPDATES)
    draws, targets, frequency = Counter(), Counter(), Counter()
    ordered = sha256()
    for logical_row in rows.rows:
        for ref in logical_row:
            topic = index[ref.id]
            draws[topic] += 1
            targets[topic] += ref.targets
            frequency[ref.id] += 1
            ordered.update((ref.id + "\n").encode())
    require(set(draws) == set(targets) == set(weights), "uncovered topic in planned dose")
    return dict(topics=",".join(order), topic_weights=weights, seed=SEED, updates=UPDATES,
                projected_draws=draws, projected_assistant_tokens=targets,
                projected_distinct=Counter(index[key] for key in frequency),
                projected_max_repetitions=max(frequency.values()),
                ordered_draws_sha256=ordered.hexdigest(), reader_sha256=digest(Path(reader.__file__)))


def verify_archive(root):
    packed = root / "packed"
    pending = {f.relative_to(root).as_posix(): digest(f) for f in packed.rglob("*") if f.is_file()}
    with subprocess.Popen(["zstd", "-dc", root / ARCHIVE], stdout=subprocess.PIPE) as stream:
        with tarfile.open(fileobj=stream.stdout, mode="r|") as archive:
            for entry in archive:
                if entry.isdir():
                    continue
                require(entry.isfile() and entry.name in pending, "unexpected archive entry")
                with archive.extractfile(entry) as payload:
                    content = sha256()
                    for block in iter(lambda: payload.read(1 << 20), b""):
                        content.update(block)
                    require(content.hexdigest() == pending.pop(entry.name), "archive content mismatch")
        stream.stdout.read()
        require(stream.wait() == 0 and not pending, "bad or incomplete archive")


def publish(root, prefix, objects):
    # Fresh per-build namespace. A pre-existing object or ambiguous stat aborts the publication.
    # The manifest is the commit marker, uploaded only after every payload has passed readback.
    mc = Path.home() / ".local/bin/mc"
    for name, wanted in objects.items():
        local, remote = root / name, prefix + "/" + name
        require(digest(local) == wanted, f"changed payload {name}")
        stat = subprocess.run([mc, "stat", "--json", remote], stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, timeout=60)
        require(stat.returncode != 0 and
                json.loads(stat.stdout)["error"]["cause"]["message"] == "Object does not exist",
                f"refusing existing or unknown destination {name}")
        subprocess.run([mc, "cp", "--quiet", local, remote], check=True, timeout=600)
        with subprocess.Popen([mc, "cat", remote], stdout=subprocess.PIPE) as download:
            actual = file_digest(download.stdout, "sha256").hexdigest()
            require(download.wait() == 0 and actual == wanted, f"readback failed {name}")
        print("verified", wanted, name, flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("train", type=Path)
    p.add_argument("sha256")
    p.add_argument("weights", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--lab", type=Path, default=Path.cwd())
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument("--ft-format", type=Path)
    p.add_argument("--publish", action="store_true")
    args = p.parse_args()
    lab, root, tokenizer = args.lab.resolve(), args.out.resolve(), args.tokenizer.resolve()
    binary = (args.ft_format or lab / "tools/ft-format/build/ft-format").resolve()
    weights = json.loads(args.weights.read_text(encoding="utf-8"))
    sys.path[:0] = [str(lab / "tools/ft-format/python"),
                    str(lab / "tools/lab-jobs/blocks/kinds/direct27b/code")]
    from ftpack import Pack
    from tokenizers import Tokenizer
    import pack_input

    require(digest(tokenizer) == TOKENIZER["sha256"] and
            digest(tokenizer.with_name("tokenizer_config.json")) == TOKENIZER["config_sha256"],
            "wrong Qwen3.8-27B tokenizer")
    root.mkdir(mode=0o700)
    shutil.copyfile(args.train, root / TRAIN)
    rows, authors, counts = selection(root / TRAIN, args.sha256, weights)
    index = {key: row["topic"] for key, row in rows.items()}
    # Keep the local scratch path out of the archive's embedded config.
    model = root / "model"
    model.mkdir()
    for name in ("tokenizer.json", "tokenizer_config.json"):
        shutil.copyfile(tokenizer.with_name(name), model / name)
    config = dict(name="multitopic-27b-1215", area="mixed-topic-27b", tokenizer="model/tokenizer.json",
                  template=TEMPLATE, seq_len=LENGTH, seed=SEED, splits=["train"],
                  authors=dict(allowed=authors), inputs=[dict(path=TRAIN, format="jsonl")],
                  output="packed")
    write(root / "pack-config.json", config)
    subprocess.run([binary, "build", "pack-config.json"], cwd=root, check=True, timeout=900)
    pack = Pack(str(root / "packed"))
    checks = verify(pack, Tokenizer.from_file(str(tokenizer)), rows, args.sha256)
    plan = preview_draws(pack_input, pack.split("train"), index, weights)
    write(root / "ft-format-checks.json", checks)
    write(root / "planned-draws.json", plan)
    print(json.dumps(plan), flush=True)
    subprocess.run(["tar", "--sort=name", "--mtime=@0", "--owner=0", "--group=0",
                    "--numeric-owner", "--zstd", "-cf", ARCHIVE, "packed"], cwd=root,
                   check=True, timeout=600, env={**os.environ, "ZSTD_NBTHREADS": "1"})
    verify_archive(root)
    require(digest(root / TRAIN) == args.sha256, "training input changed during packing")
    prefix = f"{STORE}/train-{args.sha256[:16]}-{uuid4().hex}"
    artifacts = {name: dict(bytes=(root / name).stat().st_size, sha256=digest(root / name))
                 for name in (TRAIN, ARCHIVE)}
    receipts = {name: digest(root / name) for name in ("ft-format-checks.json", "planned-draws.json")}
    manifest = dict(schema="lab.question-training.pack.v1", distinct_questions=len(index),
                    sorted_id_lines_sha256=sha256("".join(k + "\n" for k in sorted(index)).encode()).hexdigest(),
                    topic_distinct_questions=counts, receipts=receipts, plan=plan,
                    pack=dict(location=prefix, model_id=MODEL, seq_len=LENGTH, template=TEMPLATE,
                              seed=SEED, tokenizer=TOKENIZER, ft_format_sha256=digest(binary), **artifacts))
    target = root / "manifest.json"
    write(target, manifest)
    pin = digest(target)
    pack_input.manifest(target, pin, MODEL, plan["topics"])
    if args.publish:
        publish(root, prefix, {**{k: v["sha256"] for k, v in artifacts.items()},
                               **receipts, "manifest.json": pin})
    print("published" if args.publish else "LOCAL ONLY", prefix)
    print(pin, target)


if __name__ == "__main__":
    main()

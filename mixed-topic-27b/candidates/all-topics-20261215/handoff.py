#!/usr/bin/env python3
"""Verify the pinned Lab_Train release or publish and submit the native 27B rerun.

Run this script in an immutable checkout of lotuseater/Lab_Train. The operator
imports release/manifest.json as results/mixed-topic-27b/pack-1215/manifest.json
in the Lab repository via a reviewed commit. From the checkout run
  python3 -IB handoff.py --lab /path/to/Lab --sha256 MANIFEST_SHA256
Add --submit --owner NAME to publish with full readback and submit once.
For a split handoff use --publish-only on lab-cpu, followed by --submit-published
--owner NAME on the single native coordinator after the publication succeeded.
The second stage streams all objects, never unpacks or uploads, and shares the
same attempt journal and PLAN checks as --submit.
Use --store-reader lab-cpu with --submit-published when only the CPU pod can
reach the store. The existing bounded pod-run helper reads, never submits.
Only an authorized native operator should use --submit. On uncertainty read
the original job with labctl job result edu27-multitopic-1215-s0.
"""
import argparse
from collections import Counter
import fcntl
import gzip
from hashlib import file_digest, sha256
import importlib.util
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
NAME = "edu27-multitopic-1215-s0"
MANIFEST = "results/mixed-topic-27b/pack-1215/manifest.json"
PLAN = "tools/lab-coord/plan/PLAN.tsv"
GOALS = "tools/lab-coord/lead-gather/goals.tsv"
GOAL = "27B training rows"  # direct27b goal used for edu27-multitopic-1212d-s0
CAUSE = (MANIFEST + ":34 Replace the card:434 three-topic mix with 21 positive topic weights "
         "including Values and Politics")
MASK = "b8f2a105c86be68d484e34baec78fb10b4c460ec67f98fb0b574e7c29ff72ad3"


def check(condition, why):
    if not condition:
        raise ValueError(why)


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


seal = load_module("seal", HERE / "seal.py")


def stage(release, root, name):
    plain = release / name
    parts = sorted(release.glob(name + ".part*"))
    if plain.is_file():
        check(not parts, "both full and split payload present")
        shutil.copyfile(plain, root / name)
    else:
        check(parts and parts == [release / (name + f".part{i:03d}") for i in range(len(parts))],
              f"missing or unordered parts for {name}")
        with (root / name).open("xb") as out:
            for part in parts:
                with part.open("rb") as stream:
                    shutil.copyfileobj(stream, out)


def unpack(root):
    # Only the exact bounded ft-format members are permitted, without links or metadata.
    files = {"manifest.json", "SHA256SUMS", "sample.md", "train/records.jsonl",
             "train/tokens.u32.bin", "train/targets.u8.bin", "train/segments.u16.bin"}
    remaining = {"packed/" + name for name in files}
    expanded = 0
    with subprocess.Popen(["zstd", "-dc", root / seal.ARCHIVE], stdout=subprocess.PIPE) as proc:
        try:
            with tarfile.open(fileobj=proc.stdout, mode="r|") as archive:
                for entry in archive:
                    if entry.isdir() and entry.name in ("packed", "packed/train"):
                        continue
                    check(entry.isfile() and entry.name in remaining, "unexpected archive member")
                    remaining.remove(entry.name)
                    expanded += entry.size
                    check(expanded <= 4 * 2**30, "excessive archive expansion")
                    path = root / entry.name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with archive.extractfile(entry) as source, path.open("xb") as out:
                        shutil.copyfileobj(source, out)
            proc.stdout.read()
            check(proc.wait() == 0 and not remaining, "bad or incomplete archive")
        except BaseException:
            proc.kill()
            raise
    packed = root / "packed"
    expected = {line[66:]: line[:64] for line in (packed / "SHA256SUMS").read_text().splitlines()}
    check(expected == {k: seal.digest(packed / k) for k in files - {"SHA256SUMS"}},
          "packed SHA256SUMS mismatch")
    return packed


def verify_metadata(lab, release, root, pin):
    for name in ("manifest.json", "planned-draws.json", "ft-format-checks.json"):
        stage(release, root, name)
    manifest = root / "manifest.json"
    check(seal.digest(manifest) == pin, "release manifest SHA256 mismatch")
    doc = json.loads(manifest.read_bytes())
    plan = doc["plan"]
    reader = load_module("pack_input", lab / "tools/lab-jobs/blocks/kinds/direct27b/code/pack_input.py")
    pack, topics = reader.manifest(manifest, pin, seal.MODEL, plan["topics"])
    raw = pack[seal.TRAIN]
    check(re.fullmatch(re.escape(seal.STORE + "/train-" + raw["sha256"][:16]) + "-[0-9a-f]{32}",
                       pack["location"]), "wrong store location")
    weights = json.loads((HERE / "weights.json").read_bytes())
    check(pack["tokenizer"] == seal.TOKENIZER and pack["seq_len"] == seal.LENGTH
          and pack["template"] == seal.TEMPLATE and pack["seed"] == plan["seed"] == seal.SEED
          and plan["updates"] == seal.UPDATES and topics == list(weights)
          and plan["topic_weights"] == weights and set(topics) == set(doc["topic_distinct_questions"])
          and plan == json.loads((root / "planned-draws.json").read_bytes())
          and all(plan["projected_draws"][topic] > 0 and plan["projected_assistant_tokens"][topic] > 0
                  for topic in topics), "release data or schedule differs")
    for name in ("planned-draws.json", "ft-format-checks.json"):
        check(seal.digest(root / name) == doc["receipts"][name], "receipt mismatch")
    return doc


def verify(lab, release, root, pin):
    doc = verify_metadata(lab, release, root, pin)
    pack = doc["pack"]
    topics = doc["plan"]["topics"].split(",")
    raw = pack[seal.TRAIN]
    reader = load_module("pack_input", lab / "tools/lab-jobs/blocks/kinds/direct27b/code/pack_input.py")
    stage(release, root, seal.ARCHIVE)
    if (release / seal.TRAIN).is_file():
        stage(release, root, seal.TRAIN)
    else:
        stage(release, root, seal.TRAIN + ".gz")
        with gzip.open(root / (seal.TRAIN + ".gz"), "rb") as source, (root / seal.TRAIN).open("xb") as out:
            copied = 0
            for block in iter(lambda: source.read(1 << 20), b""):
                copied += len(block)
                check(copied <= raw["bytes"], "oversized train.jsonl")
                out.write(block)
    for name in (seal.TRAIN, seal.ARCHIVE):
        check((root / name).stat().st_size == pack[name]["bytes"] and
              seal.digest(root / name) == pack[name]["sha256"], f"payload mismatch {name}")
    index = reader.topic_index(root / seal.TRAIN)
    check(len(index) == doc["distinct_questions"] and Counter(index.values()) == doc["topic_distinct_questions"]
          and sha256("".join(k + "\n" for k in sorted(index)).encode()).hexdigest() == doc["sorted_id_lines_sha256"],
          "training membership differs")
    packed = unpack(root)
    fmt = json.loads((packed / "manifest.json").read_bytes())
    stats = fmt["splits"]["train"]
    checks = json.loads((root / "ft-format-checks.json").read_bytes())
    check(list(fmt["splits"]) == ["train"] and fmt["seq_len"] == seal.LENGTH
          and [v["sha256"] for v in fmt["inputs"]] == [raw["sha256"]]
          and all(fmt["tokenizer"][k] == v for k, v in seal.TOKENIZER.items())
          and stats["records_read"] == stats["records_packed"] == len(index)
          and stats["dropped_empty"] == stats["dropped_too_long"] == stats["boundary_tokens"] == 0
          and stats["tokens"] == checks["nonpadding_tokens"]
          and stats["target_tokens"] == checks["assistant_target_tokens"], "invalid pack coverage")
    with (packed / "train/records.jsonl").open() as stream:
        ids = [ref["id"] for line in stream for ref in json.loads(line)["records"]]
    check(len(ids) == len(index) and set(ids) == set(index), "packed IDs differ")
    print("verified", pin, len(index), "records", len(topics), "topics", flush=True)
    return doc


def expected_hashes(doc, pin):
    expected = {name: doc["pack"][name]["sha256"] for name in (seal.TRAIN, seal.ARCHIVE)}
    expected.update({name: doc["receipts"][name] for name in ("ft-format-checks.json", "planned-draws.json")})
    expected["manifest.json"] = pin
    return expected


def published_on_cpu(lab, doc, pin):
    """Read the existing five objects in one authenticated Lab CPU session.

    No local store alias, copying, writes, receipt supplied by a caller, or
    second journal. The freshly computed hashes must be returned by this call.
    """
    expected = expected_hashes(doc, pin)
    tag = "pack-1215-" + secrets.token_hex(16)
    command = ('set -euo pipefail; prefix=$1; tag=$2; shift 2; '
               'for name in "$@"; do '
               'line=$("$HOME/.local/bin/mc" cat "$prefix/$name" | sha256sum); '
               'printf "%s %s %s\\n" "$tag" "$name" "${line%% *}"; done')
    result = subprocess.run(
        ["bash", "tools/lab-helper/pod-run.sh", "--name", "edu27-pack-read-1215",
         "--pod", "lab-cpu", "--timeout", "240", "--mem-gb", "1",
         "--tail", "12", "--sentinel", "--", "bash", "-c", command,
         "store-read", doc["pack"]["location"], tag, *expected],
        cwd=lab, stdout=subprocess.PIPE, text=True, timeout=300, check=True)
    lines = result.stdout.splitlines()
    reported = [s for s in lines if s.startswith(tag + " ")]
    check(reported == [f"{tag} {name} {digest}" for name, digest in expected.items()],
          "lab-cpu readback missing or mismatched")
    check(not any("SENTINEL LOST" in s for s in lines), "lab-cpu sentinel lost")
    print("lab-cpu readback verified", pin, len(expected), "objects", flush=True)


def published(root, doc, pin):
    prefix = doc["pack"]["location"]
    expected = expected_hashes(doc, pin)
    mc = Path.home() / ".local/bin/mc"
    for name, digest in expected.items():
        remote = prefix + "/" + name
        stat = subprocess.run([mc, "stat", "--json", remote], stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, timeout=60)
        if stat.returncode:
            check(root is not None, f"missing or unreadable published object {name}")
            # Reuses the CPU publisher's strict absence check, SHA verification and remote readback.
            seal.publish(root, prefix, {name: digest})
        else:
            with subprocess.Popen([mc, "cat", remote], stdout=subprocess.PIPE) as proc:
                got = file_digest(proc.stdout, "sha256").hexdigest()
                check(proc.wait() == 0 and got == digest, f"conflicting store object {name}")
            print("verified existing", digest, name, flush=True)


def submit_args(doc, pin, owner):
    settings = dict(checkpoint_interval_updates=300, model=seal.MODEL, optimizer_name="native-adamw",
                    pack_manifest=MANIFEST, pack_manifest_sha256=pin, parameter_mask_seed=0,
                    parameter_mask_sha256=MASK, peak_lr=2e-5, seed=seal.SEED,
                    topic_weights=doc["plan"]["topic_weights"], topics=doc["plan"]["topics"],
                    updates=seal.UPDATES, weight_scope="selected-original-rows")
    command = ["labctl", "job", "submit", NAME, "--kind", "direct27b"]
    for key, value in settings.items():
        command.extend(["--set", key + "=" + json.dumps(value, separators=(",", ":"))])
    return command + ["--device", "card", "--rank", "3", "--goal", GOAL,
                      "--owner", owner, "--cause", CAUSE]


def check_goal_and_cause(lab):
    # Match the goal table and the job API's cause grammar before recording an attempt.
    path = lab / GOALS
    table = (path.read_text(encoding="utf-8") if path.is_file()
             else subprocess.check_output(["git", "show", "HEAD:" + GOALS], cwd=lab, text=True))
    check(GOAL in {line.split("\t")[0] for line in table.splitlines()
                   if line and not line.startswith("#")}, "training goal absent from " + GOALS)
    check(len(CAUSE) <= 400 and re.fullmatch(r"[^\s:]+:[0-9]+ \S.*", CAUSE),
          "invalid cause, expected file:line explanation")


def ready(lab, pin, attempt):
    check(not attempt.exists(), "prior submit attempt recorded, reconcile original job")
    check_goal_and_cause(lab)
    check(seal.digest(lab / MANIFEST) == pin, "Lab working manifest differs")
    committed = subprocess.check_output(["git", "show", "HEAD:" + MANIFEST], cwd=lab)
    check(sha256(committed).hexdigest() == pin, "import the pinned manifest in the Lab commit first")
    with (lab / PLAN).open(encoding="utf-8") as rows:
        check(rows.readline().startswith("id\tkind\t"), "cannot verify Lab PLAN")
        check(not any(row.split("\t", 1)[0] == NAME or pin in row for row in rows),
              "same identity or pack already in PLAN, reconcile original job")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--owner")
    parser.add_argument("--store-reader", choices=("local", "lab-cpu"), default="local")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--submit", action="store_true")
    mode.add_argument("--publish-only", action="store_true")
    mode.add_argument("--submit-published", action="store_true")
    args = parser.parse_args()
    check(args.store_reader == "local" or args.submit_published,
          "lab-cpu reader is only for --submit-published")
    lab, pin = args.lab.resolve(), args.sha256
    check(re.fullmatch("[a-f0-9]{64}", pin), "manifest SHA256 required")
    with tempfile.TemporaryDirectory(prefix="edu27-1215-") as tmp:
        root = Path(tmp)
        inspect = verify_metadata if args.submit_published else verify
        doc = inspect(lab, HERE / "release", root, pin)
        if args.publish_only:
            published(root, doc, pin)
            print("published and read back", pin, "no submission")
            return
        if not (args.submit or args.submit_published):
            print("verification only")
            return
        check(args.owner and re.fullmatch("[A-Za-z0-9_.:-]+", args.owner), "native owner required")
        state = Path.home() / ".local/state/learning-lab" / NAME
        state.mkdir(parents=True, exist_ok=True, mode=0o700)
        attempt = state / "attempt.json"
        with (state / "lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            ready(lab, pin, attempt)
            command = submit_args(doc, pin, args.owner)
            if args.store_reader == "lab-cpu":
                published_on_cpu(lab, doc, pin)
            else:
                published(None if args.submit_published else root, doc, pin)
            ready(lab, pin, attempt)
            with attempt.open("x") as out:
                json.dump({"job": NAME, "manifest": pin, "command": command}, out)
                out.flush()
                os.fsync(out.fileno())
            subprocess.run(command, cwd=lab, check=True)


if __name__ == "__main__":
    main()

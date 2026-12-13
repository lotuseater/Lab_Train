#!/usr/bin/env python3
"""Read-only pinned public temporal-v2 chat/evidence inventory, not data admission.

This exercises the EXISTING candidate auditor on real Lab_Train JSONL. It never
opens sealed evaluations, changes a pack or starts a training operation.
"""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import re
import sys

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import audit_candidate_prompts as auditor

PIN_PATH = TOOLS / "reviews/temporal-v2-sidecar-intake-20261213.json"
PIN_GIT_BLOB = "deb632765bc03e2fe9627f56a8c7be6e768ff315"
DIRECTORY = "candidates/temporal-evidence-constraints-v2-20261213"
CHAT = frozenset((
    "train-endpoints.jsonl", "train-first_color.jsonl",
    "train-majority.jsonl", "train-parity.jsonl",
))
DERIVED = frozenset((
    "evidence-endpoints.jsonl", "evidence-first_color.jsonl",
    "evidence-majority.jsonl", "evidence-parity.jsonl",
))


class VerificationRefusal(Exception):
    pass


def require(condition, code):
    if not condition:
        raise VerificationRefusal(code)


def git_blob_sha(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\\0" + raw).hexdigest()


def expected_source():
    try:
        data = PIN_PATH.read_bytes()
    except OSError as exc:
        raise VerificationRefusal("PIN_READ_UNAVAILABLE") from exc
    require(git_blob_sha(data) == PIN_GIT_BLOB, "PIN_SOURCE_CHANGED")
    try:
        doc = json.loads(data.decode("utf-8"),
                         object_pairs_hook=auditor.strict_pairs,
                         parse_constant=auditor.no_constant)
    except (UnicodeError, ValueError, auditor.AuditError) as exc:
        raise VerificationRefusal("PIN_JSON_INVALID") from exc
    require(doc.get("schema") == "lab.train.temporal-v2-sidecar-intake-audit.v1",
            "PIN_SCHEMA_CHANGED")
    require(doc.get("candidate_dir") == DIRECTORY, "PIN_CANDIDATE_CHANGED")
    files = doc.get("files")
    require(isinstance(files, list) and len(files) == 8, "PIN_FILES_INVALID")
    by_name = {}
    for f in files:
        require(isinstance(f, dict), "PIN_FILES_INVALID")
        name, sha, size = f.get("name"), f.get("sha256"), f.get("bytes")
        require(isinstance(name, str) and (name in CHAT or name in DERIVED)
                and name not in by_name and isinstance(sha, str)
                and re.fullmatch(r"[0-9a-f]{64}", sha) is not None
                and type(size) is int and size > 0, "PIN_FILES_INVALID")
        by_name[name] = (sha, size)
    require(set(by_name) == CHAT | DERIVED, "PIN_FILES_INCOMPLETE")
    args = doc.get("scope_args")
    require(isinstance(args, list) and len(args) == 18, "PIN_ARGS_INVALID")
    require(args[:2] == ["--candidate-dir", DIRECTORY], "PIN_ARGS_INVALID")
    pairs = args[2:]
    selected_chat, selected_derived = set(), {}
    for flag, val in zip(pairs[0::2], pairs[1::2]):
        if flag == "--chat-file":
            require(val in CHAT and val not in selected_chat, "PIN_ARGS_INVALID")
            selected_chat.add(val)
        elif flag == "--derived-file":
            require(isinstance(val, str) and "=" in val, "PIN_ARGS_INVALID")
            name, digest = val.split("=", 1)
            require(name in DERIVED and name not in selected_derived
                    and digest == by_name[name][0], "PIN_ARGS_INVALID")
            selected_derived[name] = digest
        else:
            raise VerificationRefusal("PIN_ARGS_INVALID")
    require(selected_chat == CHAT and set(selected_derived) == DERIVED,
            "PIN_ARGS_INCOMPLETE")
    return args, by_name


def verify():
    args, expected = expected_source()
    stdout = io.StringIO()
    with contextlib.redirect_stdout(stdout):
        rc = auditor.main(["--root", str(ROOT), *args])
    require(rc == 0, "SCOPED_AUDITOR_REFUSED")
    try:
        got = json.loads(stdout.getvalue())
    except (ValueError, UnicodeError) as exc:
        raise VerificationRefusal("AUDITOR_OUTPUT_INVALID") from exc
    require(got.get("schema") == "lab.train-candidate-census.v1"
            and got.get("status") == "observed"
            and got.get("scope") == "complete_explicit_candidate_dir_inventory"
            and got.get("candidate_dir") == DIRECTORY
            and got.get("candidate_admission") == "not_granted"
            and got.get("all_jsonl_classified") is True, "AUDITOR_STATUS_UNVERIFIED")
    require(got.get("file_count") == 4 and got.get("rows") == 1536,
            "CHAT_COUNTS_CHANGED")
    require(got.get("derived_nonchat_rows") == 768
            and got.get("classified_file_count") == 8,
            "DERIVED_COUNTS_CHANGED")
    chat, evidence = got.get("files"), got.get("derived_nonchat_files")
    require(isinstance(chat, list) and isinstance(evidence, list)
            and len(chat) == 4 and len(evidence) == 4, "INVENTORY_SHAPE_CHANGED")
    seen = set()
    for item in [*chat, *evidence]:
        require(isinstance(item, dict) and isinstance(item.get("path"), str),
                "INVENTORY_SHAPE_CHANGED")
        path = item["path"]
        require(path.startswith(DIRECTORY + "/"), "INVENTORY_OUTSIDE_SCOPE")
        name = path[len(DIRECTORY) + 1:]
        require(name not in seen and name in expected, "UNEXPECTED_JSONL")
        seen.add(name)
        sha, size = expected[name]
        require(item.get("sha256") == sha and item.get("bytes") == size,
                "SOURCE_BYTES_CHANGED")
        if name in DERIVED:
            require(item.get("classification") == "derived_nonchat_not_training",
                    "DERIVED_MISCLASSIFIED")
    require(seen == CHAT | DERIVED, "INVENTORY_INCOMPLETE")
    require(got.get("file_count") + len(evidence) == got["classified_file_count"],
            "INVENTORY_INTERNAL_MISMATCH")
    return {
        "schema": "lab.train.temporal-v2-scoped-ci.v1",
        "status": "verified_public_candidate_bytes_and_classification",
        "pin_source_git_blob": PIN_GIT_BLOB,
        "chat_files": 4, "chat_rows": 1536,
        "nonchat_evidence_files": 4, "nonchat_evidence_rows": 768,
        "changed_source": False, "candidate_admission": "not_granted",
        "quality": "not_checked", "private_eval": "not_checked",
    }


def main():
    try:
        result = verify()
    except (VerificationRefusal, auditor.AuditError) as exc:
        print(json.dumps({"schema": "lab.train.temporal-v2-scoped-ci.v1",
                          "status": "refused", "reason": str(exc),
                          "candidate_admission": "not_granted"}))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())

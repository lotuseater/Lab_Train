#!/usr/bin/env python3
"""Validate the public vision-data registry without admitting a dataset."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
from typing import Any


SCHEMA = "lab-train-vision-data-registry-v1"
ROLES = {"train_candidate", "evaluation_contract"}
MATERIALIZATIONS = {"complete", "contract_only"}


class RegistryError(ValueError):
    pass


def _relative_path(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value:
        raise RegistryError(f"{field}: expected non-empty path")
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or "." in path.parts:
        raise RegistryError(f"{field}: path must be normalized and relative")
    return value


def _hex(value: Any, length: int, field: str) -> str:
    if not isinstance(value, str) or len(value) != length:
        raise RegistryError(f"{field}: expected {length}-character hex digest")
    try:
        int(value, 16)
    except ValueError as exc:
        raise RegistryError(f"{field}: expected hex digest") from exc
    return value.lower()


def _git_blob_sha1(data: bytes) -> str:
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def _read(root: Path, relative: str, field: str) -> bytes:
    path = root / relative
    if not path.is_file():
        raise RegistryError(f"{field}: missing file {relative}")
    return path.read_bytes()


def validate_registry(document: Any, root: Path | None = None) -> dict[str, Any]:
    if not isinstance(document, dict) or document.get("schema") != SCHEMA:
        raise RegistryError(f"schema: expected {SCHEMA}")
    if document.get("repository") != "lotuseater/Lab_Train":
        raise RegistryError("repository: expected lotuseater/Lab_Train")
    entries = document.get("entries")
    if not isinstance(entries, list) or not entries:
        raise RegistryError("entries: expected non-empty list")

    ids: set[str] = set()
    roots: set[str] = set()
    train_payloads: set[str] = set()
    eval_paths: set[str] = set()
    checked_files = 0

    for index, entry in enumerate(entries):
        prefix = f"entries[{index}]"
        if not isinstance(entry, dict):
            raise RegistryError(f"{prefix}: expected object")
        entry_id = entry.get("id")
        if not isinstance(entry_id, str) or not entry_id:
            raise RegistryError(f"{prefix}.id: expected non-empty string")
        if entry_id in ids:
            raise RegistryError(f"{prefix}.id: duplicate {entry_id}")
        ids.add(entry_id)
        if not isinstance(entry.get("version"), int) or entry["version"] < 1:
            raise RegistryError(f"{prefix}.version: expected positive integer")
        if not isinstance(entry.get("owner"), str) or not entry["owner"].strip():
            raise RegistryError(f"{prefix}.owner: expected non-empty string")

        package_root = _relative_path(entry.get("path"), f"{prefix}.path")
        if any(
            package_root == prior
            or package_root.startswith(prior + "/")
            or prior.startswith(package_root + "/")
            for prior in roots
        ):
            raise RegistryError(f"{prefix}.path: duplicate or nested package {package_root}")
        roots.add(package_root)
        role = entry.get("role")
        if role not in ROLES:
            raise RegistryError(f"{prefix}.role: unsupported role")
        materialization = entry.get("materialization")
        if materialization not in MATERIALIZATIONS:
            raise RegistryError(f"{prefix}.materialization: unsupported value")
        if role == "train_candidate" and materialization != "complete":
            raise RegistryError(f"{prefix}: train candidate must be complete")

        manifest = entry.get("manifest")
        if not isinstance(manifest, dict):
            raise RegistryError(f"{prefix}.manifest: expected object")
        manifest_path = _relative_path(manifest.get("path"), f"{prefix}.manifest.path")
        manifest_sha = _hex(manifest.get("git_blob_sha1"), 40, f"{prefix}.manifest.git_blob_sha1")
        if not manifest_path.startswith(package_root + "/"):
            raise RegistryError(f"{prefix}.manifest.path: outside package")

        provenance = entry.get("provenance")
        if not isinstance(provenance, dict) or not provenance.get("kind"):
            raise RegistryError(f"{prefix}.provenance: missing kind")
        producer = _relative_path(provenance.get("producer"), f"{prefix}.provenance.producer")
        if not producer.startswith(package_root + "/"):
            raise RegistryError(f"{prefix}.provenance.producer: outside package")
        producer_sha = provenance.get("producer_sha256")
        if producer_sha is not None:
            producer_sha = _hex(producer_sha, 64, f"{prefix}.provenance.producer_sha256")

        rights = entry.get("rights")
        if not isinstance(rights, dict) or not isinstance(rights.get("training_allowed"), bool):
            raise RegistryError(f"{prefix}.rights: expected license and boolean training_allowed")
        license_id = rights.get("license")
        if not isinstance(license_id, str) or not license_id:
            raise RegistryError(f"{prefix}.rights.license: expected non-empty string")
        if license_id == "NOASSERTION" and rights["training_allowed"]:
            raise RegistryError(f"{prefix}.rights: NOASSERTION cannot authorize training")
        if role == "evaluation_contract" and rights["training_allowed"]:
            raise RegistryError(f"{prefix}: evaluation contract cannot authorize training")
        if rights["training_allowed"] and not isinstance(rights.get("license_source"), str):
            raise RegistryError(f"{prefix}.rights: training permission needs license_source")

        public_not_blind = entry.get("public_not_blind")
        if not isinstance(public_not_blind, bool):
            raise RegistryError(f"{prefix}.public_not_blind: expected boolean")
        if role == "evaluation_contract" and public_not_blind:
            raise RegistryError(f"{prefix}: evaluation contract cannot be public_not_blind")

        split = entry.get("split")
        if not isinstance(split, dict) or not split.get("unit") or split.get("scene_disjoint") is not True:
            raise RegistryError(f"{prefix}.split: require unit and scene_disjoint=true")
        if role == "evaluation_contract" and split["unit"] != "scene_id":
            raise RegistryError(f"{prefix}.split.unit: evaluation contract requires scene_id")
        if not isinstance(split.get("rule"), str) or not split["rule"].strip():
            raise RegistryError(f"{prefix}.split.rule: expected non-empty string")

        payloads = entry.get("payloads")
        if not isinstance(payloads, list):
            raise RegistryError(f"{prefix}.payloads: expected list")
        if role == "train_candidate" and not payloads:
            raise RegistryError(f"{prefix}.payloads: training candidate needs payload")
        if role == "evaluation_contract" and materialization == "contract_only" and payloads:
            raise RegistryError(f"{prefix}.payloads: contract-only entry must have none")

        local_payloads: set[str] = set()
        for payload_index, payload in enumerate(payloads):
            pp = f"{prefix}.payloads[{payload_index}]"
            if not isinstance(payload, dict):
                raise RegistryError(f"{pp}: expected object")
            payload_path = _relative_path(payload.get("path"), f"{pp}.path")
            payload_sha = _hex(payload.get("sha256"), 64, f"{pp}.sha256")
            if not payload_path.startswith(package_root + "/"):
                raise RegistryError(f"{pp}.path: outside package")
            if payload_path in local_payloads:
                raise RegistryError(f"{pp}.path: duplicate")
            local_payloads.add(payload_path)
            if role == "train_candidate":
                train_payloads.add(payload_path)
            if root is not None:
                data = _read(root, payload_path, f"{pp}.path")
                if hashlib.sha256(data).hexdigest() != payload_sha:
                    raise RegistryError(f"{pp}.sha256: byte mismatch")
                checked_files += 1

        if role == "evaluation_contract":
            eval_paths.add(package_root)
            eval_paths.add(manifest_path)
            eval_paths.add(producer)
        if root is not None:
            manifest_data = _read(root, manifest_path, f"{prefix}.manifest.path")
            if _git_blob_sha1(manifest_data) != manifest_sha:
                raise RegistryError(f"{prefix}.manifest.git_blob_sha1: byte mismatch")
            checked_files += 1
            producer_data = _read(root, producer, f"{prefix}.provenance.producer")
            if producer_sha is not None and hashlib.sha256(producer_data).hexdigest() != producer_sha:
                raise RegistryError(f"{prefix}.provenance.producer_sha256: byte mismatch")
            checked_files += 1

    for payload_path in train_payloads:
        if any(payload_path == path or payload_path.startswith(path + "/") for path in eval_paths):
            raise RegistryError(f"training payload overlaps evaluation contract: {payload_path}")

    return {
        "schema": SCHEMA,
        "entries": len(entries),
        "training_candidates": sum(e["role"] == "train_candidate" for e in entries),
        "evaluation_contracts": sum(e["role"] == "evaluation_contract" for e in entries),
        "training_allowed": sum(bool(e["rights"]["training_allowed"]) for e in entries),
        "checked_files": checked_files,
        "status": "valid",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("registry", type=Path)
    parser.add_argument("--root", type=Path)
    args = parser.parse_args()
    try:
        document = json.loads(args.registry.read_text(encoding="utf-8"))
        report = validate_registry(document, args.root)
    except (OSError, json.JSONDecodeError, RegistryError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


from __future__ import annotations

import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_registry import RegistryError, validate_registry


def blob_sha(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


class RegistryTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        package = self.root / "candidates" / "train"
        package.mkdir(parents=True)
        self.manifest = b'{"schema":"fixture-v1"}\n'
        self.producer = b"print('fixture')\n"
        self.payload = b'{"group":"scene-1"}\n'
        self.license_source = b"CC0-1.0 applies to the version-1 fixture payload.\n"
        (package / "manifest.json").write_bytes(self.manifest)
        (package / "producer.py").write_bytes(self.producer)
        (package / "train.jsonl").write_bytes(self.payload)
        (package / "LICENSE").write_bytes(self.license_source)
        (package / "EMPTY-LICENSE").write_bytes(b"")
        eval_package = self.root / "candidates" / "eval"
        eval_package.mkdir(parents=True)
        (eval_package / "contract.py").write_bytes(b"# v2\n")
        self.document = {
            "schema": "lab-train-vision-data-registry-v1",
            "repository": "lotuseater/Lab_Train",
            "entries": [
                {
                    "id": "train-v1",
                    "version": 1,
                    "owner": "owner",
                    "path": "candidates/train",
                    "role": "train_candidate",
                    "materialization": "complete",
                    "manifest": {
                        "path": "candidates/train/manifest.json",
                        "git_blob_sha1": blob_sha(self.manifest),
                    },
                    "provenance": {
                        "kind": "original_synthetic",
                        "producer": "candidates/train/producer.py",
                        "producer_sha256": hashlib.sha256(self.producer).hexdigest(),
                    },
                    "rights": {
                        "license": "NOASSERTION",
                        "training_allowed": False,
                        "note": "fixture",
                    },
                    "split": {
                        "unit": "group",
                        "scene_disjoint": True,
                        "rule": "group together",
                    },
                    "payloads": [
                        {
                            "path": "candidates/train/train.jsonl",
                            "sha256": hashlib.sha256(self.payload).hexdigest(),
                        }
                    ],
                    "public_not_blind": True,
                    "readiness": "blocked_rights",
                },
                {
                    "id": "eval-v2",
                    "version": 2,
                    "owner": "owner",
                    "path": "candidates/eval",
                    "role": "evaluation_contract",
                    "materialization": "contract_only",
                    "manifest": {
                        "path": "candidates/eval/contract.py",
                        "git_blob_sha1": blob_sha(b"# v2\n"),
                    },
                    "provenance": {
                        "kind": "public_safe_contract",
                        "producer": "candidates/eval/contract.py",
                        "producer_sha256": None,
                    },
                    "rights": {
                        "license": "NOASSERTION",
                        "training_allowed": False,
                        "note": "fixture",
                    },
                    "split": {
                        "unit": "scene_id",
                        "scene_disjoint": True,
                        "rule": "never train",
                    },
                    "payloads": [],
                    "public_not_blind": False,
                    "readiness": "awaiting_owner_materialization",
                },
            ],
        }

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_valid_registry_and_bytes(self) -> None:
        report = validate_registry(self.document, self.root)
        self.assertEqual(report["status"], "valid")
        self.assertEqual(report["checked_files"], 5)
        self.assertEqual(report["training_allowed"], 0)

    def test_unknown_license_cannot_allow_training(self) -> None:
        doc = copy.deepcopy(self.document)
        doc["entries"][0]["rights"]["training_allowed"] = True
        with self.assertRaisesRegex(RegistryError, "NOASSERTION"):
            validate_registry(doc)

    def test_evaluation_contract_cannot_allow_training(self) -> None:
        doc = copy.deepcopy(self.document)
        doc["entries"][1]["rights"].update(license="CC0-1.0", training_allowed=True)
        with self.assertRaisesRegex(RegistryError, "evaluation contract"):
            validate_registry(doc)

    def test_evaluation_requires_scene_id_split(self) -> None:
        doc = copy.deepcopy(self.document)
        doc["entries"][1]["split"]["unit"] = "row"
        with self.assertRaisesRegex(RegistryError, "scene_id"):
            validate_registry(doc)

    def test_contract_only_has_no_payloads(self) -> None:
        doc = copy.deepcopy(self.document)
        doc["entries"][1]["payloads"] = [
            {"path": "candidates/eval/secret.jpg", "sha256": "0" * 64}
        ]
        with self.assertRaisesRegex(RegistryError, "must have none"):
            validate_registry(doc)

    def test_manifest_blob_mismatch(self) -> None:
        doc = copy.deepcopy(self.document)
        doc["entries"][0]["manifest"]["git_blob_sha1"] = "0" * 40
        with self.assertRaisesRegex(RegistryError, "byte mismatch"):
            validate_registry(doc, self.root)

    def test_payload_digest_mismatch(self) -> None:
        doc = copy.deepcopy(self.document)
        doc["entries"][0]["payloads"][0]["sha256"] = "0" * 64
        with self.assertRaisesRegex(RegistryError, "byte mismatch"):
            validate_registry(doc, self.root)

    def test_rejects_path_traversal(self) -> None:
        doc = copy.deepcopy(self.document)
        doc["entries"][0]["payloads"][0]["path"] = "../secret"
        with self.assertRaisesRegex(RegistryError, "normalized and relative"):
            validate_registry(doc)

    def test_duplicate_id(self) -> None:
        doc = copy.deepcopy(self.document)
        doc["entries"][1]["id"] = "train-v1"
        with self.assertRaisesRegex(RegistryError, "duplicate"):
            validate_registry(doc)

    def test_rejects_nested_package_roots(self) -> None:
        doc = copy.deepcopy(self.document)
        doc["entries"][1]["path"] = "candidates/train/eval"
        with self.assertRaisesRegex(RegistryError, "nested package"):
            validate_registry(doc)

    def test_training_permission_needs_license_source(self) -> None:
        doc = copy.deepcopy(self.document)
        doc["entries"][0]["rights"].update(license="CC0-1.0", training_allowed=True)
        with self.assertRaisesRegex(RegistryError, "license_source"):
            validate_registry(doc)

    def test_training_permission_rejects_blank_license_source(self) -> None:
        doc = copy.deepcopy(self.document)
        doc["entries"][0]["rights"].update(
            license="CC0-1.0", training_allowed=True, license_source=""
        )
        with self.assertRaisesRegex(RegistryError, "pinned artifact object"):
            validate_registry(doc, self.root)

    def test_training_permission_accepts_checked_pinned_source(self) -> None:
        doc = copy.deepcopy(self.document)
        entry = doc["entries"][0]
        entry["rights"].update(
            license="CC0-1.0",
            training_allowed=True,
            license_source={
                "kind": "repository_file",
                "path": "candidates/train/LICENSE",
                "git_blob_sha1": blob_sha(self.license_source),
                "version": 1,
                "manifest_git_blob_sha1": entry["manifest"]["git_blob_sha1"],
                "payloads_sha256": [entry["payloads"][0]["sha256"]],
            },
        )
        report = validate_registry(doc, self.root)
        self.assertEqual(report["training_allowed"], 1)
        self.assertEqual(report["checked_files"], 6)

    def test_training_permission_rejects_empty_pinned_artifact(self) -> None:
        doc = copy.deepcopy(self.document)
        entry = doc["entries"][0]
        entry["rights"].update(
            license="CC0-1.0",
            training_allowed=True,
            license_source={
                "kind": "repository_file",
                "path": "candidates/train/EMPTY-LICENSE",
                "git_blob_sha1": blob_sha(b""),
                "version": 1,
                "manifest_git_blob_sha1": entry["manifest"]["git_blob_sha1"],
                "payloads_sha256": [entry["payloads"][0]["sha256"]],
            },
        )
        with self.assertRaisesRegex(RegistryError, "substantive text"):
            validate_registry(doc, self.root)

    def test_training_permission_source_must_bind_current_payloads(self) -> None:
        doc = copy.deepcopy(self.document)
        entry = doc["entries"][0]
        entry["rights"].update(
            license="CC0-1.0",
            training_allowed=True,
            license_source={
                "kind": "repository_file",
                "path": "candidates/train/LICENSE",
                "git_blob_sha1": blob_sha(self.license_source),
                "version": 1,
                "manifest_git_blob_sha1": entry["manifest"]["git_blob_sha1"],
                "payloads_sha256": ["0" * 64],
            },
        )
        with self.assertRaisesRegex(RegistryError, "does not bind current payloads"):
            validate_registry(doc, self.root)


if __name__ == "__main__":
    unittest.main()


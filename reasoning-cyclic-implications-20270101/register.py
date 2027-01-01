"""Stage an explicitly pinned Native bank and print its formal-run input arguments."""
from argparse import ArgumentParser
import json
from pathlib import Path

from build import digest

DATA = Path(__file__).resolve().parent / "data"


def stage(parent, out, arm):
    manifest = json.loads((DATA / "MANIFEST.json").read_text())
    specs = manifest["registration"]
    base = (parent / "train.jsonl.gz").read_bytes()
    base_sha = manifest["baseline_inputs"][specs["parent_train"]]["sha256"]
    if digest(base) != base_sha:
        raise ValueError("expanded parent TRAIN SHA-256 differs")
    if arm == "cyclic":
        addon = (DATA / specs["append_train"]).read_bytes()
        if digest(addon) != manifest["files"][specs["append_train"]]["sha256"]:
            raise ValueError("cyclic TRAIN SHA-256 differs")
        base += addon
        if digest(base) != specs["composed_train_sha256"]:
            raise ValueError("composed TRAIN SHA-256 differs")
    if out.resolve().is_relative_to(parent.resolve()) or out.resolve().is_relative_to(DATA.resolve()):
        raise ValueError("stage in a directory outside the source banks")
    sources = {name: (parent / name).resolve() for name in specs["scoring_sha256"]}
    sources["held_cyclic.jsonl.gz"] = (DATA / "held/formal-key.jsonl.gz").resolve()
    for file in sources.values():
        if not file.is_file():
            raise ValueError(f"missing scoring file {file}")
    out.mkdir(parents=True, exist_ok=False)
    (out / "train.jsonl.gz").write_bytes(base)
    for name, file in sources.items():
        # Original held blobs remain in their original bank. Native validates the
        # pinned scoring hashes when a future authorized experiment reads them.
        (out / name).symlink_to(file)
    pins = {"train.jsonl.gz": digest(base), **specs["scoring_sha256"]}
    digests = ",".join(f"{name.removesuffix('.jsonl.gz')}={sha}" for name, sha in pins.items())
    return ["--bank", str(out.resolve()), "--digests", digests, "--arch", "typed", "--logic-targets", "exact"]


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--parent", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--arm", choices=("control", "cyclic"), required=True)
    args = parser.parse_args()
    print(json.dumps(stage(args.parent, args.out, args.arm)))

"""Check original calibration and prompts-only readers before tower inference."""
import importlib.util
from pathlib import Path
import sys

import torch

spec = importlib.util.spec_from_file_location("blind", Path(__file__).with_name("predict-qwen-gate.py"))
blind = importlib.util.module_from_spec(spec)
spec.loader.exec_module(blind)
root = blind.calibration.CAL
frames = Path(sys.argv[1])
torch.set_num_threads(2)
_, prompts, _, *reference = blind.calibration.held.read_inputs(
    frames, home=root, split="calibration", asset_pin=blind.calibration.ASSETS, views=96, rows=768)
actual_prompts, actual = blind.read_prompts(
    root / "data/calibration/inputs.jsonl.gz",
    "920e74923584c8d1b44c7c93d68853ab4e863a94edeec504118c5a825b08124d", frames)
assert prompts == actual_prompts and reference[:2] == list(actual[:2])
assert all(torch.equal(a, b) for a, b in zip(reference[2:], actual[2:], strict=True))
print("prompt order, decoded RGB and marker tensors identical")

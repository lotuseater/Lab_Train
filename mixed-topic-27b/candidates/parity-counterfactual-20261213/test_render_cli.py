"""Independent integration checks of the frozen public parity candidate; no model calls."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parent
DATA_SHA = "b15f38fdefccad56b995e46f77f847c8dd0857b9db67dac9f1f4bf0f5e5dc96d"
SEED = "3122026"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def main():
    checks = 0
    def check(condition):
        nonlocal checks
        if not condition:
            raise AssertionError("integration check failed")
        checks += 1
    def run(script, args, ok=True):
        start = time.perf_counter()
        p = subprocess.run(["node", str(ROOT / script), *map(str, args)], capture_output=True, timeout=15)
        check((p.returncode == 0) == ok)
        return time.perf_counter() - start
    with tempfile.TemporaryDirectory(prefix="parity-render-test-") as tmp:
        d = Path(tmp)
        data = d / "source.jsonl"
        timings = {"generate_seconds": run("generate.mjs", [data])}
        check(sha(data) == DATA_SHA)
        rows = load(data)
        source = {r["id"]: r for r in rows}
        check(len(rows) == len(source) == 768)
        outputs = {}
        for target in ("answer", "worked_response"):
            out = d / target
            timings[target + "_seconds"] = run("render-preview.mjs", [data, target, SEED, out])
            messages = load(out / "messages.jsonl")
            idx = json.loads((out / "index.json").read_text())
            check(idx["source_sha256"] == DATA_SHA and idx["target"] == target)
            check(len(messages) == len(idx["rows"]) == 768)
            check(len({r["id"] for r in idx["rows"]}) == 768)
            for i, (msg, meta) in enumerate(zip(messages, idx["rows"])):
                row = source[meta["id"]]
                check(meta["row"] == i)
                check(msg == {"messages": [{"role": "user", "content": row["prompt"]}, {"role": "assistant", "content": row[target]}]})
            outputs[target] = (messages, idx)
        check(outputs["answer"][1]["rows"] == outputs["worked_response"][1]["rows"])
        repeated = d / "repeat"
        run("render-preview.mjs", [data, "answer", SEED, repeated])
        check(sha(repeated / "messages.jsonl") == sha(d / "answer/messages.jsonl"))
        check(sha(repeated / "index.json") == sha(d / "answer/index.json"))
        existing = d / "answer"
        original = sha(existing / "messages.jsonl")
        run("render-preview.mjs", [data, "answer", SEED, existing], False)
        check(sha(existing / "messages.jsonl") == original)
        wrong = d / "wrong.jsonl"
        wrong.write_bytes(data.read_bytes() + b"\n")
        for i, args in enumerate(([wrong, "answer", SEED], [data, "both", SEED], [data, "answer", "0"], [data, "answer", "NaN"], [data, "answer", "4294967296"])):
            out = d / f"bad-{i}"
            run("render-preview.mjs", [*args, out], False)
            check(not out.exists())
        by_lang = {}
        for lang in ("en", "uk"):
            subset = [r for r in rows if r["lang"] == lang]
            by_lang[lang] = {"examples": len(subset), "answer_utf8_bytes": sum(len(r["answer"].encode()) for r in subset), "worked_utf8_bytes": sum(len(r["worked_response"].encode()) for r in subset), "answer_codepoints": sum(len(r["answer"]) for r in subset), "worked_codepoints": sum(len(r["worked_response"]) for r in subset)}
        print(json.dumps({"checks": checks, "negative_cli_cases": 6, "node_version": subprocess.check_output(["node", "--version"], text=True).strip(), "timings": timings, "target_cost_by_language": by_lang, "answer_message_file_sha256": original, "worked_message_file_sha256": sha(d / "worked_response/messages.jsonl"), "limitations": "UTF-8 bytes and Unicode codepoints are not tokenizer tokens or GPU costs; local subprocess timing is not a Lab runtime benchmark."}, indent=2))


if __name__ == "__main__":
    main()

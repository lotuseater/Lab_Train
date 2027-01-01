"""Extract open-picture predictions without reading targets or fitting anything."""
import argparse
import hashlib
import json
from pathlib import Path
import re

SHA = re.compile(r"[0-9a-f]{64}")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(value):
    require(isinstance(value, str) and SHA.fullmatch(value), "malformed SHA-256")
    return value


def json_object(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, "duplicate JSON field")
        obj[key] = value
    return obj


def decode(raw):
    return json.loads(raw, object_pairs_hook=json_object)


def pair(value, low, high):
    require(isinstance(value, list) and len(value) == 2 and
            all(type(v) is int and low <= v <= high for v in value), "invalid coordinate")
    return value


def round_anchor(anchor, size):
    whole, remainder = divmod(anchor * (size - 1), 1000)
    return whole + int(remainder > 500 or (remainder == 500 and whole % 2 == 1))


def wrap_frame(frame):
    side = frame["side"]
    require(type(side) is int and 1 <= side <= 16384, "invalid square side")
    width, height = pair(frame["size"], 1, 32768)
    fitted = pair(frame["fitted_size"], 1, side)
    offset = pair(frame["offset"], 0, side - 1)
    require(all(o + f <= side for o, f in zip(offset, fitted, strict=True)), "crop exceeds square frame")
    anchor = pair(frame["source_anchor"], 0, 1000)
    square = pair(frame["square_anchor"], 0, side - 1)
    point = [round_anchor(v, n) for v, n in zip(anchor, (width, height), strict=True)]
    mapped = [o + (2 * p + 1) * f // (2 * n)
              for p, f, n, o in zip(point, fitted, (width, height), offset, strict=True)]
    require(mapped == square, "square anchor disagrees with decoded geometry")
    return {"png_sha256": pin(frame["sha256"]), "point_px": point, "source_size": [width, height],
            "square_side": side, "fitted_size": fitted, "offset": offset}


def checked_answer(text, grid):
    try:
        answer = decode(text)
    except (ValueError, TypeError):
        return None
    if not isinstance(answer, dict):
        return None
    if set(answer) == {"status"} and answer["status"] in ("target_absent", "ambiguous_target"):
        return answer
    if set(answer) != {"status", "runs"} or answer["status"] != "outlined":
        return None
    runs, total = answer["runs"], grid * grid
    if not isinstance(runs, list) or not 2 <= len(runs) <= total + 1:
        return None
    if not all(type(n) is int and (0 if i == 0 else 1) <= n <= total
               for i, n in enumerate(runs)) or sum(runs) != total:
        return None
    return answer


def extract(raw, sha, manifest_sha):
    require(hashlib.sha256(raw).hexdigest() == pin(sha), "result digest mismatch")
    envelope = decode(raw)
    source = None
    if envelope.get("schema") == "lab-native-receipt.v1":
        source = envelope.get("source_revision")
        envelope = decode(envelope["result"]) if isinstance(envelope["result"], str) else envelope["result"]
    identity = envelope["picture_stream"]["open_identity"]
    require(identity["manifest_sha256"] == pin(manifest_sha), "open pack digest mismatch")
    grid = identity["grid"]
    require(type(grid) is int and grid in (24, 48, 64)
            and identity["format"] == "rle-row-major-background-first-v1", "unsupported mask format")
    parsed = {}
    row_keys = {}
    for arm in ("normal", "none"):
        parsed[arm] = []
        row_keys[arm] = {}
        for row in envelope["picture_open_rows"][arm]:
            name = row["id"]
            require(isinstance(name, str) and name and name not in row_keys[arm], "missing or duplicate row ID")
            frame = wrap_frame(row["image_frame"])
            row_keys[arm][name] = frame
            text, stop = row["text"], row["stop"]
            require(isinstance(text, str) and stop in ("eos", "token_cap", "visual_placeholder"), "bad generation record")
            require(type(row["valid"]) is bool and type(row["complete_with_eos"]) is bool, "bad validity type")
            answer = checked_answer(text, grid)
            # Preserve the model's malformed output or truncation separately from an explicit absence.
            require(row["complete_with_eos"] == (row["valid"] and stop == "eos"), "inconsistent completion")
            if not row["complete_with_eos"]:
                state = "incomplete" if stop != "eos" else "malformed"
                answer = None
            else:
                require(answer is not None, "model marked invalid JSON as complete")
                state = answer["status"]
            parsed[arm].append({"id": name, "state": state, "stop": stop, "answer": answer,
                                "grid_size": grid, **frame})
    require(row_keys["normal"] and row_keys["normal"] == row_keys["none"], "image/no-image rows do not match")
    return {"result_sha256": sha, "open_manifest_sha256": manifest_sha,
            "source_revision": source, "readings": parsed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--result-sha256", required=True)
    parser.add_argument("--manifest-sha256", required=True)
    args = parser.parse_args()
    packet = extract(args.result.read_bytes(), args.result_sha256, args.manifest_sha256)
    data = (json.dumps(packet, sort_keys=True, allow_nan=False) + "\n").encode()
    with args.output.open("xb") as output:
        output.write(data)
    print(json.dumps({"rows_per_reading": len(packet["readings"]["normal"]),
                      "prediction_sha256": hashlib.sha256(data).hexdigest()}))


if __name__ == "__main__":
    main()

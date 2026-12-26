"""Auxiliary raw-output diagnostics. Never replaces frozen panel scores."""
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
PANELS = {"retention": "civil-general-retention-20261226",
          "anchor": "civil-anchored-order-eval-20261226"}
REASONS = {"eos", "delimiter", "length", "other", "unknown"}
MAX_CHARS = 65536
MAX_WORDS = 256


def verify_sources():
    for line in (ROOT / "SOURCES.tsv").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        path, expected = line.split("\t")
        data = (ROOT.parent.parent / path).read_bytes()
        actual = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        if actual != expected:
            raise ValueError(f"frozen source mismatch: {path}")


def strict_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON key")
        out[key] = value
    return out


def reject_constant(x):
    raise ValueError(f"nonfinite JSON constant: {x}")


DECODER = json.JSONDecoder(object_pairs_hook=strict_object,
                           parse_constant=reject_constant)


def text_atom(text, canonical):
    """Choose longest valid whitespace-delimited prefix, independent of gold."""
    text = text.lstrip()
    if len(text) > MAX_CHARS:
        return None, text
    words = list(re.finditer(r"\S+", text))
    if len(words) > MAX_WORDS:
        return None, text
    for token in reversed(words):
        end = token.end()
        value = canonical(text[:end])
        if value is not None:
            return value, text[end:]
    return None, text


def json_atom(text, normalize):
    """Decode one schema-valid JSON value; preserve raw trailing content."""
    text = text.lstrip(" \t\n\r")
    try:
        raw, end = DECODER.raw_decode(text)
        value = normalize(raw)
    except (ValueError, TypeError, RecursionError):
        return None, text
    return value, text[end:]


def classify(text, reason, gold, atom, full, whitespace=None):
    """full: frozen whole-answer booleans, supplied independently of prefix scan."""
    if not isinstance(text, str) or not isinstance(reason, str) or reason not in REASONS:
        raise ValueError("invalid output or finish_reason")
    result = dict(full, finish_reason=reason, clean_stop=reason in {"eos", "delimiter"},
                  length_stop=reason == "length", first_valid=False, first_correct=False,
                  tail="none", content="unparsed", valid_atoms=0)
    blank = lambda s: not s.strip(whitespace)
    if blank(text):
        result["content"] = "empty"
        return result
    if len(text) > MAX_CHARS:
        result["content"] = "audit_limit"
        return result
    first, tail = atom(text)
    if first is None:
        return result
    result.update(first_valid=True, first_correct=first == gold, valid_atoms=1)
    if blank(tail):
        result["content"] = "single"
        return result
    conflict = unknown = False
    while not blank(tail):
        # Do not quietly accept concatenated JSON values or discard unknown text.
        if not (tail[0].isspace() if whitespace is None else tail[0] in whitespace):
            unknown = True
            break
        other, rest = atom(tail)
        if other is None or len(rest) >= len(tail):
            unknown = True
            break
        result["valid_atoms"] += 1
        conflict |= other != first
        tail = rest
    result["tail"] = ("conflict_and_unparsed" if conflict and unknown else
                      "unparsed" if unknown else "conflict" if conflict else "repeat")
    result["content"] = "multiple_or_trailing"
    return result


class Panel:
    """One adapter per process: existing source modules use nonqualified imports."""
    def __init__(self, name):
        self.name = name
        self.path = ROOT.parent / PANELS[name]
        sys.path.insert(0, str(self.path))
        import build
        import score
        self.build, self.score = build, score
        if Path(build.__file__).parent != self.path or Path(score.__file__).parent != self.path:
            raise RuntimeError("use one adapter per process")
        if name == "retention":
            import score_dual
            import score_triple
            self.v1, self.v2 = score_dual, score_triple
            score_triple.verify_sources()
            self.old, self.extra = score_dual.alias_map(), score_triple.extension_map()

    def rows(self, splits):
        rows = []
        for split in splits:
            with gzip.open(self.path / f"{split}.jsonl.gz", "rt", encoding="utf-8") as f:
                rows.extend(json.loads(line) for line in f)
        if not all(r["eval_only"] for r in rows) or len({r["id"] for r in rows}) != len(rows):
            raise ValueError("unexpected panel schema")
        return rows

    def canonical(self, row, text):
        return self.v2.canonical(row, text, self.old, self.extra)

    def judge(self, row, text, reason):
        if not isinstance(text, str) or not isinstance(reason, str) or reason not in REASONS:
            raise ValueError("invalid prediction")
        if len(text) > MAX_CHARS:
            # Explicitly refuse oversized inputs rather than scoring them as incorrect.
            raise ValueError("output exceeds audit limit")
        if self.name == "retention":
            gold = self.canonical(row, row["answer"])
            v1 = self.v1.canonical(row, text, self.old)
            v2 = self.canonical(row, text)
            full = {"strict_whole": self.score.exact([row], {row["id"]: text})[row["id"]],
                    "v1_whole": v1 == gold, "v2_whole": v2 == gold}
            atom = lambda s: text_atom(s, lambda t: self.canonical(row, t))
            if ((full["strict_whole"] and not full["v1_whole"]) or
                    (full["v1_whole"] and not full["v2_whole"])):
                raise ValueError("frozen whole-score nesting violated")
        else:
            normalize = lambda x: self.score.normalized(row, x)
            gold = normalize(row["gold"])
            atom = lambda s: json_atom(s, normalize)
            try:
                value = DECODER.decode(text.strip(" \t\r\n"))
                whole = normalize(value)
            except (ValueError, TypeError, RecursionError):
                whole = None
            full = {"schema_valid_whole": whole is not None,
                    "structured_whole": whole == gold}
        if gold is None:
            raise ValueError("unrecognized gold")
        if self.name == "retention" and len(text.split()) > MAX_WORDS:
            raise ValueError("output exceeds retention token audit limit")
        result = classify(text, reason, gold, atom, full,
                          None if self.name == "retention" else " \t\n\r")
        whole_correct = full["v2_whole"] if self.name == "retention" else full["structured_whole"]
        result["whole_correct_and_clean"] = whole_correct and result["clean_stop"]
        result["first_correct_and_clean"] = result["first_correct"] and result["clean_stop"]
        return result

    def gold_text(self, row):
        return row["answer"] if self.name == "retention" else row["response"]

    def wrong_texts(self, rows):
        """Contrasting valid answers, not arbitrary unparseable strings."""
        if self.name == "retention":
            table = {(r["group_id"], r["language"], r["question"], r["world"]): r
                     for r in rows}
            out = {}
            for r in rows:
                key = (r["group_id"], r["language"], r["question"],
                       "base" if r["world"] == "changed" else "changed")
                wrong = table[key]["answer"]
                if self.canonical(r, wrong) == self.canonical(r, r["answer"]):
                    # Find a recognized wrong atom without assuming every twin flips.
                    g, l = r["group_id"], r["language"]
                    alternatives = list(self.old.get((g,l), {}))
                    alternatives += ["0","1","00:00","01:00"]
                    wrong = next((x for x in alternatives if self.canonical(r,x) is not None
                                  and self.canonical(r,x) != self.canonical(r,r["answer"])), None)
                if wrong is None:
                    raise ValueError("no wrong atom")
                out[r["id"]] = wrong
            return out
        out = {}
        for r in rows:
            gold = r["gold"]
            if r["task"] == "anchor":
                wrong = gold[::-1]
            elif r["task"] in {"alternatives", "certain"}:
                wrong = [] if gold else [list(self.score.CASE[r["group"]]["codes"][:2])]
            else:
                wrong = next(x for x in ("certain","excluded","possible") if x != gold)
            assert self.score.normalized(r, wrong) != self.score.normalized(r, gold)
            out[r["id"]] = json.dumps(wrong,ensure_ascii=False,separators=(",",":"))
        return out


def read_predictions(path, rows):
    out = {}
    ids = {r["id"] for r in rows}
    with open(path, encoding="utf-8") as f:
        for line in f:
            r = DECODER.decode(line.strip())
            if (not isinstance(r, dict) or set(r) != {"id","output","finish_reason"}
                or not isinstance(r["id"],str) or r["id"] not in ids or r["id"] in out
                or not isinstance(r["output"],str) or not isinstance(r["finish_reason"],str)
                or r["finish_reason"] not in REASONS):
                raise ValueError("bad prediction schema, duplicate or unknown id")
            out[r["id"]] = r
    if set(out) != ids:
        raise ValueError("missing prediction IDs; coverage must be explicit")
    return out


def summarize(items):
    counts = Counter(total=len(items))
    for r in items:
        counts.update(k for k,v in r.items() if v is True)
        for k in ("finish_reason","content","tail"):
            counts[f"{k}:{r[k]}"] += 1
    # Include zero-valued booleans for comparability.
    for k in items[0]:
        if isinstance(items[0][k],bool):
            counts.setdefault(k,0)
    return dict(sorted(counts.items()))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--panel", choices=PANELS, required=True)
    p.add_argument("--split", choices=("dev","test"), required=True)
    p.add_argument("predictions")
    args = p.parse_args()
    verify_sources()
    panel = Panel(args.panel)
    rows = panel.rows([args.split])
    pred = read_predictions(args.predictions, rows)
    results = []
    by_language = defaultdict(list)
    for r in rows:
        x = pred[r["id"]]
        result = panel.judge(r,x["output"],x["finish_reason"])
        results.append(result)
        by_language[r["language"]].append(result)
    print(json.dumps(dict(panel=args.panel,split=args.split,
          overall=summarize(results),by_language={k:summarize(v) for k,v in by_language.items()}),
          indent=2,sort_keys=True))


if __name__ == "__main__":
    main()

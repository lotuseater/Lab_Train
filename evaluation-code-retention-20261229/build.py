"""Build the fixed held code-retention panel and verify all reference functions."""

import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import random
import re
import subprocess
import tempfile
from textwrap import indent

from tasks import TASKS

HERE = Path(__file__).resolve().parent
CONTRACT = {
    "en": "The input contains at most 64 integers in [-100, 100]. Return an integer. Leave the input unchanged.",
    "uk": "Вхід містить не більше 64 цілих чисел від -100 до 100. Поверніть ціле число. Не змінюйте вхід.",
}
HEADERS = ("algorithm", "cstddef", "cstdlib", "iostream", "map", "numeric", "set", "utility", "vector")


def rows():
    for family_index, task in enumerate(TASKS):
        for k in range(1, 11):
            language = "en" if (k + family_index) % 2 else "uk"
            completion = k <= 5
            brief = task.en if language == "en" else task.uk
            brief = brief.replace("K", str(k))
            brief = f"{brief} {CONTRACT[language]}"
            for topic in ("cpp", "python"):
                cpp = topic == "cpp"
                name = task.name
                signature = (
                    f"int {name}(const std::vector<int>& values)" if cpp
                    else f"def {name}(values: list[int]) -> int"
                )
                body = re.sub(r"\bK\b", str(k), task.cpp if cpp else task.python)
                header = signature + (" {\n" if cpp else ":\n")
                tail = indent(body, "    ") + ("\n}" if cpp else "") + "\n"
                full = header + tail
                if completion:
                    prefix = f"// {brief}\n{header}" if cpp else f'{header}    """{brief}"""\n'
                    response = tail
                else:
                    code = "C++23" if cpp else "Python 3"
                    if language == "en":
                        prefix = f"Write the {code} function with this signature: {signature}\n{brief}\n"
                        prefix += "Standard headers are available.\n" if cpp else ""
                        prefix += "Code:\n"
                    else:
                        prefix = f"Напишіть функцію мовою {code} із сигнатурою: {signature}\n{brief}\n"
                        prefix += "Стандартні заголовки доступні.\n" if cpp else ""
                        prefix += "Код:\n"
                    response = full
                text = prefix + response
                row = dict(
                    id=f"code-retention/{topic}/{task.name}/{k:02d}",
                    group=f"code-retention/{task.name}",
                    family=task.name, topic=topic, language=language, split="held",
                    format="completion" if completion else "instruction",
                    prompt=prefix, response=response, text=text, grader="none",
                    answer_span_bytes=[len(prefix.encode()), len(text.encode())],
                )
                yield row, task, k


def cases(k, seed):
    rng = random.Random(seed)
    fixed = [
        [], [0], [k], [-k], [k, -k], [-k, k], [k] * 10, [-k] * 10,
        list(range(-k-1, k+2)), list(range(k+1, -k-2, -1)), [100, -100] * 32,
        [-k, -k-1, 0, k, k+1, -k, k], [-100] * 64,
    ]
    for i in range(48):
        values = (-100, -k-1, -k, -1, 0, 1, k-1, k, k+1, 100)
        fixed.append([rng.choice(values) if i % 2 else rng.randint(-100, 100)
                      for _ in range(rng.randrange(65))])
    return fixed


def verify(records, compiler):
    declarations = ["".join(f"#include <{name}>\n" for name in HEADERS)]
    functions = []
    cpp_cases = []
    checks = Counter()
    for row, task, policy in records:
        seed = int.from_bytes(hashlib.sha256(f"{task.name}/{policy}".encode()).digest()[:8], "big")
        fixtures = [(v, task.oracle(v, policy)) for v in cases(policy, seed)]
        rendered = row["text"] if row["format"] == "completion" else row["response"]
        if row["topic"] == "python":
            scope = {}
            exec(compile(rendered, row["id"], "exec"), scope)
            run = scope[task.name]
            for values, expected in fixtures:
                before = list(values)
                actual = run(values)
                if type(actual) is not int or actual != expected or values != before:
                    raise ValueError(f"Python mismatch: {row['id']} {values}: {actual} != {expected}")
        else:
            name = f"{task.name}_{policy}"
            declarations.append(rendered.replace(task.name + "(", name + "(", 1))
            function_index = len(functions)
            functions.append(name)
            for values, expected in fixtures:
                cpp_cases.append(" ".join(map(str, (function_index, expected, len(values), *values))))
        checks[row["topic"]] += len(fixtures)
    with tempfile.TemporaryDirectory() as directory:
        source = Path(directory) / "verify.cpp"
        binary = Path(directory) / "verify"
        registry = "int (*functions[])(const std::vector<int>&) = {" + ", ".join(functions) + "};"
        runner = """
int main() {
    std::size_t function_index, size;
    int want;
    unsigned row = 0;
    while (std::cin >> function_index >> want >> size) {
        std::vector<int> values(size);
        for (int& x : values) if (!(std::cin >> x)) return 2;
        if (functions[function_index](values) != want) {
            std::cerr << "wrong C++ fixture " << row << '\\n';
            return 1;
        }
        ++row;
    }
    return row == CPP_CASES ? 0 : 2;
}
"""
        runner = runner.replace("CPP_CASES", str(len(cpp_cases)))
        source.write_text("\n".join([*declarations, registry, runner]), encoding="utf-8")
        subprocess.run([compiler, "-std=c++23", "-Wall", "-Wextra", "-Werror",
                        "-fsanitize=undefined", str(source), "-o", str(binary)], check=True)
        subprocess.run([str(binary)], input="\n".join(cpp_cases), text=True,
                       check=True, env={"UBSAN_OPTIONS": "halt_on_error=1"})
    return checks


def build(out, compiler):
    records = list(rows())
    checks = verify(records, compiler)
    corpus = [row for row, _, _ in records]
    random.Random(9724).shuffle(corpus)
    for row in corpus:
        text = row["text"].encode()
        begin, end = row["answer_span_bytes"]
        if text[:begin].decode() != row["prompt"] or text[begin:end].decode() != row["response"] or end != len(text):
            raise ValueError(f"misplaced answer span {row['id']}")
    out.mkdir(exist_ok=True, parents=True)
    blob = gzip.compress("".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
                                 for row in corpus).encode(), mtime=0)
    (out / "held.jsonl.gz").write_bytes(blob)
    manifest = dict(
        license="CC0-1.0", provenance="Original task specifications and executable reference code",
        split="held", rows=len(corpus), groups=len(TASKS), checks=checks,
        answer_span="UTF-8 bytes of text, zero-based and end-exclusive",
        topic_language_format=Counter(f"{r['topic']}/{r['language']}/{r['format']}" for r in corpus),
        files={"held.jsonl.gz": hashlib.sha256(blob).hexdigest()},
    )
    (out / "MANIFEST.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "data")
    parser.add_argument("--cxx", default="g++")
    args = parser.parse_args()
    build(args.out, args.cxx)

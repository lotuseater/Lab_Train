"""Generate replay-shaped records and execute every original reference."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import random
import re
import subprocess
import tempfile
from textwrap import indent
from itertools import product

from tasks import TASKS

HERE = Path(__file__).resolve().parent
HEADERS = ("algorithm", "cstddef", "iostream", "map", "set", "string", "utility", "vector")
CONTRACT = {
    "text": ("The input is a string of at most 64 ASCII characters.",
             "Вхід — рядок не більш ніж із 64 символів ASCII."),
    "parens": ("The input contains at most 64 parentheses and no other characters.",
               "Вхід містить до 64 дужок і не містить інших символів."),
    "grid": ("The rectangular input has at most 14 rows and 14 columns of zeros or ones.",
             "Прямокутна сітка містить не більше 14 рядків і 14 стовпців. Значення клітинок — нулі або одиниці."),
    "interval": ("Each input row is a pair [start, end] with 0 <= start < end <= 32. There are at most 8 rows.",
                 "Кожен вхідний рядок є парою [початок, кінець], де 0 <= початок < кінець <= 32. Рядків не більше 8."),
    "triple": ("There are at most 24 triples of integers between -32 and 32.",
               "Вхід містить не більше 24 трійок цілих чисел від -32 до 32."),
    "cache": ("There are at most 24 triples of nonnegative integers up to 32.",
              "Вхід містить не більше 24 трійок невід’ємних цілих чисел до 32."),
}


def numeric(text, k, j):
    return re.sub(r"\b([KJ])\b", lambda match: str(k if match[1] == "K" else j), text)


def corpus():
    for index, task in enumerate(TASKS):
        text = task.kind in {"text", "parens"}
        arg = "text" if text else "rows"
        pytype = "str" if text else "list[list[int]]"
        cpptype = "std::string" if text else "std::vector<std::vector<int>>"
        for k, j in product(range(1, 11), repeat=2):
            lang = "uk" if (index + k) % 2 else "en"
            completion = j % 2 == 0
            brief = numeric(task.en if lang == "en" else task.uk, k, j)
            brief += " " + CONTRACT[task.kind][lang == "uk"]
            for topic in ("cpp", "python"):
                cpp = topic == "cpp"
                signature = (f"int {task.name}(const {cpptype}& {arg})" if cpp else
                             f"def {task.name}({arg}: {pytype}) -> int")
                body = indent(numeric(task.cpp if cpp else task.python, k, j), "    ")
                answer = body + ("\n}\n" if cpp else "\n")
                header = signature + (" {\n" if cpp else ":\n")
                if completion:
                    prompt = f"// {brief}\n{header}" if cpp else f'{header}    """{brief}"""\n'
                else:
                    if lang == "en":
                        intro = f"Implement the body for the {'C++23' if cpp else 'Python 3'} function below. {brief}"
                        if cpp:
                            intro += " Standard headers are available."
                    else:
                        intro = f"Напишіть тіло наведеної функції мовою {'C++23' if cpp else 'Python 3'}. {brief}"
                        if cpp:
                            intro += " Стандартні заголовки доступні."
                    prompt = (f"// {intro}\n{header}" if cpp else f"{header}" + f"    # {intro}\n")
                executable = prompt + answer
                row = dict(id=f"code-replay/{topic}/{task.name}/{k:02d}-{j:02d}",
                           group_id=f"code-replay/{task.name}", family=task.name,
                           language=lang, topic=topic, split="train",
                           form="completion" if completion else "instruction",
                           prompt=prompt, response=answer,
                           parameters=[k, j], source="original:code-replay-9863")
                yield row, task, k, j, executable


def fixtures(task, k, j):
    rng = random.Random(f"9863/{task.name}/{k}/{j}")
    if task.kind == "text":
        a, b = chr(96+k), chr(96+j)
        return ["", a, a+b, b+a, a*12 + "|" + b*20, a+"|"+b, (a+b)*16,
                a*4 + b*8 + a*4, "|"*12, " " * 20] + [
            "".join(rng.choice(a+b+"abcdefghijkl|") for _ in range(rng.randrange(65)))
            for _ in range(20)
        ]
    if task.kind == "parens":
        return ["", "(" * k + ")" * k, "("*(k+j)+")"*(k+j), "()"*(k+j), ")("*(k+j),
                "(" * 32 + ")" * 32, "("*(k+j)+"()"*2+")"*(k+j),
                "(" * k + "()"*j + ")" * k] + [
            "".join(rng.choice("()") for _ in range(rng.randrange(65)))
            for _ in range(22)
        ]
    if task.kind == "grid":
        return [[], [[]], [[0]], [[1]], [[0]*j for _ in range(k)], [[1]*j for _ in range(k)],
                [[(x+y)%2 for y in range(14)] for x in range(14)],
                [[int(x==y) for y in range(14)] for x in range(14)]] + [
            [[int(rng.random() < density) for _ in range(w)] for _ in range(h)]
            for h, w, density in ((rng.randrange(15), rng.randrange(15), rng.random()) for _ in range(22))
        ]
    if task.kind == "interval":
        return [[], [[0,32]], [[k,k+j]], [[0,k],[k,k+j]], [[0,k+j],[k,32]],
                [[k,k+j],[k+1,k+j+1]], [[0,32],[k,k+j]], [[k,k+j]]*4] + [
            [[a,b] for a,b in (sorted(rng.sample(range(33),2)) for _ in range(rng.randrange(9)))]
            for _ in range(22)
        ]
    if task.kind == "cache":
        return [[], [[1,0,k]], [[1,0,j],[1,k,j]], [[1,0,j],[1,k-1,j]], [[1,0,j],[1,0,j]],
                [[1,0,j],[2,1,j],[1,1,j]], [[1,0,max(0,j-1)],[1,1,j]], [[1,0,j],[1,j,j]]] + [
            sorted([[rng.randrange(1,8),rng.randrange(0,23),rng.randrange(0,18)]
                    for _ in range(rng.randrange(25))], key=lambda r:r[1])
            for _ in range(22)
        ]
    return [[], [[1,k,j]], [[1,k,j],[1,j,j]], [[1,k,j],[2,j,j]], [[1,-k,j],[1,-1,j]],
            [[1,k,j],[1,-k,j+1]], [[1,k,j],[1,1,j+1],[1,0,j-1]], [[1,k,j],[2,k,j],[1,j,j]]] + [
        [[rng.randrange(1,10),rng.randrange(-12,14),rng.randrange(0,23)]
         for _ in range(rng.randrange(25))]
        for _ in range(22)
    ]


def cpp_check(compiler, files, records, text):
    kind = "std::string" if text else "std::vector<std::vector<int>>"
    parser = (
        "std::string arg; if (!(std::cin >> std::quoted(arg))) return 2;"
        if text else
        "std::size_t size; if (!(std::cin >> size)) return 2; "
        "std::vector<std::vector<int>> arg(size); for (auto& row : arg) { "
        "std::size_t width; if (!(std::cin >> width)) return 2; "
        "row.resize(width); for (auto& x : row) if (!(std::cin >> x)) return 2; }"
    )
    source = files / ("text.cpp" if text else "matrix.cpp")
    binary = source.with_suffix("")
    header = "".join(f"#include <{x}>\n" for x in (*HEADERS, "iomanip"))
    functions = []
    cases = []
    for name, code, options in records:
        index = len(functions)
        functions.append((name, code))
        for value, expected in options:
            payload = (json.dumps(value) if text else " ".join(map(str, [len(value), *(
                x for row in value for x in (len(row), *row))])))
            cases.append(f"{index} {expected} {payload}")
    declarations = "".join(code + "\n" for _, code in functions)
    registry = f"int (*checks[])(const {kind}&) = {{" + ", ".join(name for name, _ in functions) + "};"
    runner = """
int main() {
    std::size_t id;
    int expected;
    std::size_t tested = 0;
    while (std::cin >> id >> expected) {
        PARSER
        if (checks[id](arg) != expected) {
            std::cerr << "Incorrect C++ reference " << id << " at fixture " << tested << '\\n';
            return 1;
        }
        ++tested;
    }
    return tested == COUNT ? 0 : 2;
}
""".replace("PARSER", parser).replace("COUNT", str(len(cases)))
    source.write_text(header + declarations + registry + runner)
    subprocess.run([compiler, "-std=c++23", "-Wall", "-Wextra", "-Werror",
                    "-fsanitize=undefined", str(source), "-o", str(binary)], check=True)
    subprocess.run([str(binary)], input="\n".join(cases), text=True, check=True,
                   env={"UBSAN_OPTIONS": "halt_on_error=1"})
    return len(cases)


def build(out, compiler):
    rows, cpp = [], defaultdict(list)
    checks = Counter()
    for row, task, k, j, executable in corpus():
        samples = [(v, task.oracle(v, k, j)) for v in fixtures(task, k, j)]
        if row["topic"] == "python":
            scope = {}
            exec(compile(executable, row["id"], "exec"), scope)
            run = scope[task.name]
            for value, expected in samples:
                before = json.dumps(value)
                result = run(value)
                if type(result) is not int or result != expected or json.dumps(value) != before:
                    raise ValueError(f"wrong Python reference {row['id']}: {value} => {result} vs {expected}")
            checks["python"] += len(samples)
        else:
            name = f"{task.name}_{k}_{j}"
            code = executable.replace(task.name + "(", name + "(", 1)
            cpp[task.kind in {"text", "parens"}].append((name, code, samples))
        rows.append(row)
    with tempfile.TemporaryDirectory() as directory:
        # Smaller translation units keep sanitizer compilation bounded.
        for text, records in cpp.items():
            for offset in range(0, len(records), 250):
                checks["cpp"] += cpp_check(compiler, Path(directory), records[offset:offset+250], text)
    if len({r["id"] for r in rows}) != 4000 or len({r["prompt"] for r in rows}) != 4000:
        raise ValueError("incomplete or duplicate row inventory")
    random.Random(9863).shuffle(rows)
    out.mkdir(exist_ok=True, parents=True)
    blob = gzip.compress("".join(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n"
                                 for row in rows).encode(), mtime=0)
    (out / "train.jsonl.gz").write_bytes(blob)
    manifest = dict(license="CC0-1.0", split="candidate_train_only", rows=len(rows),
                    families=sorted(t.name for t in TASKS), executed_fixtures=checks,
                    count=Counter(f"{r['topic']}/{r['language']}/{r['form']}" for r in rows),
                    sha256=hashlib.sha256(blob).hexdigest(),
                    source="Original civilian function-level references")
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "data")
    parser.add_argument("--cxx", default="g++")
    args = parser.parse_args()
    build(args.out, args.cxx)

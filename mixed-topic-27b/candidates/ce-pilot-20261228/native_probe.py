"""Build a tokenizer and layout-only probe from a pinned local Lab checkout."""

import argparse
from pathlib import Path
import subprocess
import tempfile


REVISION = "77ada5e54f3bd9e3e994fd2bb999e4a9e499948e"
CHECK = r"""
#include "formal_stage_c_text.h"
#include "labnn/reasoning/formal_glue_targets.h"
#include <iostream>

namespace formal_stage {
using namespace labnn::reasoning;
using Detokenize = std::function<std::string(const std::vector<int64_t>&)>;
GLUE_ROW_SOURCE
struct Row { std::vector<int64_t> ids, answer; std::string prompt; GlueRow glue; };
TEXT_ROW_SOURCE
}

int main(int argc, char** argv) {
    if (argc != 4) return 2;
    const formal_stage::TextReader reader(formal_stage::qwen_tokenizer(argv[1]));
    const labnn::QwenTokenizer tokenizer(argv[1]);
    const formal_stage::TextReader::Shape shape{512, "text", false, nullptr, 256};
    const bool layouts = std::string_view(argv[3]) == "layout";
    formal_stage::TextReader::lines(argv[2], [&](const std::string& line) {
        auto row = reader.row(line, shape);
        if (!row.piece) throw std::runtime_error("no piece: " + row.why);
        const auto& p = *row.piece;
        std::cout << p.id << '\t' << p.prompt_tokens << '\t' << p.answer_tokens << '\t'
                  << p.answer_from << '\t';
        if (!layouts) {
            std::cout << p.ids.size() << '\n';
            return true;
        }
        auto cut = p.ids.begin() + p.answer_from;
        auto layout = formal_stage::text_row({p.ids.begin(), cut}, {cut, p.ids.end()},
                                             [&](const auto& ids) { return tokenizer.decode(ids); });
        std::cout << p.ids.size() - p.answer_from << '\t';
        if (layout) std::cout << layout->glue.layout.statements();
        else std::cout << layout.error();
        std::cout << '\n';
        return true;
    });
}
"""


def sourced_body(path, begins, ends):
    source = path.read_text()
    return begins + source.split(begins, 1)[1].split(ends, 1)[0]


def compile_probe(lab, dep, scratch):
    head = subprocess.check_output(["git", "-C", lab, "rev-parse", "HEAD"], text=True).strip()
    if head != REVISION:
        raise ValueError(f"expected the pinned Lab source revision {REVISION}")
    subprocess.run(["git", "-C", lab, "diff", "--quiet", "HEAD", "--", "tools/lab-nn"], check=True)
    root = lab / "tools/lab-nn"
    tests = root / "tests"
    include = root / "include"
    (scratch / "formal_stage_c_text.h").write_bytes((tests / "formal_stage_c_text.h").read_bytes())
    tokenizer = sourced_body(tests / "formal_stage_common.h", "inline Tokenize qwen_tokenizer", "#endif")
    (scratch / "formal_stage_common.h").write_text("""#pragma once
#include <nlohmann/json.hpp>
#include "labnn/qwen_tokenizer.h"
namespace formal_stage {
using json = nlohmann::json;
struct Tokenized { std::vector<int64_t> ids; std::vector<size_t> ends; };
using Tokenize = std::function<Tokenized(const std::string&)>;
""" + tokenizer + "\n}\n")
    glue_row = sourced_body(include / "labnn/reasoning/torch_input_glue.h", "struct GlueRow {", "// A padded batch")
    text_row = sourced_body(tests / "formal_stage_c_compare.h", "inline std::expected<Row, std::string> text_row",
                           "inline json text_glue_on")
    program = scratch / "check.cpp"
    program.write_text(CHECK.replace("GLUE_ROW_SOURCE", glue_row).replace("TEXT_ROW_SOURCE", text_row))
    binary = scratch / "check"
    subprocess.run(["g++", "-std=c++23", "-O2", "-I", include, "-I", dep, program,
                    "-lpcre2-8", "-o", binary], check=True)
    return binary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("lab", "json-include", "tokenizer", "historical", "train", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as path:
        scratch = Path(path)
        binary = compile_probe(args.lab, args.json_include, scratch)
        tokenizer_dir = scratch / "tokenizer"
        tokenizer_dir.mkdir()
        (tokenizer_dir / "tokenizer.json").symlink_to(args.tokenizer.resolve())
        for name, source, mode in (("historical", args.historical, "reader"),
                                   ("selection", args.train, "layout")):
            with (args.out / f"{name}.tsv").open("wb") as output:
                subprocess.run([binary, tokenizer_dir, source, mode], stdout=output, check=True)


if __name__ == "__main__":
    main()

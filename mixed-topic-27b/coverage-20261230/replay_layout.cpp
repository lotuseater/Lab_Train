// Use the repository's Stage C reader and tokenizer, with no model weights.
#include "formal_stage_c_text.h"
#include "formal_stage_tokenizer_callbacks.h"

#include <algorithm>
#include <cstdint>
#include <iostream>
#include <map>
#include <stdexcept>
#include <string>

int main(int argc, char** argv) try {
    if (argc != 4) throw std::invalid_argument("usage: replay_layout TOKENIZER_DIR JSONL[.gz] CAP");
    const auto tokenize = formal_stage::qwen_tokenizer(argv[1]);
    formal_stage::TextReader reader(tokenize);
    formal_stage::TextReader::Shape shape;
    shape.tokens = std::stoul(argv[3]);
    shape.answer_cap = shape.tokens / 2;
    formal_stage::TextReader::lines(argv[2], [&](const std::string& line) {
        const auto row = formal_stage::json::parse(line);
        const auto result = reader.row(line, shape);
        formal_stage::json out = {{"id", row.at("id")}, {"group", row.at("group_id")},
                                  {"topic", row.at("topic")}, {"lang", row.at("language")}};
        if (result.piece && result.piece->answer_from > 0) {
            const auto& p = *result.piece;
            auto answer = p.ids.size() - static_cast<std::size_t>(p.answer_from);
            out["prompt"] = p.answer_from;
            out["answer"] = answer;
            out["full_prompt"] = p.prompt_tokens;
            out["full_answer"] = p.answer_tokens;
        }
        std::cout << out.dump() << '\n';
        return true;
    });
    return 0;
} catch (const std::exception& error) {
    std::cerr << error.what() << '\n';
    return 1;
}

#include "formal_stage_c_text.h"

#include <iostream>
#include <stdexcept>

int main(int argc, char** argv) {
    if (argc != 3) return 2;
    using namespace formal_stage;
    const TextReader reader(qwen_tokenizer(argv[1]));
    const TextReader::Shape shape{1024, "text", false, nullptr, 512};
    std::size_t rows = 0, prompt = 0, answer = 0, longest = 0;
    TextReader::lines(argv[2], [&](const std::string& line) {
        const auto json_row = json::parse(line);
        auto row = reader.row(line, shape);
        if (!row.piece) throw std::runtime_error("unreadable: " + row.why);
        const auto& piece = *row.piece;
        if (piece.answer_from != piece.prompt_tokens
            || piece.prompt_tokens + piece.answer_tokens != int64_t(piece.ids.size())
            || piece.prompt_tokens != json_row.at("prompt_tokens").get<int64_t>()
            || piece.answer_tokens != json_row.at("answer_tokens").get<int64_t>()) {
            throw std::runtime_error("clipped or mismatched native tokens: " + piece.id);
        }
        ++rows;
        prompt += piece.prompt_tokens;
        answer += piece.answer_tokens;
        longest = std::max(longest, piece.ids.size());
        return true;
    });
    std::cout << json{{"rows", rows}, {"prompt_tokens", prompt}, {"answer_tokens", answer},
                      {"max_tokens", longest}}.dump() << '\n';
}

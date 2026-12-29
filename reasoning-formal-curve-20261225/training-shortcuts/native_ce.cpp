#include "formal_stage_c_text.h"

#include <algorithm>
#include <iostream>
#include <map>
#include <stdexcept>
#include <string>

struct Totals {
    std::size_t rows = 0;
    std::size_t prompt = 0;
    std::size_t answer = 0;
    std::size_t max_tokens = 0;
};

int main(int argc, char** argv) {
    if (argc != 3) return 2;
    using namespace formal_stage;
    const TextReader reader(qwen_tokenizer(argv[1]));
    const TextReader::Shape shape{512, "text", false, nullptr, 256};
    std::map<std::string, Totals> cells;
    TextReader::lines(argv[2], [&](const std::string& line) {
        auto row = reader.row(line, shape);
        if (!row.piece) throw std::runtime_error("unreadable: " + row.why);
        const auto& piece = *row.piece;
        if (piece.answer_from != piece.prompt_tokens || piece.answer_tokens <= 0
            || piece.prompt_tokens + piece.answer_tokens != int64_t(piece.ids.size())) {
            throw std::runtime_error("clipped answer or prompt: " + piece.id);
        }
        for (const auto& name : {piece.topic, piece.topic.substr(0, piece.topic.find('/', piece.topic.find('/') + 1))}) {
            auto& counts = cells[name];
            ++counts.rows;
            counts.prompt += piece.prompt_tokens;
            counts.answer += piece.answer_tokens;
            counts.max_tokens = std::max(counts.max_tokens, piece.ids.size());
        }
        return true;
    });
    json results = json::object();
    for (const auto& [name, n] : cells) {
        results[name] = json{{"rows", n.rows}, {"prompt_tokens", n.prompt},
                             {"answer_tokens", n.answer}, {"max_tokens", n.max_tokens}};
    }
    std::cout << results.dump(2) << '\n';
}

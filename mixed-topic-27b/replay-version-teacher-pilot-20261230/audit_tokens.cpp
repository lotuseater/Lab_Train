// Use the repository's Stage C reader and tokenizer, with no model weights.
#include "formal_stage_c_text.h"
#include "formal_stage_tokenizer_callbacks.h"

#include <algorithm>
#include <cstdint>
#include <iostream>
#include <map>
#include <stdexcept>
#include <string>

struct Dose {
    std::size_t rows{}, omitted{}, incomplete{}, max_sequence{}, max_answer{};
    std::size_t prompt_tokens{}, supervised_tokens{};
};

int main(int argc, char** argv) try {
    if (argc != 4) throw std::invalid_argument("usage: audit_tokens TOKENIZER_DIR JSONL eligible|dose");
    std::string mode = argv[3];
    if (mode != "eligible" && mode != "dose") throw std::invalid_argument("invalid mode");
    const auto tokenize = formal_stage::qwen_tokenizer(argv[1]);
    formal_stage::TextReader reader(tokenize);
    formal_stage::TextReader::Shape shape;
    shape.tokens = 384;
    shape.answer_cap = 192;
    std::map<std::string, Dose> doses;
    formal_stage::TextReader::lines(argv[2], [&](const std::string& line) {
        const auto row = formal_stage::json::parse(line);
        const auto topic = row.at("topic").get<std::string>();
        if (mode == "eligible" && topic != "analysis" && topic != "concise"
            && topic != "english-evidence" && topic != "planning"
            && topic != "recall" && topic != "ukrainian") return true;
        const auto key = topic + "/" + row.at("language").get<std::string>();
        auto& dose = doses[key];
        ++dose.rows;
        const auto result = reader.row(line, shape);
        if (!result.piece) {
            ++dose.omitted;
            return true;
        }
        const auto& piece = *result.piece;
        if (piece.answer_from < 1 || static_cast<std::size_t>(piece.answer_from) >= piece.ids.size()) {
            ++dose.incomplete;
            return true;
        }
        const auto prompt = static_cast<std::size_t>(piece.answer_from);
        const auto answer = piece.ids.size() - prompt;
        const bool complete = piece.prompt_tokens == piece.answer_from
            && piece.answer_tokens == static_cast<std::int64_t>(answer);
        if (!complete) ++dose.incomplete;
        dose.prompt_tokens += prompt;
        dose.supervised_tokens += answer;
        dose.max_sequence = std::max(dose.max_sequence, piece.ids.size());
        dose.max_answer = std::max(dose.max_answer, answer);
        if (mode == "eligible" && complete) std::cout << row.at("id").get<std::string>() << '\n';
        return true;
    });
    if (mode == "eligible") return 0;
    formal_stage::json report = formal_stage::json::object();
    for (const auto& [key, dose] : doses) {
        report[key] = {{"rows", dose.rows}, {"omitted", dose.omitted}, {"incomplete", dose.incomplete},
                       {"prompt_tokens", dose.prompt_tokens}, {"supervised_tokens", dose.supervised_tokens},
                       {"max_sequence_tokens", dose.max_sequence}, {"max_answer_tokens", dose.max_answer}};
    }
    std::cout << report.dump(2) << '\n';
    return 0;
} catch (const std::exception& error) {
    std::cerr << error.what() << '\n';
    return 1;
}

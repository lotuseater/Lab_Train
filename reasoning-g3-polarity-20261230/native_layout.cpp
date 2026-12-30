#include "formal_stage_common.h"
#include "formal_stage_tokenizer_callbacks.h"

#include <iostream>

int main(int argc, char** argv) try {
    if (argc < 3) throw std::invalid_argument("usage: native_layout TOKENIZER_DIR SPLIT...");
    const auto tokenizer = formal_stage::qwen_tokenizer(argv[1]);
    for (int arg = 2; arg < argc; ++arg) {
        formal_stage::json skipped = formal_stage::json::object();
        const auto rows = formal_stage::read_split(argv[arg], tokenizer, 0, skipped);
        std::size_t prompt_tokens = 0, answer_tokens = 0;
        for (const auto& row : rows) {
            prompt_tokens += row.ids.size();
            answer_tokens += row.answer.size();
        }
        std::cout << "rows " << rows.size() << " prompt " << prompt_tokens
                  << " answer " << answer_tokens << " skipped " << skipped.dump() << '\n';
        if (!skipped.empty()) return 1;
    }
} catch (const std::exception& error) {
    std::cerr << error.what() << '\n';
    return 1;
}

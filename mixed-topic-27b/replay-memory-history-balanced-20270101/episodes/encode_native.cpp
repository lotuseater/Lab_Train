#include "labnn/qwen_tokenizer.h"
#include <nlohmann/json.hpp>
#include <iostream>
#include <stdexcept>
#include <string>
int main(int argc, char** argv) {
    if (argc != 2) return 1;
    const labnn::QwenTokenizer tokenizer(argv[1]);
    std::string line;
    while (std::getline(std::cin, line)) {
        const auto prompt = nlohmann::json::parse(line).at("prompt").get<std::string>();
        const auto ids = tokenizer.encode(prompt);
        if (tokenizer.decode(ids) != prompt) throw std::runtime_error("Native prompt mismatch");
        std::cout << nlohmann::json(ids).dump() << '\n';
    }
}

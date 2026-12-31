#include "labnn/qwen_tokenizer.h"
#include "labnn/reasoning/formal_glue_targets.h"
#include <nlohmann/json.hpp>

#include <algorithm>
#include <iostream>
#include <map>
#include <stdexcept>

using namespace labnn::reasoning;
using json = nlohmann::json;

template <typename T>
T require(std::expected<T, std::string> value) {
    if (!value) throw std::runtime_error(value.error());
    return std::move(*value);
}

int main(int argc, char** argv) try {
    if (argc != 2) throw std::invalid_argument("usage: native_dose TOKENIZER_DIR < rows.jsonl");
    const labnn::QwenTokenizer tokenizer(argv[1]);
    std::map<std::string, std::map<std::string, long long>> stats;
    std::map<std::string, std::map<size_t, size_t>> lengths;
    std::string line;
    while (std::getline(std::cin, line)) {
        const auto row = json::parse(line);
        const auto lang = row.at("wording").at("language").get<std::string>();
        const auto prompt = row.at("prompt").get<std::string>();
        const auto formal = row.at("formal").get<std::string>();
        const auto answer = row.at("answer").get<std::string>();
        const auto problem = require(parse_formal(formal));
        const auto ground = check_grounded(problem, prompt);
        if (!ground) throw std::runtime_error(ground.error());
        if (require(solve(problem)) != answer) throw std::runtime_error("Native answer mismatch");
        const auto layout = require(layout_prompt(prompt, row.at("statement_ends").get<std::vector<size_t>>(),
                                                  row.at("question_end").get<size_t>()));
        const auto ids = tokenizer.encode(prompt);
        std::vector<size_t> ends;
        size_t at = 0;
        for (const auto id : ids) {
            at += tokenizer.decode({id}).size();
            ends.push_back(at);
        }
        if (at != prompt.size()) {
            ends.clear();
            for (size_t i = 0; i < ids.size(); ++i) {
                ends.push_back(tokenizer.decode(std::vector<int64_t>(ids.begin(), ids.begin() + i + 1)).size());
            }
        }
        if (ends.empty() || ends.back() != prompt.size()) throw std::runtime_error("token byte ends mismatch");
        const auto tokens = require(token_layout(layout, ends));
        const auto target = require(glue_target(problem, layout));
        const auto focus = row.at("contrast").at("statement_index").get<int64_t>();
        auto& d = stats[lang];
        ++d["rows"];
        ++lengths[lang][ids.size()];
        d["prompt_tokens"] += ids.size();
        d["focus_tokens"] += std::ranges::count(tokens.token_sentence, focus);
        d["question_tokens"] += std::ranges::count(tokens.token_sentence, int64_t(target.statements.size()));
        d["answer_tokens"] += tokenizer.encode(" " + answer).size();
        d["formal_string_tokens"] += tokenizer.encode(formal).size();
        d["slots"] += std::ranges::count_if(target.statements, [](const auto& r) {return r.slot >= 0;});
        d["numbers"] += std::ranges::count_if(target.statements, [](const auto& r) {return r.number >= 0;});
        d["questions"] += target.question.slot >= 0;
        d["question_roles"] += std::ranges::count_if(target.question.role, [](auto r) {return r >= 0;});
        for (const auto& statement : target.statements) {
            d["statement_roles"] += std::ranges::count_if(statement.role, [](auto r) {return r >= 0;});
        }
    }
    if (stats.empty()) throw std::runtime_error("no rows");
    for (auto& [lang, d] : stats) {
        const auto& distribution = lengths.at(lang);
        d["min_prompt_tokens"] = distribution.begin()->first;
        d["max_prompt_tokens"] = distribution.rbegin()->first;
    }
    std::cout << json(stats).dump(2) << '\n';
} catch (const std::exception& error) {
    std::cerr << error.what() << '\n';
    return 1;
}

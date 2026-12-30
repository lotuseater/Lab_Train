#include "formal_stage_c_text.h"
#include <iostream>
int main(int argc, char** argv) try {
    if (argc != 5) throw std::invalid_argument("tokenizer pack limit exclude-jsonl");
    const auto tokenize = formal_stage::qwen_tokenizer(argv[1]);
    formal_stage::TextReader reader(tokenize);
    formal_stage::TextReader::Shape shape;
    shape.tokens = std::stoul(argv[3]);
    shape.answer_cap = shape.tokens / 2;
    std::set<std::string> held;
    formal_stage::TextReader::lines(argv[4], [&](const std::string& line) {
        held.insert(formal_stage::json::parse(line).at("id").get<std::string>());
        return true;
    });
    shape.left_out = &held;
    std::map<std::string, std::vector<size_t>> totals;
    formal_stage::TextReader::lines(argv[2], [&](const std::string& line) {
        const auto row = formal_stage::json::parse(line);
        const auto gold = reader.row(line, shape);
        const auto topic = row.at("topic").get<std::string>();
        const auto tag = topic.starts_with("logic-lt") ? topic + "/" + row.at("language").get<std::string>() : "base";
        auto& s = totals[tag];
        if (s.empty()) s.resize(10);
        ++s[0];
        if (gold.why == "left out") { ++s[1]; return true; }
        if (!gold.piece) { ++s[2]; return true; }
        const auto& p = *gold.piece;
        s[3] += p.prompt_tokens != p.answer_from;
        s[4] += p.answer_tokens != int64_t(p.ids.size()) - p.answer_from;
        s[5] = std::max(s[5], size_t(p.prompt_tokens + p.answer_tokens));
        s[6] += p.ids.size();
        s[7] += p.prompt_tokens;
        s[8] += p.answer_tokens;
        s[9] += p.ids.size() - size_t(p.answer_from);
        return true;
    });
    formal_stage::json out;
    for (const auto& [tag, s] : totals)
        out[tag] = {{"rows",s[0]},{"excluded",s[1]},{"skipped",s[2]},{"prompt_cut",s[3]},{"answer_cut",s[4]},
                    {"max_uncut_tokens",s[5]},{"kept_tokens",s[6]},{"prompt_tokens_uncut",s[7]},{"answer_tokens_uncut",s[8]},{"answer_tokens_kept",s[9]}};
    std::cout << out.dump(2) << '\n';
} catch (const std::exception& e) { std::cerr << e.what() << '\n'; return 1; }

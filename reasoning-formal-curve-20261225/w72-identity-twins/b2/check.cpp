#include "labnn/reasoning/formal_glue_targets.h"
#include <iomanip>
#include <iostream>
#include <sstream>

int main() {
    using namespace labnn::reasoning;
    unsigned checked = 0, grounded = 0, completions = 0;
    for (std::string line; std::getline(std::cin, line);) {
        std::istringstream in(line);
        std::string mode, id, formal, expected, prompt, mention, canonical;
        in >> mode >> id >> std::quoted(formal) >> expected;
        auto problem = parse_formal(formal);
        if (!problem) { std::cerr << id << ' ' << problem.error() << '\n'; return 1; }
        if (mode == "completion") {
            auto got = solve(*problem);
            if (!got || *got != expected) { std::cerr << id << " wrong completion\n"; return 1; }
            ++completions;
            continue;
        }
        if (mode == "resolved") {
            auto got = solve(*problem);
            if (!got || *got != expected) {
                std::cerr << id << " wrong answer " << (got ? *got : got.error()) << '\n';
                return 1;
            }
            ++checked;
        }
        size_t question_end, n, alias_at;
        in >> std::quoted(prompt) >> question_end >> n;
        std::ranges::replace(prompt, '\t', '\n');
        std::vector<size_t> ends(n);
        for (auto& end : ends) in >> end;
        in >> std::quoted(mention) >> alias_at >> std::quoted(canonical);
        std::vector<GlueAlias> aliases;
        if (!mention.empty()) aliases.push_back({mention, alias_at, canonical});
        auto layout = layout_prompt(prompt, ends, question_end);
        if (!layout) { std::cerr << id << ' ' << layout.error() << '\n'; return 1; }
        auto target = glue_target(*problem, *layout, aliases);
        if (!target) { std::cerr << id << ' ' << target.error() << '\n'; return 1; }
        auto entities = glue_entities(*layout, aliases);
        if (!entities) { std::cerr << id << ' ' << entities.error() << '\n'; return 1; }
        std::vector<size_t> token_ends;
        for (size_t endpoint; in >> endpoint;) token_ends.push_back(endpoint);
        auto tokens = token_layout(*layout, token_ends);
        if (!tokens) { std::cerr << id << ' ' << tokens.error() << '\n'; return 1; }
        ++grounded;
    }
    std::cout << grounded << " native layouts and targets, " << checked << " resolved answers, "
              << completions << " canonical completions\n";
}

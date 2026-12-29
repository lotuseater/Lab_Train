#include "labnn/reasoning/formal_glue_targets.h"

#include <iomanip>
#include <iostream>
#include <sstream>

int main() {
    using namespace labnn::reasoning;
    std::size_t passed = 0;
    for (std::string line; std::getline(std::cin, line);) {
        std::istringstream input(line);
        std::string id, formal, expected, prompt;
        std::size_t question_end, count;
        if (!(input >> id >> std::quoted(formal) >> std::quoted(expected) >> std::quoted(prompt)
                    >> question_end >> count)) return 2;
        std::ranges::replace(prompt, '\t', '\n');
        std::vector<std::size_t> ends(count);
        for (auto& end : ends) if (!(input >> end)) return 2;
        std::vector<std::size_t> tokens;
        for (std::size_t end; input >> end;) tokens.push_back(end);
        auto fail = [&](std::string_view message) {
            std::cerr << id << ": " << message << '\n';
            return 1;
        };
        auto problem = parse_formal(formal);
        if (!problem) return fail(problem.error());
        auto result = solve(*problem);
        if (!result || *result != expected) return fail(result ? *result : result.error());
        auto layout = layout_prompt(prompt, ends, question_end);
        if (!layout) return fail(layout.error());
        auto target = glue_target(*problem, *layout);
        if (!target) return fail(target.error());
        auto token_mapping = token_layout(*layout, tokens);
        if (!token_mapping) return fail(token_mapping.error());
        ++passed;
    }
    std::cout << passed << " exact answers, native statement layouts, pointers and token mappings\n";
    return passed ? 0 : 1;
}

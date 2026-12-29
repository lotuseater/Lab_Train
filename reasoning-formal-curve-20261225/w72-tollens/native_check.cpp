#include "labnn/reasoning/formal_glue_targets.h"

#include <iomanip>
#include <iostream>
#include <sstream>

int main(int argc, char** argv) {
    const bool engine_only = argc == 2 && std::string_view(argv[1]) == "--engine-only";
    if (argc != 1 && !engine_only) return 2;
    using namespace labnn::reasoning;
    const auto contradiction = parse_formal(
        "r_fact(Ada, careful); r_ifnot(careful, lively); "
        "r_if(quiet, lively); r_fact(Ada, lively); q_logic(Ada, quiet)");
    if (!contradiction || solve(*contradiction).value_or("") != "unknown") return 2;
    std::size_t n = 0;
    for (std::string line; std::getline(std::cin, line);) {
        std::istringstream in(line);
        std::string id, formal, expected, prompt;
        std::size_t question_end, count;
        if (!(in >> id >> std::quoted(formal) >> std::quoted(expected) >> std::quoted(prompt)
                 >> question_end >> count)) return 2;
        std::ranges::replace(prompt, '\t', '\n');
        std::vector<std::size_t> ends(count);
        for (auto& end : ends) if (!(in >> end)) return 2;
        std::vector<std::size_t> tokens;
        for (std::size_t end; in >> end;) tokens.push_back(end);
        const auto fail = [&](std::string_view reason) {
            std::cerr << id << ' ' << reason << '\n';
            return 1;
        };
        const auto parsed = parse_formal(formal);
        if (!parsed) return fail(parsed.error());
        const auto answer = solve(*parsed);
        if (!answer || *answer != expected) return fail(answer ? *answer : answer.error());
        auto layout = layout_prompt(prompt, ends, question_end);
        if (!layout) return fail(layout.error());
        if (!engine_only) {
            const auto target = glue_target(*parsed, *layout);
            if (!target) return fail(target.error());
        }
        const auto mapped = token_layout(*layout, tokens);
        if (!mapped) return fail(mapped.error());
        ++n;
    }
    std::cout << (engine_only ? "engine and token boundaries agree: " : "engine and B2 pointer layout agree: ")
              << n << '/' << n
              << ", inconsistent affirmative example returns unknown to this engine\n";
    return n ? 0 : 1;
}

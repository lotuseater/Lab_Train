#include "labnn/reasoning/formal_engine.h"

#include <algorithm>
#include <iomanip>
#include <iostream>
#include <sstream>

int main() {
    using namespace labnn::reasoning;
    const auto collider = parse_formal(
        "ch_base(a, on, 3); ch_base(b, on, 5); "
        "ch_rule(a, on, c, on, 9); ch_rule(a, off, c, on, 1); "
        "ch_rule(b, on, c, on, 7); ch_rule(b, off, c, on, 2); "
        "ch_seen(c, on); ch_seen(b, on); q_chance(a, on)");
    if (!collider) return 2;
    const auto result = solve(*collider);
    if (result || !result.error().contains("rules from two parts")) return 3;
    std::size_t checked = 0;
    for (std::string line; std::getline(std::cin, line);) {
        std::istringstream stream(line);
        std::string id, formal, expected, prompt;
        if (!(stream >> id >> std::quoted(formal) >> std::quoted(expected) >> std::quoted(prompt))) return 2;
        std::ranges::replace(prompt, '\t', '\n');
        auto fail = [&](std::string_view explanation) {
            std::cerr << id << ": " << explanation << '\n';
            return 1;
        };
        const auto parsed = parse_formal(formal);
        if (!parsed) return fail(parsed.error());
        const auto answer = solve(*parsed);
        if (!answer) return fail(answer.error());
        if (*answer != expected) return fail(*answer + " != " + expected);
        const auto grounded = check_grounded(*parsed, prompt);
        if (!grounded) return fail(grounded.error());
        ++checked;
    }
    std::cout << "engine_agrees " << checked << '/' << checked
              << ", shared-effect two-parent record refused\n";
    return checked ? 0 : 1;
}

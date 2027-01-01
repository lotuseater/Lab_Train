#include "labnn/reasoning/torch_typed_formal_graph.h"
#include <nlohmann/json.hpp>
#include <iostream>
#include <map>
#include <stdexcept>
#include <string>

int main() try {
    namespace lr = labnn::reasoning;
    std::map<std::string, std::int64_t> subjects;
    std::int64_t rows = 0, largest = 0;
    for (std::string line; std::getline(std::cin, line);) {
        const auto row = nlohmann::json::parse(line);
        const auto formal = row.at("formal").get<std::string>();
        const auto subject = row.at("subject").get<std::string>();
        const auto answer = row.at("answer").get<std::string>();
        const auto problem = lr::parse_formal(formal);
        if (!problem) throw std::runtime_error(problem.error());
        const auto solution = lr::solve(*problem);
        if (!solution || *solution != answer) throw std::runtime_error("native engine disagrees");
        const auto compiled = lr::typed_problem(*problem, true);
        if (!compiled) throw std::runtime_error(compiled.error());
        const auto target = lr::formal_answer_class(subject, answer);
        if (target < 0) throw std::runtime_error("Stage A class out of range");
        if (compiled->target.at(compiled->query) != target)
            throw std::runtime_error("typed query target differs from exact answer class");
        largest = std::max(largest, std::int64_t(problem->statements.size()));
        ++subjects[subject];
        ++rows;
    }
    if (rows == 0) throw std::runtime_error("no records");
    std::cout << nlohmann::json{{"rows",rows},{"subjects",subjects},{"max_statements",largest},
         {"wrong_or_uncompiled",0}}.dump(2) << '\n';
} catch (const std::exception& error) {
    std::cerr << error.what() << '\n';
    return 1;
}

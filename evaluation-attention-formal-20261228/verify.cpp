#include "labnn/reasoning/formal_engine.h"

#include <iostream>
#include <string>

int main() {
    using labnn::reasoning::parse_formal;
    using labnn::reasoning::solve;
    std::string line;
    std::size_t rows = 0;
    while (std::getline(std::cin, line)) {
        const auto tab = line.find('\t');
        if (tab == std::string::npos) {
            std::cerr << "Missing TSV delimiter on row " << rows + 1 << '\n';
            return 1;
        }
        const auto problem = parse_formal(std::string_view(line).substr(tab + 1));
        if (!problem) {
            std::cerr << "Parse failed on row " << rows + 1 << ": " << problem.error() << '\n';
            return 1;
        }
        const auto result = solve(*problem);
        if (!result || *result != line.substr(0, tab)) {
            std::cerr << "Answer mismatch on row " << rows + 1 << '\n';
            return 1;
        }
        ++rows;
    }
    if (!std::cin.eof() || rows == 0) return 1;
    std::cout << rows << " native exact answers verified\n";
}

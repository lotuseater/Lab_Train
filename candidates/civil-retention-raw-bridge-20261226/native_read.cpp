// Minimal transport adapter; actual grading uses the pinned Lab C++ header.
// Each input line: grader TAB hex-encoded UTF-8 bytes. Each output: hex or "-".
#include "labnn/eval_panel.h"
#include <iostream>
#include <stdexcept>
#include <string>
#include <string_view>

namespace ep = labnn::eval_panel;
int nibble(char c) {
    if (c >= '0' && c <= '9') return c-'0';
    if (c >= 'a' && c <= 'f') return c-'a'+10;
    throw std::runtime_error("invalid hex input");
}
std::string decode(std::string_view s) {
    if (s.size()%2) throw std::runtime_error("odd hex length");
    std::string out;
    out.reserve(s.size()/2);
    for (std::size_t i=0;i<s.size();i+=2)
        out.push_back(static_cast<char>(16*nibble(s[i])+nibble(s[i+1])));
    return out;
}
std::string encode(std::string_view s) {
    constexpr std::string_view digits="0123456789abcdef";
    std::string out;
    out.reserve(s.size()*2);
    for (unsigned char c : s) {
        out.push_back(digits[c>>4]);
        out.push_back(digits[c&15]);
    }
    return out;
}
int main() {
    try {
        std::string line;
        while (std::getline(std::cin,line)) {
            const auto at=line.find('\t');
            if (at==std::string::npos) throw std::runtime_error("missing separator");
            const auto g=line.substr(0,at);
            if (g!="logic" && g!="value") throw std::runtime_error("unsupported grader");
            const auto raw=decode(std::string_view(line).substr(at+1));
            const auto got=ep::read(ep::grader(g),raw);
            std::cout << (got ? encode(*got) : "-") << '\n';
        }
        return std::cin.bad()?1:0;
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 2;
    }
}

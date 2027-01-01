// Independent prompt parser, exact signed arithmetic and shortcut census.
#include <nlohmann/json.hpp>
#include <charconv>
#include <climits>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <limits>
#include <map>
#include <optional>
#include <set>
#include <stdexcept>
#include <string>
#include <string_view>

using json = nlohmann::json;
using Int = std::int64_t;

void need(bool condition, std::string_view description) {
    if (!condition) throw std::runtime_error(std::string(description));
}

std::string_view cut(std::string_view& input, std::string_view delimiter) {
    const auto end = input.find(delimiter);
    need(end != input.npos, "missing delimiter");
    const auto part = input.substr(0, end);
    input.remove_prefix(end + delimiter.size());
    return part;
}

Int number(std::string_view value) {
    Int integer = 0;
    const auto [end, error] = std::from_chars(value.data(), value.data() + value.size(), integer);
    need(error == std::errc{} && end == value.data() + value.size(), "invalid literal");
    need(integer > -(Int{1} << 54) && integer < (Int{1} << 54), "operand outside signed audit bounds");
    return integer;
}

std::string_view cell(std::string_view& line, std::string_view delimiter) {
    cut(line, ": ");
    return cut(line, delimiter);
}

std::string op_of(std::string_view query) {
    if (query.starts_with("Compare the first value") || query.starts_with("Порівняйте перше значення")) return "cmp";
    if (query.starts_with("Give the exact sum") || query.starts_with("Подайте точну суму")) return "add";
    if (query.starts_with("Subtract the second value") || query.starts_with("Відніміть друге значення")) return "sub";
    throw std::runtime_error("unknown question");
}

template <typename T>
T evaluate(std::string_view op, T a, T b) {
    if (op == "cmp") return T((a > b) - (a < b));
    if (op == "sub") return a - b;
    return a + b;
}

Int tail(std::string_view value, size_t width) {
    const bool negative = value.starts_with("-");
    if (negative) value.remove_prefix(1);
    if (value.size() > width) value.remove_prefix(value.size() - width);
    const auto parsed = number(value);
    return negative ? -parsed : parsed;
}

Int digits_compare(std::string_view left, std::string_view right) {
    const bool negative = left.starts_with("-");
    if (negative != right.starts_with("-")) return negative ? -1 : 1;
    const int comparison = left.size() == right.size() ? (left > right) - (left < right)
                                                     : (left.size() > right.size()) - (left.size() < right.size());
    return negative ? -comparison : comparison;
}

int main(int argc, char** argv) try {
    static_assert(std::numeric_limits<float>::is_iec559 && std::numeric_limits<float>::digits == 24);
    need(argc == 3, "usage: oracle INPUT KEY");
    std::ifstream inputs(argv[1]), keys(argv[2]);
    need(inputs.good() && keys.good(), "cannot open audit files");
    std::string input_line, key_line;
    std::map<std::string, std::map<std::string, size_t>> counts;
    std::map<std::string, std::map<std::string, bool>> complete;
    std::set<std::string> ids, prompts, golds;
    std::map<std::string, std::map<bool, std::set<Int>>> gaps;
    while (std::getline(inputs, input_line)) {
        need(bool(std::getline(keys, key_line)), "missing key row");
        const auto input = json::parse(input_line);
        const auto key = json::parse(key_line);
        need(input.size() == 2 && input.contains("id") && input.contains("prompt"), "input is not id,prompt only");
        const auto id = input.at("id").get<std::string>();
        need(input.at("id") == key.at("id") && ids.insert(id).second, "ID alignment");
        const auto text = input.at("prompt").get<std::string>();
        need(prompts.insert(text).second, "duplicate prompt");
        std::string_view lines = text;
        auto clues = cut(lines, "\n");
        const auto a_text = cell(clues, ". ");
        const auto b_text = cell(clues, ".");
        need(clues.empty(), "unexpected ledger suffix");
        const auto op = op_of(cut(lines, "\n"));
        need(op == key.at("op").get<std::string>(), "question operator mismatch");
        const bool missing = b_text == "unrecorded" || b_text == "не записано";
        const auto a = number(a_text);
        const auto b = missing ? Int{0} : number(b_text);
        const auto pair = key.at("source_pair").get<std::vector<Int>>();
        need(pair.size() == 2, "source pair arity");
        const auto x = pair[0], y = pair[1];
        const auto gap = key.at("gap").get<Int>();
        const bool alias = key.at("source_alias").get<bool>();
        const auto source_band = key.at("band").get<int>();
        const auto cluster = key.at("cluster").get<std::string>();
        need((a == x || a == y || a == -x || a == -y) &&
             (missing || b == x || b == y || b == -x || b == -y), "operand outside source pair");
        need(x != y && x % 10000 == y % 10000 && std::abs(x-y) == gap, "pair suffix or distance mismatch");
        need((float(x) == float(y)) == alias, "FP32 alias mismatch");
        need((Int{1} << source_band) <= std::min(x, y) &&
             std::max(x, y) < (Int{1} << (source_band + 1)), "pair band mismatch");
        gaps[cluster][alias].insert(gap);
        const auto gold = key.at("answer").get<std::string>();
        need((missing ? "unknown" : std::to_string(evaluate(op, a, b))) == gold, "exact answer mismatch");
        golds.insert(gold);
        const Int last_raw = evaluate(op == "cmp" ? "sub" : op, tail(a_text, 1), missing ? 0 : tail(b_text, 1));
        const Int centered = ((last_raw % 10) + 15) % 10 - 5;
        const std::map<std::string, std::string> predictions{
            {"last_digit_centered", missing ? "unknown" : std::to_string(op == "cmp" ? (centered > 0) - (centered < 0) : centered)},
            {"last_four_signed", missing ? "unknown" : std::to_string(evaluate(op, tail(a_text, 4), tail(b_text, 4)))},
            {"digit_string_compare_else_copy", missing ? "unknown" : (op == "cmp" ? std::to_string(digits_compare(a_text, b_text)) : std::string(a_text))},
            {"fp32", missing ? "unknown" : std::to_string(Int(evaluate(op, float(a), float(b))))},
        };
        const auto lang = key.at("lang").get<std::string>();
        for (const auto& [name, guess] : predictions) {
            const bool correct = guess == gold;
            counts[name]["correct"] += correct;
            counts[name][lang + "/" + op + (alias ? "/alias" : "/nonalias")] += correct;
            auto [it, inserted] = complete[name].try_emplace(cluster, true);
            it->second = it->second && correct;
        }
    }
    need(!std::getline(keys, key_line), "extra key row");
    need(ids.size() == 7168 && gaps.size() == 128, "coverage mismatch");
    for (const auto& [cluster, arms] : gaps)
        need(arms.size() == 2 && arms.at(true).size() == 1 && arms.at(true) == arms.at(false), "unmatched cluster gap");
    for (const auto& [name, clusters] : complete) {
        counts[name]["complete_clusters"] = 0;
        for (const auto& [cluster, passed] : clusters) counts[name]["complete_clusters"] += passed;
        need(counts[name]["complete_clusters"] < 128, "shortcut solves every cluster");
    }
    std::cout << json{{"rows", ids.size()}, {"clusters", gaps.size()}, {"distinct_answers", golds.size()},
                      {"shortcut_correct_rows", counts}}.dump(2) << '\n';
} catch (const std::exception& error) {
    std::cerr << error.what() << '\n';
    return 1;
}

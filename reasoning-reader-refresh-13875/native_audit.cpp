#include "formal_stage_common.h"
#include "labnn/reasoning/local_pointer.h"
#include "labnn/reasoning/scope_pointer.h"
#include <iostream>
#include <set>

int main(int argc, char** argv) {
    using namespace labnn::reasoning;
    if (argc < 3) return 2;
    const auto tokenize = formal_stage::qwen_tokenizer(std::filesystem::path(argv[1]));
    for (int n = 2; n < argc; ++n) {
        nlohmann::json skipped = nlohmann::json::object();
        const auto rows = formal_stage::read_split(argv[n], tokenize, 0, skipped);
        long prompts = 0, answers = 0, statements = 0, brackets = 0, plain = 0, local = 0;
        long bracket_rows = 0, plain_rows = 0, local_rows = 0, active = 0, wrong = 0;
        long max_prompt = 0, max_answer = 0, formal_checked = 0;
        const auto strict = n != 2;
        for (const auto& row : rows) {
            const auto& layout = row.glue.layout;
            const auto& gold = *row.glue.target;
            prompts += row.ids.size();
            answers += row.answer.size();
            max_prompt = std::max(max_prompt, long(row.ids.size()));
            max_answer = std::max(max_answer, long(row.answer.size()));
            statements += layout.statements();
            bool has_bracket = false, has_plain = false;
            const auto check_read = [&](int64_t sentence, int64_t slot, int64_t role, int64_t key) {
                const auto& expected = gold.statements.at(sentence);
                return expected.slot == slot && expected.role.at(role) == key;
            };
            for (const auto& hint : scope_pointers(layout, row.prompt)) {
                const auto [start, end] = layout.sentences.at(hint.sentence);
                if (row.prompt.substr(start, end-start).find('(') != std::string::npos) {
                    ++brackets;
                    has_bracket = true;
                } else {
                    ++plain;
                    has_plain = true;
                }
                const auto slot = hint.sign > 0 ? slot_r_if : slot_r_ifnot;
                if (!check_read(hint.sentence, slot, role_trait, hint.premise) ||
                    !check_read(hint.sentence, slot, role_trait2, hint.conclusion)) ++wrong;
            }
            std::set<int64_t> local_statements;
            if (local_pointer_enabled()) {
                local_pointer_hints(layout, [&](int64_t sentence, int64_t slot, int64_t role, int64_t key) {
                    local_statements.insert(sentence);
                    if (!check_read(sentence, slot, role, key)) ++wrong;
                });
            }
            local += local_statements.size();
            local_rows += !local_statements.empty();
            bracket_rows += has_bracket;
            plain_rows += has_plain;
            active += has_bracket || has_plain || !local_statements.empty();
            if (strict) {
                if (solve(row.problem).value_or("-") != row.answer_text)
                    throw std::runtime_error("exact engine label mismatch: " + row.id);
                ++formal_checked;
            }
        }
        std::cout << nlohmann::json{
            {"file", std::filesystem::path(argv[n]).filename().string()},
            {"valid_rows", rows.size()}, {"skipped", skipped},
            {"formal_oracle_rows", formal_checked}, {"activation_rows", active},
            {"bracket_statements", brackets}, {"plain_statements", plain}, {"local_statements", local},
            {"bracket_rows", bracket_rows}, {"plain_rows", plain_rows}, {"local_rows", local_rows},
            {"incorrect_hint_fields", wrong}, {"statements", statements},
            {"prompt_tokens", prompts}, {"answer_tokens", answers},
            {"prompt_max", max_prompt}, {"answer_max", max_answer}
        }.dump() << '\n';
    }
}

// Use the same CPU reader, prefix decoder and numeric/token layout as Stage C.
#include "formal_stage_c_text.h"
#include "labnn/sha2.h"

#include <fstream>
#include <iostream>

int main(int argc, char** argv) try {
    if (argc != 5) throw std::invalid_argument("usage: native_number_scan TOKENIZER PACK EXCLUSIONS HITS");
    const auto tokenizer = std::make_shared<const labnn::QwenTokenizer>(argv[1]);
    const auto tokenize = formal_stage::qwen_tokenizer(tokenizer);
    const auto detokenize = formal_stage::qwen_detokenizer(tokenizer);
    const auto prefixes = formal_stage::qwen_replay_prefix_decoder(tokenizer);
    formal_stage::TextReader reader(tokenize);
    formal_stage::TextReader::Shape shape;
    shape.tokens = 512;
    shape.answer_cap = shape.tokens / 2;
    std::set<std::string> excluded;
    formal_stage::TextReader::lines(argv[3], [&](const std::string& line) {
        excluded.insert(formal_stage::json::parse(line).at("id").get<std::string>());
        return true;
    });
    shape.left_out = &excluded;
    std::ofstream hits(argv[4]);
    hits << "id\tgroup\ttopic\tlanguage\tstatement_max\tquestion_max\n";
    std::size_t total = 0, left = 0, text_skips = 0, layout_skips = 0, statement_gt = 0, statement_ge = 0;
    std::size_t query_gt = 0, query_ge = 0, tokens = 0, answer_tokens = 0;
    formal_stage::TextReader::lines(argv[2], [&](const std::string& line) {
        ++total;
        const auto result = reader.row(line, shape);
        if (result.why == "left out") { ++left; return true; }
        if (!result.piece) { ++text_skips; return true; }
        const auto& piece = *result.piece;
        const auto split = piece.answer_from > 0 && piece.answer_from < int64_t(piece.ids.size());
        const auto begin_answer = split ? piece.answer_from : int64_t(piece.ids.size() / 2);
        const std::vector<int64_t> prompt(piece.ids.begin(), piece.ids.begin() + begin_answer);
        const auto text = formal_stage::replay_prefix_text(prompt, detokenize, prefixes);
        if (!text) { ++layout_skips; return true; }
        const auto layout = labnn::reasoning::layout_prompt(text->prompt, text->sentence_ends, text->prompt.size());
        if (!layout || !labnn::reasoning::token_layout(*layout, text->token_ends)) { ++layout_skips; return true; }
        int64_t stm = -1, query = -1;
        for (const auto& n : layout->numbers) {
            auto& target = n.sentence == int64_t(layout->statements()) ? query : stm;
            target = std::max(target, n.value);
        }
        tokens += piece.ids.size();
        answer_tokens += piece.ids.size() - size_t(begin_answer);
        statement_gt += stm > 1'000'000;
        statement_ge += stm >= 1'000'000;
        query_gt += query > 1'000'000;
        query_ge += query >= 1'000'000;
        if (std::max(stm, query) >= 1'000'000)
            hits << piece.id << '\t' << piece.group << '\t' << piece.topic << '\t' << piece.language
                 << '\t' << stm << '\t' << query << '\n';
        return true;
    });
    hits.close();
    if (!hits) throw std::runtime_error("cannot write native numeric hits");
    std::cout << formal_stage::json({
        {"rows",total},{"excluded",left},{"text_skips",text_skips},{"layout_skips",layout_skips},
        {"statement_gt_1m",statement_gt},{"statement_ge_1m",statement_ge},
        {"question_gt_1m",query_gt},{"question_ge_1m",query_ge},{"sequence_tokens",tokens},
        {"answer_tokens",answer_tokens},{"cap",shape.tokens},{"pack_sha256",labnn::sha2::file_sha256(argv[2])},
        {"tokenizer_sha256",labnn::sha2::file_sha256(std::filesystem::path(argv[1])/"tokenizer.json")}
    }).dump(2) << '\n';
    return 0;
} catch (const std::exception& err) { std::cerr << err.what() << '\n'; return 1; }

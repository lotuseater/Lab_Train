#include "formal_stage_c_replay_text_row.h"
#include "formal_stage_c_text.h"
#include "formal_stage_tokenizer_callbacks.h"
#include "labnn/replay_effective_identity.h"

#include <algorithm>
#include <iostream>
#include <map>
#include <set>

struct Counts {
    size_t rows = 0;
    size_t prompt = 0;
    size_t answer = 0;
    size_t max_length = 0;
    size_t max_statements = 0;
};

int main(int argc, char** argv) try {
    if (argc != 5) throw std::invalid_argument("tokenizer-directory file exclusion-file node-capacity");
    const auto tok = std::make_shared<const labnn::QwenTokenizer>(std::filesystem::path(argv[1]));
    formal_stage::TextReader reader(formal_stage::qwen_tokenizer(tok));
    const auto detok = formal_stage::qwen_detokenizer(tok);
    const auto prefixes = formal_stage::qwen_replay_prefix_decoder(tok);
    const auto capacity = std::stoull(argv[4]);
    std::set<std::string> exclusions;
    formal_stage::TextReader::lines(argv[3], [&](const std::string& line) {
        exclusions.insert(formal_stage::json::parse(line).at("id").get<std::string>());
        return true;
    });
    const auto pieces = reader.read(argv[2], 3201, 384, "text", false, nullptr, &exclusions, 1, 192);
    if (pieces.size() != 3200 || reader.rows_left_out != 0)
        throw std::runtime_error("effective row count or exclusion mismatch");
    std::set<std::string> seen;
    std::map<std::string, Counts> counts;
    labnn::ReplayEffectiveIdentity identity(formal_stage::TextReader::version);
    size_t history = 0, answers = 0;
    for (const auto& piece : pieces) {
        if (!seen.insert(piece.id).second || piece.answer_from <= 0 || piece.answer_tokens <= 0 ||
            piece.answer_from != piece.prompt_tokens || size_t(piece.answer_from + piece.answer_tokens) != piece.ids.size())
            throw std::runtime_error("duplicate, unsplit or truncated row " + piece.id);
        const auto p = piece.ids.begin() + piece.answer_from;
        const auto row = formal_stage::text_row(std::vector<int64_t>(piece.ids.begin(), p),
                                               std::vector<int64_t>(p, piece.ids.end()), detok, prefixes);
        if (!row || row->glue.layout.statements() > capacity)
            throw std::runtime_error("rejected formaliser layout " + piece.id);
        auto& count = counts[piece.language + "/" + piece.topic];
        ++count.rows;
        count.prompt += piece.prompt_tokens;
        count.answer += row->answer.size();
        count.max_length = std::max(count.max_length, piece.ids.size());
        count.max_statements = std::max(count.max_statements, size_t(row->glue.layout.statements()));
        answers += row->answer.size();
        if (piece.topic.starts_with("memory-history-")) history += row->answer.size();
        const auto& layout = row->glue.tokens;
        identity.row({piece.id, piece.topic, row->prompt, row->ids, row->answer,
                      layout.word_token, layout.number_token, layout.sentence_end,
                      layout.token_sentence, layout.token_position});
    }
    if (history * 100 < answers * 15) throw std::runtime_error("history target dose below 15%");
    formal_stage::json out = {{"raw_sha256", labnn::sha2::file_sha256(argv[2])},
        {"effective_sha256", identity.finish({})}, {"rows", seen.size()}, {"history_targets", history},
        {"total_targets", answers}, {"excluded_rows", reader.rows_left_out}, {"node_capacity", capacity}};
    for (const auto& [key, c] : counts) out["strata"][key] = {{"rows", c.rows},
        {"prompt", c.prompt}, {"answer", c.answer}, {"max_length", c.max_length}, {"max_statements", c.max_statements}};
    std::cout << out.dump(2) << '\n';
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}

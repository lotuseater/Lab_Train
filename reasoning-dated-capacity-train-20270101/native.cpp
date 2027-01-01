#include "formal_stage_c_dated_replay.h"
#include "formal_stage_c_replay_text_row.h"
#include "formal_stage_tokenizer_callbacks.h"

#include <iostream>
#include <map>
#include <set>
#include <stdexcept>

int main(int argc, char** argv) try {
    using formal_stage::json;
    namespace fs = std::filesystem;
    if (argc != 3) throw std::invalid_argument("usage: native TOKENIZER_DIR DATA_DIR");
    const fs::path tokenizer_dir(argv[1]), data(argv[2]);
    const auto manifest = json::parse(labnn::sha2::read_file(data / "MANIFEST.json"));
    const auto tokenizer_sha = labnn::sha2::file_sha256(tokenizer_dir / "tokenizer.json");
    if (tokenizer_sha != manifest.at("tokenizer_sha256").get<std::string>())
        throw std::invalid_argument("unexpected tokenizer");
    const auto tok = std::make_shared<const labnn::QwenTokenizer>(tokenizer_dir);
    const auto tokenize = formal_stage::qwen_tokenizer(tok);
    const auto detokenize = formal_stage::qwen_detokenizer(tok);
    const auto prefixes = formal_stage::qwen_replay_prefix_decoder(tok);
    const auto files = manifest.at("files");
    const auto bank = formal_stage::dated_replay::read((data / "train.jsonl.gz").string(),
        files.at("train.jsonl.gz").at("sha256").get<std::string>(), tokenize, 512, 480, 64, {});
    if (bank.pieces.size() != 480 || bank.with_history != 480 || bank.normalized != 0)
        throw std::runtime_error("invalid replay row count or normalization");
    if (labnn::sha2::file_sha256(data / "index.jsonl.gz") != files.at("index.jsonl.gz").at("sha256").get<std::string>())
        throw std::runtime_error("index SHA mismatch");
    std::map<std::string, json> index;
    for (const auto& line : labnn::read_text_lines(data / "index.jsonl.gz", 1024 * 1024)) {
        auto row = json::parse(line);
        const auto id = row.at("id").get<std::string>();
        if (!index.emplace(id, std::move(row)).second) throw std::runtime_error("duplicate index id");
    }
    if (index.size() != bank.pieces.size()) throw std::runtime_error("index size mismatch");
    json rows = json::array();
    std::map<size_t, std::map<std::string, size_t>> totals;
    size_t max_prompt = 0, max_answer = 0, max_total = 0, memory_item_max = 0;
    for (const auto& piece : bank.pieces) {
        const auto split = piece.ids.begin() + piece.answer_from;
        const auto row = formal_stage::text_row(std::vector<int64_t>(piece.ids.begin(), split),
            std::vector<int64_t>(split, piece.ids.end()), detokenize, prefixes);
        const auto& h = *bank.histories.at(piece.id);
        const auto& ref = index.at(piece.id);
        const auto width = ref.at("visible_nodes").get<size_t>();
        if (!row || row->answer.empty() || h.versions.size() != width || piece.language != ref.at("language").get<std::string>() ||
            row->glue.layout.statements() > 64 || row->ids.size() + row->answer.size() > 512)
            throw std::runtime_error("unexpected formalized row: " + piece.id);
        if (row->answer.size() != static_cast<size_t>(piece.answer_tokens))
            throw std::runtime_error("answer-span length mismatch: " + piece.id);
        size_t memory_tokens = 0;
        for (const auto& ids : h.ids) {
            memory_tokens += ids.size();
            memory_item_max = std::max(memory_item_max, ids.size());
        }
        totals[width][piece.language] += row->answer.size();
        max_prompt = std::max(max_prompt, row->ids.size());
        max_answer = std::max(max_answer, row->answer.size());
        max_total = std::max(max_total, row->ids.size() + row->answer.size());
        rows.push_back({{"id",piece.id},{"visible_nodes",width},{"language",piece.language},
                        {"prompt_tokens",row->ids.size()},{"answer_tokens",row->answer.size()},
                        {"memory_item_tokens_total",memory_tokens}});
    }
    json dose = json::object();
    for (const auto& [width, langs] : totals)
        dose[std::to_string(width)] = langs;
    std::cout << json{{"tokenizer_sha256",tokenizer_sha},{"train_sha256",bank.sha256},
        {"rows",std::move(rows)},{"node_capacity",64},{"replay_token_cap",512},
        {"max_prompt_tokens",max_prompt},{"max_answer_tokens",max_answer},{"max_total_tokens",max_total},
        {"max_memory_item_tokens",memory_item_max},{"answer_token_dose_by_width_and_language",dose}}.dump(2) << '\n';
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}

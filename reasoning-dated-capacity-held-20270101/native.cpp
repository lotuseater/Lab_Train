#include "formal_stage_c_dated_free.h"
#include "formal_stage_tokenizer_callbacks.h"

#include <filesystem>
#include <iostream>
#include <map>
#include <stdexcept>

int main(int argc, char** argv) try {
    using formal_stage::json;
    namespace fs = std::filesystem;
    if (argc != 4)
        throw std::invalid_argument("usage: native TOKENIZER_DIR DATA_DIR quality|rejection");
    const fs::path tokenizer_dir(argv[1]), data(argv[2]);
    const std::string mode(argv[3]);
    if (mode != "quality" && mode != "rejection")
        throw std::invalid_argument("expected quality or rejection");
    const auto tokenizer_sha = labnn::sha2::file_sha256(tokenizer_dir / "tokenizer.json");
    if (tokenizer_sha != "fe000e3ed39ed12b8d2481d527d44f93c65d37e87645d2dcc80d1bf9d50d2927")
        throw std::invalid_argument("expected deployed 2B/9B tokenizer");
    const auto tok = std::make_shared<const labnn::QwenTokenizer>(tokenizer_dir);
    const auto tokenize = formal_stage::qwen_tokenizer(tok);
    const auto decode = formal_stage::qwen_detokenizer(tok);
    const auto prefixes = formal_stage::qwen_replay_prefix_decoder(tok);
    const auto manifest = json::parse(labnn::sha2::read_file(data / "MANIFEST.json"));
    const auto read = [&](const std::string& arm, size_t capacity) {
        const auto prompts = mode + "/prompts.jsonl.gz";
        const auto history = mode + "/" + arm + ".jsonl.gz";
        const auto& files = manifest.at("files");
        return formal_stage::dated_free::read(data / prompts, files.at(prompts).at("sha256").get<std::string>(),
            data / history, files.at(history).at("sha256").get<std::string>(), tokenize, decode, prefixes, capacity);
    };
    if (mode == "rejection") {
        const auto known = read("correct", 65);
        if (known.rows.size() != 1 || known.rows[0].history->versions.size() != 65)
            throw std::runtime_error("diagnostic did not materialize exactly 65 visible nodes");
        try {
            (void)read("correct", 64);
        } catch (const std::invalid_argument& e) {
            const auto expected = "dated free: visible history exceeds node capacity: " + known.rows[0].id;
            if (e.what() != expected) throw;
            std::cout << json{{"accepted_with_capacity",65},{"rejected_with_capacity",64},
                              {"visible",65},{"error",expected},{"tokenizer_sha256",tokenizer_sha}}.dump(2) << '\n';
            return 0;
        }
        throw std::runtime_error("reader accepted 65 visible nodes at capacity 64");
    }
    std::map<std::string, json> keys;
    const std::string key_path = "quality/key.jsonl.gz";
    if (labnn::sha2::file_sha256(data / key_path) != manifest.at("files").at(key_path).at("sha256").get<std::string>())
        throw std::runtime_error("scoring key SHA mismatch");
    for (const auto& line : labnn::read_text_lines(data / key_path, 1024 * 1024)) {
        auto entry = json::parse(line);
        const auto id = entry.at("id").get<std::string>();
        if (!keys.emplace(id, std::move(entry)).second)
            throw std::runtime_error("duplicate scoring id");
    }
    json rows = json::array();
    for (const std::string arm : {"correct", "stale", "swapped"}) {
        const auto panel = read(arm, 64);
        if (panel.rows.size() != keys.size()) throw std::runtime_error("key/panel size differs");
        for (size_t i = 0; i < panel.rows.size(); ++i) {
            const auto& row = panel.rows[i];
            const auto& prompt = panel.prompts.at(i);
            const auto& key = keys.at(row.id);
            const auto expected = key.at("visible_nodes").get<size_t>();
            const auto answer = key.at("answers").at(arm).get<std::string>();
            const auto answer_ids = tokenize(answer).ids;
            const auto absent_ids = tokenize(key.at("answers").at("absent").get<std::string>()).ids;
            if (!row.history || row.history->versions.size() != expected || !row.answer.empty() ||
                row.ids.size() + size_t(prompt.cap) > 512 || answer_ids.empty() || absent_ids.empty() ||
                answer_ids.size() + 1 > size_t(prompt.cap) || absent_ids.size() + 1 > size_t(prompt.cap))
                throw std::runtime_error("capacity, prompt-only or token-budget mismatch: " + row.id);
            size_t memory_tokens = 0, max_memory_item = 0;
            for (const auto& ids : row.history->ids) {
                memory_tokens += ids.size();
                max_memory_item = std::max(max_memory_item, ids.size());
            }
            rows.push_back({{"id",row.id},{"arm",arm},{"language",key.at("language")},
                            {"visible_nodes",expected},{"prompt_tokens",row.ids.size()},
                            {"answer_tokens",answer_ids.size()},{"absent_answer_tokens",absent_ids.size()},
                            {"max_new_tokens",prompt.cap},{"visible_memory_tokens",memory_tokens},
                            {"max_memory_item_tokens",max_memory_item}});
        }
    }
    std::cout << json{{"tokenizer_sha256",tokenizer_sha},{"context_limit",512},{"node_capacity",64},
                      {"teacher_answer_excludes_eos",true},{"rows",std::move(rows)}}.dump(2) << '\n';
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}

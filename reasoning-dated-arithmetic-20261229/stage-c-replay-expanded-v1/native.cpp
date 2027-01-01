#include "formal_stage_c_dated_replay.h"
#include "formal_stage_c_replay_text_row.h"
#include "formal_stage_tokenizer_callbacks.h"
#include "labnn/replay_effective_identity.h"

#include <fstream>
#include <iostream>
#include <map>
#include <stdexcept>

struct Totals {
    size_t rows = 0, prompt = 0, answer = 0, max_prompt = 0, max_answer = 0, max_length = 0;
};

int main(int argc, char** argv) try {
    if (argc != 7) throw std::invalid_argument("usage: native TOKENIZER_DIR BANK SHA HELD_IDS CAP ROW_COUNT");
    const auto tok = std::make_shared<const labnn::QwenTokenizer>(std::filesystem::path(argv[1]));
    const auto tokenizer = formal_stage::qwen_tokenizer(tok);
    const auto detokenizer = formal_stage::qwen_detokenizer(tok);
    const auto prefixes = formal_stage::qwen_replay_prefix_decoder(tok);
    std::ifstream held_file(argv[4]);
    if (!held_file) throw std::runtime_error("cannot open held IDs");
    std::set<std::string> held;
    for (std::string id; std::getline(held_file,id);) held.insert(id);
    if (held.size()!=5808) throw std::runtime_error("wrong held exclusion count");
    const size_t cap=std::stoul(argv[5]);
    constexpr size_t nodes=64;
    const size_t row_cap=std::stoul(argv[6]);
    const auto bank=formal_stage::dated_replay::read(argv[2],argv[3],tokenizer,cap,row_cap,nodes,held);
    if (bank.pieces.size()!=row_cap || bank.with_history!=row_cap || bank.normalized!=0)
        throw std::runtime_error("expected every row complete and normalized");
    std::map<std::string,Totals> stats;
    size_t max_layout=0, max_visible=0, max_memory_item_tokens=0;
    labnn::ReplayEffectiveIdentity identity(formal_stage::TextReader::version);
    for (const auto& part : bank.pieces) {
        const auto split=part.ids.begin()+part.answer_from;
        const auto row=formal_stage::text_row(std::vector<int64_t>(part.ids.begin(),split),
                                              std::vector<int64_t>(split,part.ids.end()),detokenizer,prefixes);
        if (!row || row->glue.layout.statements()>nodes || row->answer.empty())
            throw std::runtime_error("replay formaliser refused "+part.id);
        const auto& history=*bank.histories.at(part.id);
        max_visible=std::max(max_visible,history.versions.size());
        for (const auto& ids:history.ids) max_memory_item_tokens=std::max(max_memory_item_tokens,ids.size());
        auto& stat=stats[part.language];
        ++stat.rows;
        stat.prompt+=row->ids.size();
        stat.answer+=row->answer.size();
        stat.max_prompt=std::max(stat.max_prompt,row->ids.size());
        stat.max_answer=std::max(stat.max_answer,row->answer.size());
        stat.max_length=std::max(stat.max_length,row->ids.size()+row->answer.size());
        max_layout=std::max(max_layout,size_t(row->glue.layout.statements()));
        const auto& l=row->glue.tokens;
        identity.row({part.id,part.topic,row->prompt,row->ids,row->answer,l.word_token,l.number_token,
                      l.sentence_end,l.token_sentence,l.token_position});
    }
    formal_stage::json result={{"rows",bank.pieces.size()},{"with_history",bank.with_history},
        {"max_visible_versions",max_visible},{"visible_versions",bank.visible_versions},
        {"max_history_item_tokens",max_memory_item_tokens},{"max_layout_statements",max_layout},
        {"token_cap",cap},{"node_capacity",nodes},{"held_ids",held.size()},{"normalized",bank.normalized},
        {"source_sha256",bank.sha256},
        {"effective_sha256",formal_stage::dated_replay::effective_identity(identity.finish({}),bank.sha256)}};
    for (const auto& [lang,s]:stats)
        result["language"][lang]={{"rows",s.rows},{"prompt_tokens",s.prompt},{"answer_tokens",s.answer},
            {"max_prompt_tokens",s.max_prompt},{"max_answer_tokens",s.max_answer},{"max_total_tokens",s.max_length}};
    std::cout<<result.dump(2)<<'\n';
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}

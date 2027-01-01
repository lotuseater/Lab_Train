// Compile in the exact Stage-C TextReader CPU target context (see README).
// No model weights, GPU, training, held rows, or heuristic tokenizer.
#include "formal_stage_c_text.h"
#include "formal_stage_c_replay_text_row.h"
#include "formal_stage_c_tokenizer_encoding.h"
#include "formal_stage_tokenizer_callbacks.h"
#include "labnn/replay_effective_identity.h"
#include <filesystem>
#include <fstream>
#include <iostream>
#include <set>
#include <map>

using namespace formal_stage;
namespace {
constexpr std::string_view source_sha="c95e4c3b0cfaa51440d91daa46f7a0ef3f940902150237041132483a5cc512cd";
constexpr std::string_view tokenizer_sha="fe000e3ed39ed12b8d2481d527d44f93c65d37e87645d2dcc80d1bf9d50d2927";
constexpr std::string_view encoding_sha="dec0779b34b9600c4b6dc80143451d80df316e471fdca09619e074618f5a72c1";
void require(bool x,const char* why){if(!x)throw std::runtime_error(why);}
struct Pins { std::string source,tokenizer,encoding; bool operator==(const Pins&) const=default; };
Pins verify(const std::filesystem::path& dir,const std::filesystem::path& file){
    Pins p{labnn::sha2::file_sha256(file),tokenizer_identity::digest(dir,false),tokenizer_identity::encoding_digest(dir,false)};
    require(p.source==source_sha,"candidate source digest mismatch"); require(p.tokenizer==tokenizer_sha && p.encoding==encoding_sha,"exact 2B encoder required");
    return p;
}
}
int main(int argc,char**argv){
    try{
        if(argc!=4){std::cerr<<"usage: candidate_metadata MODEL_TOKENIZER_DIR CANDIDATES.jsonl RESULT.json\n";return 2;}
        const std::filesystem::path dir=argv[1],file=argv[2],out=argv[3];
        const auto pin=verify(dir,file);
        auto tok=std::make_shared<const labnn::QwenTokenizer>(dir);
        const auto decode=qwen_detokenizer(tok);
        const auto prefixes=qwen_replay_prefix_decoder(tok);
        const TextReader reader(qwen_tokenizer(tok));
        const TextReader::Shape shape{384,"text",false,nullptr,192};
        std::set<std::string> ids,worlds;
        json rows=json::array();std::map<std::string,std::size_t> by_lang,admitted,reject;
        size_t n=0;
        TextReader::lines(file.string(),[&](const std::string& line){
            ++n;auto j=json::parse(line);
            const auto id=j.at("id").get<std::string>(),world=j.at("group_id").get<std::string>(),lang=j.at("language").get<std::string>(),topic=j.at("topic").get<std::string>();
            require(id.starts_with("hope-long-ordinary-20270101-r2-")&&world==id+"-world"&&ids.insert(id).second&&worlds.insert(world).second,
                "bad or duplicate candidate identity");
            require(lang=="en"||lang=="uk","invalid candidate language");
            require(topic=="ordinary-long-math-control"||topic=="ordinary-long-language-logic","invalid candidate topic");
            ++by_lang[lang];
            const auto r=reader.row(line,shape);
            if(!r.piece){++reject["no_piece"];return true;}
            const auto& p=*r.piece;
            const auto P=p.answer_from,T=static_cast<int64_t>(p.ids.size()),A=T-P;
            if(!(P>0&&A>0&&P==p.prompt_tokens&&A==p.answer_tokens&&T<=384&&A<=192)){
                ++reject["cut_or_unsplit"];return true;
            }
            std::vector<int64_t> pi(p.ids.begin(),p.ids.begin()+P),ai(p.ids.begin()+P,p.ids.end());
            const auto layout=text_row(pi,ai,decode,prefixes);
            if(!layout||layout->answer.empty()){++reject["layout"];return true;}
            const auto& t=layout->glue.tokens;
            labnn::ReplayEffectiveIdentity h(TextReader::version);
            h.row({id,topic,layout->prompt,layout->ids,layout->answer,t.word_token,t.number_token,t.sentence_end,t.token_sentence,t.token_position});
            ++admitted[lang];
            rows.push_back(json::array({id,world,topic,lang,P,A,true,layout->glue.layout.statements(),h.finish({})}));
            return true;
        });
        require(n==79872&&by_lang["en"]==73728&&by_lang["uk"]==6144,"candidate corpus count mismatch");
        require(verify(dir,file)==pin,"source/tokenizer changed");
#ifndef LABNN_QWEN_NO_PCRE2
        constexpr auto split="PCRE2";
#else
        constexpr auto split="no-PCRE2";
#endif
        json report{{"schema","ordinary-long-candidate-metadata.v1"},{"source_sha256",pin.source},{"tokenizer_sha256",pin.tokenizer},
            {"encoding_sha256",pin.encoding},{"reader",TextReader::version},{"tokenizer_split",split},{"tokens",384},{"answer_cap",192},
            {"raw_rows",n},{"raw_by_language",by_lang},{"eligible_by_language",admitted},{"rejected",reject},
            {"columns",{"id","world","topic","language","prompt_tokens","answer_tokens","token_layout_ok","node_statements","effective_row_sha256"}},
            {"rows_sha256",labnn::sha2::sha256_hex(rows.dump())},{"rows",std::move(rows)}};
        std::ofstream o(out);o<<report.dump()<<"\n";require(bool(o),"failure writing metadata");
        std::cout<<"candidate_metadata raw "<<n<<", complete layout "<<report.at("rows").size()<<"\n";
        return 0;
    }catch(const std::exception&){std::cerr<<"candidate metadata refused; verify exact inputs and layout\n";return 1;}
}


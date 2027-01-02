#include <nlohmann/json.hpp>
#include <algorithm>
#include <array>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>
using J=nlohmann::json;
using S=std::string;
static void require(bool x,const char* why){if(!x)throw std::runtime_error(why);}
static std::vector<J> rows(const S& path){
    std::ifstream in(path);require(bool(in),"open");std::vector<J> a;
    for(S s;std::getline(in,s);){require(!s.empty(),"blank jsonl");a.push_back(J::parse(s));}
    require(in.eof(),"read");return a;
}
int main(int argc,char**argv)try{
    require(argc==7,"inputs keys selection frames train-inputs output");
    std::map<S,J> inputs,keys,frames;
    auto index=[](const std::vector<J>& a,auto& m){
        for(const auto& x:a)require(m.emplace(x.at("id").template get<S>(),x).second,"duplicate id");
    };
    index(rows(argv[1]),inputs);index(rows(argv[2]),keys);index(rows(argv[4]),frames);
    require(inputs.size()==3120&&keys.size()==3120&&frames.size()==650,"held sizes");
    std::set<S> train_frames;for(const auto& x:rows(argv[5]))for(const auto& f:x.at("frames"))train_frames.insert(f.get<S>());
    std::map<S,S> clean;std::map<S,J> selection;
    for(const auto& x:rows(argv[3])){
        const auto w=x.at("world").get<S>();require(selection.emplace(w,x).second,"duplicate world");
        require(x.at("row_ids").size()==12,"world cells");
        for(const auto& idj:x.at("row_ids")){
            const auto id=idj.get<S>();const auto& p=inputs.at(id);const auto& k=keys.at(id);
            require(p.at("frame_pack")=="held"&&p.at("frames").size()==3&&k.at("world")==w,"held lineage");
            const auto& seq=p.at("frames");auto final=seq.back().get<S>();const auto& f=frames.at(final);
            require(f.at("world")==w&&f.at("role")=="clean"&&f.at("option").is_null(),"clean final");
            if(clean.contains(w))require(clean.at(w)==final,"same final");else clean.emplace(w,final);
            for(const auto& h:seq){require(!train_frames.contains(h.get<S>()),"train frame overlap");require(frames.at(h.get<S>()).at("world")==w,"source frame world");}
        }
    }
    require(selection.size()==65&&clean.size()==65,"source world count");
    std::vector<S> worlds;for(auto& [w,f]:clean){(void)f;worlds.push_back(w);}
    std::map<S,int> use;std::set<S> ids;
    std::ofstream out(argv[6]);require(bool(out),"open output");
    for(std::size_t i=0;i<worlds.size();++i){
        const auto& w=worlds[i];std::vector<S> distractors,source_worlds;
        for(std::size_t k=1;k<=8;++k){
            const auto& v=worlds[(i+k)%worlds.size()];const auto& f=clean.at(v);
            require(v!=w&&!train_frames.contains(f),"no own/train distractor");
            distractors.push_back(f);source_worlds.push_back(v);++use[v];
        }
        require(std::set<S>(distractors.begin(),distractors.end()).size()==8,"distinct distractors");
        for(const auto& id:selection.at(w).at("row_ids"))require(ids.insert(id.get<S>()).second,"unique selected rows");
        const J row={{"world",w},{"group",selection.at(w).at("group")},{"row_ids",selection.at(w).at("row_ids")},
                     {"distractor_frames",distractors},{"distractor_worlds",source_worlds}};
        out<<row.dump()<<'\n';
    }
    require(ids.size()==780&&use.size()==65,"coverage");for(auto& [w,n]:use){(void)w;require(n==8,"balanced use");}
    require(bool(out),"write");
    std::cout<<"65 paired worlds, 780 source rows, 8 distinct clean held distractors/world, each used 8 times\n";
    return 0;
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}

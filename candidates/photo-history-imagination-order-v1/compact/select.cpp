#include "labnative/json.hpp"
#include <array>
#include <algorithm>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <tuple>
#include <vector>
namespace j=labnative::json;using V=j::Value;namespace fs=std::filesystem;
void req(bool x,const char* w){if(!x)throw std::runtime_error(w);}
std::string s(const V&v){req(v.is(V::Kind::string),"expected string");return v.text;}
std::vector<V> rows(const fs::path&p){std::ifstream in(p);req(bool(in),"read input");std::vector<V> r;for(std::string l;std::getline(in,l);)r.push_back(j::parse(l));req(!in.bad()&&!r.empty(),"empty rows");return r;}
std::string strip_language_variant(const std::string& p,const std::string& lang,const std::string& var){
 std::istringstream in(p);std::vector<std::string>a;for(std::string x;std::getline(in,x,'/');)a.push_back(x);
 req(!a.empty()&&a.back()==var&&std::count(a.begin(),a.end(),lang)==1,"pair schema");
 a.pop_back();a.erase(std::remove(a.begin(),a.end(),lang),a.end());
 std::string out;for(auto&x:a){if(!out.empty())out+='/';out+=x;}return out;
}
uint64_t stable(std::string_view s){uint64_t h=14695981039346656037ull;for(unsigned char c:s){h^=c;h*=1099511628211ull;}return h;}
std::string frames(const V& i){return j::dump(i.at("frames"));}
std::string last(const V& i){return s(i.at("frames").items.back());}
int main(int argc,char**argv)try{
 req(argc==3,"usage select DATA_DIR OUTPUT_DIR");fs::path dir=argv[1],out=argv[2];fs::create_directories(out);
 const std::array<std::string,3> variants{"mirror-then-rotate","rotate-then-mirror","undo-last-rotation"};
 const std::array<std::string,2> languages{"en","uk"};
 std::set<std::string> trainworlds,heldworlds;
 for(std::string split:{"train","held-diagnostic"}){
  auto inputs=rows(dir/split/"inputs.jsonl");auto keys=rows(dir/split/"key.jsonl");std::map<std::string,V> input;
  for(auto& i:inputs){req(i.members.size()==4,"unexpected input fields");auto id=s(i.at("id"));req(input.emplace(id,std::move(i)).second,"duplicate input");}
  using GK=std::pair<std::string,std::string>;std::map<GK,std::vector<const V*>> groups;std::set<std::string> ws,ids;
  for(const auto& r:keys){auto world=s(r.at("world")),id=s(r.at("id")),lang=s(r.at("language")),var=s(r.at("variant"));req(input.contains(id)&&ids.insert(id).second,"bad key join");ws.insert(world);groups[{world,strip_language_variant(s(r.at("pair")),lang,var)}].push_back(&r);}
  req(ids.size()==input.size(),"unjoined rows");
  struct Candidate{std::string key;std::vector<const V*> order;bool reciprocal;};
  std::map<std::string,std::vector<Candidate>> byworld;
  for(auto&[g,rs]:groups){
   if(rs.size()!=12)continue;
   std::map<std::pair<std::string,std::string>,std::vector<const V*>> cell;
   for(auto r:rs)cell[{s(r->at("language")),s(r->at("variant"))}].push_back(r);
   bool ok=cell.size()==6,recip=true;std::vector<const V*> order;
   for(const auto&var:variants){
    std::map<std::string,std::string> en,uk;
    for(const auto& lang:languages){auto&c=cell[{lang,var}];if(c.size()!=2){ok=false;continue;}
      std::sort(c.begin(),c.end(),[&](auto a,auto b){return frames(input.at(s(a->at("id"))))<frames(input.at(s(b->at("id"))));});
      const auto& i=input.at(s(c[0]->at("id")));const auto& k=input.at(s(c[1]->at("id")));
      if(frames(i)==frames(k)||last(i)!=last(k)||s(i.at("question"))!=s(k.at("question"))||j::dump(c[0]->at("answer"))==j::dump(c[1]->at("answer")))ok=false;
      std::set<std::string> status;for(auto r:c){auto& dst=lang=="en"?en:uk;dst.emplace(frames(input.at(s(r->at("id")))),j::dump(r->at("answer")));status.insert(s(r->at("answer").at("status")));order.push_back(r);}
      if(status!=std::set<std::string>{"outlined","target_absent"})recip=false;
    }
    if(en!=uk)ok=false;
   }
   if(ok&&order.size()==12)byworld[g.first].push_back({g.second,std::move(order),recip});
  }
  req(byworld.size()==ws.size(),"missing world with two-language full transform contrast");
  std::vector<std::string> sorted(ws.begin(),ws.end());std::sort(sorted.begin(),sorted.end(),[](auto&a,auto&b){return std::pair(stable("world:"+a),a)<std::pair(stable("world:"+b),b);});
  std::ofstream f(out/(split+"-selection.jsonl"));size_t n=0,recip=0,positive=0;
  for(auto& world:sorted){auto& v=byworld.at(world);
    // Prefer foreground/background contrast; the remaining pilot worlds
    // instead distinguish two real foreground masks. Choice among equally
    // admissible groups uses a fixed stable hash, never model metrics.
    std::sort(v.begin(),v.end(),[](auto&a,auto&b){return std::tuple(!a.reciprocal,stable(a.key),a.key)<std::tuple(!b.reciprocal,stable(b.key),b.key);});
    auto& c=v.front();recip+=c.reciprocal;std::vector<V> ids;for(auto r:c.order){ids.push_back(j::string(s(r->at("id"))));positive+=s(r->at("answer").at("status"))=="outlined";++n;}
    f<<j::dump(j::object({{"world",j::string(world)},{"group",j::string(c.key)},{"contrast",j::string(c.reciprocal?"foreground-absence":"two-foreground-targets")},{"row_ids",j::array(std::move(ids))}}))<<'\n';
  }
  req(f.good(),"write");
  if(split=="train")trainworlds=ws;else heldworlds=ws;
  std::cout<<split<<" worlds "<<ws.size()<<" rows "<<n<<" positives "<<positive<<" reciprocal worlds "<<recip<<"\n";
 }
 for(auto &w:heldworlds)req(!trainworlds.contains(w),"world leakage");
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 2;}

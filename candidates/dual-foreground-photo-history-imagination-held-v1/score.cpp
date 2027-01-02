// Strict held-only scorer. Predictions JSONL has {id, answer}, answer either a JSON object or the raw answer string.
// Invalid/missing model answers count as incorrect; extra or duplicate IDs are protocol errors.
#include "labnative/json.hpp"
#include <algorithm>
#include <array>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>
namespace j=labnative::json;
using V=j::Value;
using Mask=std::array<bool,4096>;
std::string str(const V&v){if(!v.is(V::Kind::string))throw std::runtime_error("expected string");return v.text;}
std::vector<V> read(const std::string&p){std::ifstream f(p);if(!f)throw std::runtime_error("cannot read "+p);std::vector<V> out;for(std::string l;std::getline(f,l);)if(!l.empty())out.push_back(j::parse(l));if(f.bad())throw std::runtime_error("read error");return out;}
Mask decode(const V&v){
 if(!v.is(V::Kind::object)||v.members.size()!=2||str(v.at("status"))!="outlined")throw std::runtime_error("not an outline");
 const auto&r=v.at("runs");if(!r.is(V::Kind::array)||r.items.size()<2||r.items.size()>4097)throw std::runtime_error("invalid RLE");
 Mask m{};int k=0;bool bit=false;
 for(size_t i=0;i<r.items.size();++i){const auto&x=r.items[i];if(!x.is(V::Kind::number)||x.text.empty()||x.text.find_first_not_of("0123456789")!=std::string::npos||x.text.size()>4)throw std::runtime_error("invalid RLE number");
 int n=std::stoi(x.text);if((i&&n==0)||n>4096-k)throw std::runtime_error("invalid RLE extent");while(n--)m[k++]=bit;bit=!bit;}
 if(k!=4096||std::none_of(m.begin(),m.end(),[](bool b){return b;}))throw std::runtime_error("empty/wrong mask");
 return m;
}
double iou(const Mask&a,const Mask&b){int inter=0,uni=0;for(size_t i=0;i<a.size();++i){inter+=a[i]&&b[i];uni+=a[i]||b[i];}return uni?double(inter)/uni:0;}
struct Score{
 int n=0,valid=0,selection=0,correct=0,exact=0;
 double target=0,other=0;
 void add(bool v,double t,double o,bool e){++n;valid+=v;selection+=v&&t>o;correct+=v&&t>=.5&&t>o;exact+=e;target+=t;other+=o;}
 void print(const std::string&name)const{
  std::cout<<name<<" rows "<<n<<" valid "<<valid<<" preferred_target "<<selection<<" correct "<<correct<<" exact "<<exact
           <<" mean_target_iou "<<(n?target/n:0)<<" mean_other_iou "<<(n?other/n:0)<<'\n';
 }
};
int main(int argc,char**argv)try{
 if(argc!=3)throw std::runtime_error("score HELD_KEY_JSONL PREDICTIONS_JSONL");
 const auto keys=read(argv[1]),preds=read(argv[2]);
 std::map<std::string,const V*> k,p;std::map<std::string,std::vector<std::string>> pairs;
 for(auto&v:keys){auto id=str(v.at("id"));if(!k.emplace(id,&v).second)throw std::runtime_error("duplicate key");pairs[str(v.at("pair"))].push_back(id);}
 if(k.size()!=336||pairs.size()!=168)throw std::runtime_error("wrong sealed panel count");
 for(auto&v:preds){auto id=str(v.at("id"));if(!k.contains(id)||!p.emplace(id,&v).second)throw std::runtime_error("unknown/duplicate prediction");}
 Score overall;std::map<std::string,Score> by;std::map<std::string,int> world_hits,world_n;int both=0;
 for(auto&[name,ids]:pairs){
  (void)name;if(ids.size()!=2)throw std::runtime_error("incomplete pair");int hits=0;
  for(int arm=0;arm<2;++arm){
   const auto& id=ids[arm];const auto& key=*k.at(id);auto target=decode(key.at("answer"));auto alternate=decode(k.at(ids[1-arm])->at("answer"));
   if(target==alternate)throw std::runtime_error("unopposed pair");
   bool valid=false,exact=false;double t=0,o=0;
   if(auto it=p.find(id);it!=p.end())try{const auto&v=it->second->at("answer");auto a=decode(v.is(V::Kind::string)?j::parse(v.text):v);valid=true;t=iou(a,target);o=iou(a,alternate);exact=a==target;}catch(const std::exception&){}
   const bool ok=valid&&t>=.5&&t>o;hits+=ok;
   overall.add(valid,t,o,exact);
   for(const auto& axis:{"language","variant"})by[std::string(axis)+":"+str(key.at(axis))].add(valid,t,o,exact);
   const auto ord=key.at("requested_ordinal").text;if(ord!="1"&&ord!="2")throw std::runtime_error("invalid ordinal");
   by["ordinal:"+ord].add(valid,t,o,exact);
   auto world=str(key.at("world"));world_hits[world]+=ok;++world_n[world];
  }
  both+=hits==2;
 }
 int complete=0;for(auto&[world,n]:world_n){if(n!=24)throw std::runtime_error("incomplete world");complete+=world_hits[world]==n;}
 std::cout<<std::fixed<<std::setprecision(6);
 overall.print("overall");for(auto&[name,s]:by)s.print(name);
 std::cout<<"both_correct_pairs "<<both<<" / "<<pairs.size()<<" all_correct_worlds "<<complete<<" / "<<world_n.size()<<'\n';
 return 0;
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}

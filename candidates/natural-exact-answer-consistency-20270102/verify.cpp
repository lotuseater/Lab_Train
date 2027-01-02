#include "labnative/json.hpp"
#include <algorithm>
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <map>
#include <numeric>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>
namespace j=labnative::json;
using V=j::Value;
using I=std::int64_t;
void require(bool x,const std::string&msg){if(!x)throw std::runtime_error(msg);}
std::string s(const V&v){require(v.is(V::Kind::string),"not string");return v.text;}
I n(const V&v){require(v.is(V::Kind::number),"not number");return std::stoll(v.text);}
std::vector<V> read(const std::string&p){std::ifstream f(p);require(bool(f),"missing "+p);std::vector<V> r;for(std::string l;std::getline(f,l);)r.push_back(j::parse(l));require(!f.bad(),"read error");return r;}
std::vector<I> numerals(const std::string&x){
 std::vector<I> nums;for(size_t i=0;i<x.size();){if(x[i]<'0'||x[i]>'9'){++i;continue;}size_t j=i;while(j<x.size()&&x[j]>='0'&&x[j]<='9')++j;nums.push_back(std::stoll(x.substr(i,j-i)));i=j;}return nums;
}
std::pair<I,I> exact(const std::string&f,const std::vector<I>&p){
 I a=p[0],b=p[1],c=p[2],d=p.size()>3?p[3]:0,N=0,D=1;
 if(f=="weighted-mean"){
  for(I i=0;i<a;++i){N+=b;}
  for(I i=0;i<c;++i){N+=d;}
  D=a+c;
 }else if(f=="inventory-ledger"){
  N=a;for(I i=0;i<b;++i){N+=c;N-=d;}N+=p[4];
 }else if(f=="material-ratio"){
  for(I i=0;i<c;++i)N+=a;
  D=b;
 }else if(f=="exactly-one-independent"){
  D=0;for(I i=0;i<b;++i)for(I k=0;k<d;++k){++D;N+=(i<a)!=(k<c);}
 }else if(f=="exactly-two-marked"){
  D=0;for(I i=0;i<a+b;++i)for(I k=i+1;k<a+b;++k)for(I l=k+1;l<a+b;++l){++D;N+=(int(i<a)+int(k<a)+int(l<a))==2;}
 }else if(f=="conditional-number-pairs"){
  D=0;for(I i=0;i<a;++i)for(I k=0;k<b;++k)if((i+k)%c==0){++D;N+=i>k;}
 }else throw std::runtime_error("unknown family");
 require(D>0,"zero denominator");if(f=="exactly-one-independent"||f=="exactly-two-marked"||f=="conditional-number-pairs")require(N>0&&N<D,"degenerate probability");
 I g=std::gcd(N,D);return {N/g,D/g};
}
int main(int argc,char**argv)try{
 require(argc==2,"verify DIR");std::string dir=argv[1];
 const auto keys=read(dir+"/key.jsonl");std::map<std::string,const V*> by;
 std::set<std::pair<std::string,std::vector<I>>> worlds;
 std::map<std::string,std::array<int,2>> group_counts;std::map<std::string,std::pair<I,I>> solutions;
 for(auto&k:keys){auto id=s(k.at("group_id")),f=s(k.at("family")),sp=s(k.at("split"));std::vector<I> p;for(auto&v:k.at("parameters").items)p.push_back(n(v));
  require(sp=="train"||sp=="dev","invalid split");require(by.emplace(id,&k).second,"duplicate group");auto canonical=p;
  if(f=="weighted-mean")canonical=std::min(p,std::vector<I>{p[2],p[3],p[0],p[1]});
  if(f=="material-ratio"){auto g=std::gcd(p[0],p[1]);canonical={p[0]/g,p[1]/g,p[2]};}
  if(f=="exactly-one-independent"){auto a=std::gcd(p[0],p[1]),b=std::gcd(p[2],p[3]);canonical=std::min(std::vector<I>{p[0]/a,p[1]/a,p[2]/b,p[3]/b},std::vector<I>{p[2]/b,p[3]/b,p[0]/a,p[1]/a});}
  require(worlds.emplace(f,canonical).second,"same canonical numerical world in split");
  auto a=exact(f,p);require(a.first==n(k.at("numerator"))&&a.second==n(k.at("denominator")),"key failed independent oracle "+id);solutions.emplace(id,a);
  ++group_counts[f][sp=="dev"];
 }
 std::set<std::string> prompts,ids;
 std::map<std::string,std::set<std::string>> languages;
 for(const std::string sp:{"train","dev"})for(auto&r:read(dir+"/"+sp+".jsonl")){
  require(r.members.size()==6,"unexpected model inputs");auto id=s(r.at("id")),g=s(r.at("group_id")),lang=s(r.at("language")),q=s(r.at("prompt")),answer=s(r.at("response"));
  require(id==g+"/"+lang&&(lang=="en"||lang=="uk")&&ids.insert(id).second&&prompts.insert(q).second,"duplicate or bad row "+id);
  auto&k=*by.at(g);require(s(k.at("split"))==sp,"group leaks split");require(languages[g].insert(lang).second,"duplicate language");
  const auto [num,den]=solutions.at(g);auto ans=std::to_string(num)+(den==1?"":"/"+std::to_string(den));
  std::string prefix=(lang=="uk"?"Відповідь: ":"Answer: ")+ans;
  require(answer.starts_with(prefix)&&answer.size()>prefix.size()&&(answer[prefix.size()]==' '||answer[prefix.size()]=='\n'),"answer prefix differs "+id);
  require(answer.find('\n')!=std::string::npos&&answer.substr(answer.find('\n')+1).find(ans)!=std::string::npos,"answer trace differs");
  auto f=s(k.at("family"));std::vector<I> p;for(auto&v:k.at("parameters").items)p.push_back(n(v));auto seen=numerals(q);
  if(f=="material-ratio") require(seen==p||seen==std::vector<I>{p[1],p[0],p[2]},"prompt values mismatch "+id);
  else if(f=="exactly-two-marked")require(seen==std::vector<I>{p[0],p[1]},"prompt values mismatch "+id);
  else if(f=="conditional-number-pairs")require(seen==std::vector<I>{0,p[0]-1,0,p[1]-1,p[2]},"prompt values mismatch "+id);
  else require(seen==p,"prompt values mismatch "+id);
  const I a=p[0],b=p[1],c=p[2],d=p.size()>3?p[3]:0;
  std::vector<I> trace;
  if(f=="weighted-mean"){I sum=0;for(I i=0;i<a;++i)sum+=b;for(I i=0;i<c;++i)sum+=d;trace={a,b,c,d,sum,a,c,a+c};}
  else if(f=="inventory-ledger"){I delta=c-d;trace={c,d,std::abs(delta),a,b,std::abs(delta),p[4]};require(answer.find("("+std::to_string(delta)+")")!=std::string::npos,"signed trace differs");}
  else if(f=="material-ratio")trace={a,b,c,a,c,b};
  else if(f=="exactly-one-independent")trace={a,d-c,b-a,c,b,d};
  else if(f=="exactly-two-marked"){I total=0,good=0;for(I i=0;i<a+b;++i)for(I k=i+1;k<a+b;++k)for(I l=k+1;l<a+b;++l){++total;good+=(int(i<a)+int(k<a)+int(l<a))==2;}trace={a,2,b,good,a+b,3,total};}
  else {I total=0,good=0;for(I x=0;x<a;++x)for(I y=0;y<b;++y)if((x+y)%c==0){++total;good+=x>y;}trace={total,good};}
  trace.push_back(num);if(den!=1)trace.push_back(den);
  require(numerals(answer.substr(answer.find('\n')+1))==trace,"numeric trace inconsistent "+id);
  require(s(r.at("topic"))==(f=="weighted-mean"||f=="inventory-ledger"||f=="material-ratio"?"mathematics":"probability"),"wrong topic");
 }
 require(group_counts.size()==6&&solutions.size()==480&&ids.size()==960&&languages.size()==480,"coverage mismatch");
 for(auto&[f,c]:group_counts)require(c==std::array<int,2>{64,16},"family imbalance "+f);
 for(auto&[g,l]:languages)require(l==std::set<std::string>{"en","uk"},"missing translation "+g);
 std::cout<<"Verified "<<solutions.size()<<" exact worlds, "<<ids.size()<<" bilingual answer/parameter records, 6 balanced families\n";
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}

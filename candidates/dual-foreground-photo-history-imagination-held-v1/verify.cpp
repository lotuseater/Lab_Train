#include "labnative/json.hpp"
#include <algorithm>
#include <array>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>
namespace j=labnative::json;
using V=j::Value;
using Mask=std::array<bool,4096>;
void req(bool x){if(!x)throw std::runtime_error("independent audit disagreement");}
std::string s(const V&v){req(v.is(V::Kind::string));return v.text;}
int num(const V&v){req(v.is(V::Kind::number));return std::stoi(v.text);}
std::vector<V> rows(const std::string&p){std::ifstream f(p);req(bool(f));std::vector<V> r;for(std::string l;std::getline(f,l);)r.push_back(j::parse(l));req(!f.bad());return r;}
Mask unpack(const V&v){Mask m{};int k=0;bool bit=false;for(auto&x:v.items){int n=num(x);req(n>=0 && k+n<=4096 && (k==0||n>0));while(n--)m[k++]=bit;bit=!bit;}req(k==4096&&std::count(m.begin(),m.end(),true)>0);return m;}
Mask transform(const Mask&m,const std::string&v){Mask a{};for(int y=0;y<64;++y)for(int x=0;x<64;++x){int X,Y;if(v=="mirror-then-rotate"){X=63-y;Y=63-x;}else if(v=="rotate-then-mirror"){X=y;Y=x;}else{req(v=="undo-last-rotation");X=63-x;Y=y;}a[Y*64+X]=m[y*64+x];}return a;}
int main(int argc,char**argv)try{
 req(argc==2);std::string d=argv[1];auto sources=rows(d+"/source-audit.jsonl"),frames=rows(d+"/frames.jsonl"),inputs=rows(d+"/held-inputs.jsonl"),keys=rows(d+"/held-key.jsonl");
 std::map<std::string,const V*> src,fr,in;std::set<std::string> ids;std::map<std::string,std::vector<const V*>> pairs;
 for(auto&v:sources)req(src.emplace(s(v.at("world")),&v).second);
 for(auto&v:frames)req(fr.emplace(s(v.at("id")),&v).second);
 for(auto&v:inputs){req(v.members.size()==3);req(in.emplace(s(v.at("id")),&v).second);}
 std::map<std::string,std::set<std::string>> cells;
 for(auto&k:keys){
 auto id=s(k.at("id")),world=s(k.at("world")),pair=s(k.at("pair")),variant=s(k.at("variant"));req(ids.insert(id).second);
 auto&v=*in.at(id);auto&source=*src.at(world);auto&seq=v.at("frames").items;req(seq.size()==3);int ordinal=num(k.at("requested_ordinal"))-1;req(ordinal==0||ordinal==1);
 auto&f0=*fr.at(s(seq[0]));auto&f1=*fr.at(s(seq[1]));auto&f2=*fr.at(s(seq[2]));
 req(s(f0.at("photo_id"))==world&&s(f1.at("photo_id"))==world&&s(f2.at("photo_id"))==world);
 req(s(f0.at("role"))=="marker"&&s(f1.at("role"))=="marker"&&s(f2.at("role"))=="clean");
 int a=num(f0.at("option")),b=num(f1.at("option"));req((a==0&&b==1)||(a==1&&b==0));int target=ordinal==0?a:b;
 req(s(source.at("target_ids").items.at(target))==s(k.at("target_id")));
 auto m=unpack(source.at("original_masks").items.at(target));auto m2=unpack(k.at("answer").at("runs"));
 req(s(k.at("answer").at("status"))=="outlined"&&transform(m,variant)==m2);req(std::count(m.begin(),m.end(),true)==std::count(m2.begin(),m2.end(),true));
 req(cells[world].insert(s(k.at("language"))+"/"+std::to_string(ordinal)+"/"+variant+"/"+std::to_string(a)).second);
 pairs[pair].push_back(&k);
 }
 for(auto&[name,p]:pairs){req(p.size()==2);auto&a=*in.at(s(p[0]->at("id")));auto&b=*in.at(s(p[1]->at("id")));req(s(a.at("question"))==s(b.at("question")));auto&x=a.at("frames").items;auto&y=b.at("frames").items;req(s(x[0])==s(y[1])&&s(x[1])==s(y[0])&&s(x[2])==s(y[2]));req(unpack(p[0]->at("answer").at("runs"))!=unpack(p[1]->at("answer").at("runs")));}
 for(auto&[w,c]:cells)req(c.size()==24);
 const auto long_rows=rows(d+"/held-gap8-inputs.jsonl"),controls=rows(d+"/held-controls.jsonl");
 std::map<std::string,const V*> long_by,control_by;
 for(auto&v:long_rows)req(long_by.emplace(s(v.at("id")),&v).second);
 for(auto&v:controls)req(control_by.emplace(s(v.at("id")),&v).second);
 std::map<std::string,std::set<std::string>> gap_by_world;
 for(auto&k:keys){
  const auto id=s(k.at("id")),world=s(k.at("world"));const auto& short_row=*in.at(id);const auto& long_row=*long_by.at(id);const auto& c=*control_by.at(id);
  const auto& a=short_row.at("frames").items;const auto& b=long_row.at("frames").items;
  req(long_row.members.size()==3&&s(long_row.at("question"))==s(short_row.at("question"))&&b.size()==11&&s(a[0])==s(b[0])&&s(a[1])==s(b[1])&&s(a[2])==s(b[10]));
  std::set<std::string> ds;
  for(size_t i=2;i<10;++i){auto&f=*fr.at(s(b[i]));auto w=s(f.at("photo_id"));req(w!=world&&s(f.at("role"))=="clean"&&ds.insert(w).second);}
  if(gap_by_world.contains(world))req(gap_by_world[world]==ds);else gap_by_world[world]=ds;
  const auto pair=s(k.at("pair"));const auto other=s(c.at("donor_id"));req(other!=id);const auto& donor=*in.at(other);
  req(s(donor.at("question"))==s(short_row.at("question"))&&s(donor.at("frames").items[0])==s(a[1])&&s(donor.at("frames").items[1])==s(a[0]));
  for(int gap:{0,8})for(int arm=0;arm<3;++arm){
   const std::array<std::string,3> names{"no_history_frames","first_marker_only_frames","second_marker_only_frames"};
   const auto& v=c.at((gap?"gap8_":"")+names[arm]).items;
   req(v.size()==size_t(3+gap));
   req(s(v[0])==s(arm==1?a[0]:a[2])&&s(v[1])==s(arm==2?a[1]:a[2])&&s(v.back())==s(a[2]));
   if(gap)for(size_t i=2;i<10;++i)req(s(v[i])==s(b[i]));
  }
 }
 std::map<std::string,int> seen;for(const auto&[world,distractors]:gap_by_world){(void)world;for(const auto& w:distractors)++seen[w];}
 req(seen.size()==14);for(const auto&[world,count]:seen){(void)world;req(count==8);}
 req(long_by.size()==keys.size()&&control_by.size()==keys.size());
 req(keys.size()==inputs.size()&&keys.size()==24*sources.size()&&frames.size()==3*sources.size()&&sources.size()==14);
 std::cout<<"Verified "<<keys.size()<<" rows, "<<pairs.size()<<" reciprocal pairs, "<<sources.size()<<" worlds, "<<frames.size()<<" frame identities\n";
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}

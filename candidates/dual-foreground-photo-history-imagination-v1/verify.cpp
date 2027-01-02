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
 req(argc==2);std::string d=argv[1];auto sources=rows(d+"/source-audit.jsonl"),frames=rows(d+"/frames.jsonl"),inputs=rows(d+"/train-inputs.jsonl"),keys=rows(d+"/train-key.jsonl");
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
 req(keys.size()==inputs.size()&&keys.size()==24*sources.size()&&frames.size()==3*sources.size());
 std::cout<<"Verified "<<keys.size()<<" rows, "<<pairs.size()<<" reciprocal pairs, "<<sources.size()<<" worlds, "<<frames.size()<<" frame identities\n";
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}

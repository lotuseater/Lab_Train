#include "labnative/json.hpp"
#include <algorithm>
#include <array>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>
namespace j=labnative::json;
using V=j::Value; namespace fs=std::filesystem;
constexpr int N=48, P=N*N;
using Mask=std::array<unsigned char,P>;
void require(bool x,const char* why){if(!x)throw std::runtime_error(why);}
std::string s(const V&v){require(v.is(V::Kind::string),"string required");return v.text;}
std::vector<V> rows(const fs::path&p){std::ifstream f(p);require(bool(f),"missing input");std::vector<V> r;for(std::string line;std::getline(f,line);)r.push_back(j::parse(line));require(!f.bad()&&!r.empty(),"bad rows");return r;}
Mask unpack(const V& a){Mask out{};int k=0;bool on=false;auto& runs=a.at("runs");require(runs.is(V::Kind::array)&&runs.items.size()>=2,"bad RLE");
  for(size_t i=0;i<runs.items.size();++i){const auto& v=runs.items[i];require(v.is(V::Kind::number),"bad length");int n=std::stoi(v.text);require(n>=0&&(!i||n>0)&&n<=P-k,"run bounds");for(int q=0;q<n;++q)out[k++]=on;on=!on;}
  require(k==P&&std::count(out.begin(),out.end(),1)>0,"empty/wrong mask");return out;}
V pack(const Mask&m){std::vector<V> r;int run=0;unsigned char on=0;for(auto x:m){if(x!=on){r.push_back(j::number(run));run=0;on=x;}++run;}r.push_back(j::number(run));return j::object({{"status",j::string("outlined")},{"runs",j::array(std::move(r))}});}
Mask h(const Mask&m){Mask a{};for(int y=0;y<N;y++)for(int x=0;x<N;x++)a[y*N+N-1-x]=m[y*N+x];return a;}
Mask cw(const Mask&m){Mask a{};for(int y=0;y<N;y++)for(int x=0;x<N;x++)a[x*N+N-1-y]=m[y*N+x];return a;}
Mask ccw(const Mask&m){Mask a{};for(int y=0;y<N;y++)for(int x=0;x<N;x++)a[(N-1-x)*N+y]=m[y*N+x];return a;}
Mask direct(const Mask&m,int arm){Mask a{};for(int y=0;y<N;y++)for(int x=0;x<N;x++){int X=0,Y=0;if(arm==0){X=N-1-y;Y=N-1-x;}else if(arm==1){X=y;Y=x;}else{X=N-1-x;Y=y;}a[Y*N+X]=m[y*N+x];}return a;}
std::string question(std::string lang, std::string parent, int arm){
 bool uk=lang=="uk";require(uk||lang=="en","bad language");bool first=false;
 if(uk){first=parent.find("першому позначеному")!=parent.npos;require(first||parent.find("другому позначеному")!=parent.npos,"bad UK ordinal");}
 else{first=parent.find("first marked photo")!=parent.npos;require(first||parent.find("second marked photo")!=parent.npos,"bad EN ordinal");}
 if(uk){
   std::string q="Виберіть об’єкт, на який вказує кільце на "+std::string(first?"першому":"другому")+" позначеному фото. Збережіть цей вибір. Уявіть копію фінального фото на квадратній сітці 48×48. ";
   if(arm==0)q+="Спочатку віддзеркальте копію зліва направо, потім поверніть її на 90° за годинниковою стрілкою. ";
   else if(arm==1)q+="Спочатку поверніть копію на 90° за годинниковою стрілкою, потім віддзеркальте її зліва направо. ";
   else q+="Спочатку віддзеркальте копію зліва направо, потім поверніть її на 90° за годинниковою стрілкою, а тоді скасуйте тільки останній поворот. ";
   return q+"Обведіть той самий об’єкт у кінцевому уявному стані, а не на початковому фото. Поверніть JSON зі статусом outlined і runs для маски 48×48 по рядках, чергуючи тло й об’єкт, починаючи з тла. Якщо вибране кільце вказувало на тло, поверніть лише статус target_absent.";
 }
 std::string q="Select the object indicated by the ring in the "+std::string(first?"first":"second")+" marked photo. Retain that selection. Imagine a copy of the final photo on a 48×48 square grid. ";
 if(arm==0)q+="First mirror the copy left-to-right, then rotate it 90° clockwise. ";
 else if(arm==1)q+="First rotate the copy 90° clockwise, then mirror it left-to-right. ";
 else q+="First mirror the copy left-to-right, then rotate it 90° clockwise, then undo only that last rotation. ";
 return q+"Outline the same object in the final imagined state, not the original photograph. Return JSON with status outlined and runs for a 48×48 row-major mask, alternating background and object starting with background. If the selected ring indicated background, return only status target_absent.";
}
int main(int argc,char**argv)try{
 require(argc==3,"usage build SOURCE_DIR OUT_DIR");fs::path source=argv[1],out=argv[2];fs::create_directories(out/"train");fs::create_directories(out/"held-diagnostic");
 std::ofstream ti(out/"train/inputs.jsonl"),tk(out/"train/key.jsonl"),hi(out/"held-diagnostic/inputs.jsonl"),hk(out/"held-diagnostic/key.jsonl");
 require(ti&&tk&&hi&&hk,"open output");
 std::set<std::string> train_worlds,held_worlds,train_frames,held_frames,all_ids;
 std::array<int,2> split_rows{},split_positive{},split_changed{},split_absent{}; 
 const std::array<std::string,3> names{"mirror-then-rotate","rotate-then-mirror","undo-last-rotation"};
 for(std::string packname:{"edge","history","pilot","held"}){
  bool held=packname=="held";int si=held?1:0;auto& oi=held?hi:ti;auto& ok=held?hk:tk;auto& worlds=held?held_worlds:train_worlds;auto& usedframes=held?held_frames:train_frames;
  auto fp=rows(source/(packname+"-frames.jsonl"));std::map<std::string,std::string> roles;for(const auto& r:fp)require(roles.emplace(s(r.at("id")),s(r.at("role"))).second,"duplicate frame");
  auto ip=rows(source/(packname+"-inputs.jsonl"));auto kp=rows(source/(packname+"-key.jsonl"));std::map<std::string,V> keys;for(auto&v:kp){auto id=s(v.at("id"));require(keys.emplace(id,std::move(v)).second,"duplicate key");}
  for(const auto& v:ip){
   require(v.members.size()==3,"unexpected model-visible input fields");auto id=s(v.at("id"));auto it=keys.find(id);require(it!=keys.end(),"missing key");const auto& k=it->second;
   auto world=s(k.at("world")),pair=s(k.at("pair")),language=s(k.at("language"));worlds.insert(world);const auto& fr=v.at("frames");require(fr.is(V::Kind::array)&&fr.items.size()>=3,"short episode");
   for(const auto& f:fr.items){auto x=s(f);require(roles.contains(x),"missing referenced frame");usedframes.insert(x);}
   require(roles.at(s(fr.items[0]))=="marker"&&roles.at(s(fr.items[1]))=="marker"&&roles.at(s(fr.items.back()))=="clean","wrong frame roles");
   auto status=s(k.at("answer").at("status"));bool pos=status=="outlined";require(pos||status=="target_absent","bad answer status");Mask m{};std::array<Mask,3> targets{};
   if(pos){m=unpack(k.at("answer"));targets={cw(h(m)),h(cw(m)),ccw(cw(h(m)))};if(targets[0]!=targets[1])++split_changed[si];}
   for(int arm=0;arm<3;arm++){
    auto new_id=packname+"/"+id+"/"+names[arm];require(all_ids.insert(new_id).second,"duplicate output id");
    auto answer=pos?pack(targets[arm]):j::object({{"status",j::string(status)}});
    if(pos){require(targets[arm]==direct(m,arm)&&unpack(answer)==targets[arm],"independent coordinate oracle disagrees");
      require(std::count(targets[arm].begin(),targets[arm].end(),1)==std::count(m.begin(),m.end(),1),"area changed");}
    oi<<j::dump(j::object({{"id",j::string(new_id)},{"frame_pack",j::string(packname)},{"frames",fr},{"question",j::string(question(language,s(v.at("question")),arm))}}))<<'\n';
    ok<<j::dump(j::object({{"id",j::string(new_id)},{"source_row_id",j::string(id)},{"world",j::string(world)},{"pair",j::string(packname+"/"+pair+"/"+names[arm])},{"language",j::string(language)},{"variant",j::string(names[arm])},{"answer",answer}}))<<'\n';
    ++split_rows[si];if(pos)++split_positive[si];else ++split_absent[si];
   }
   keys.erase(it);
  }
  require(keys.empty(),"unused keys");
 }
 for(const auto&w:held_worlds)require(!train_worlds.contains(w),"world train/held leak");
 for(const auto&f:held_frames)require(!train_frames.contains(f),"frame train/held leak");
 std::cout<<"train "<<split_rows[0]<<" worlds "<<train_worlds.size()<<" positives "<<split_positive[0]<<" absent "<<split_absent[0]<<" parent positive order changes "<<split_changed[0]<<"\n";
 std::cout<<"held-diagnostic "<<split_rows[1]<<" worlds "<<held_worlds.size()<<" positives "<<split_positive[1]<<" absent "<<split_absent[1]<<" parent positive order changes "<<split_changed[1]<<"\n";
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 2;}

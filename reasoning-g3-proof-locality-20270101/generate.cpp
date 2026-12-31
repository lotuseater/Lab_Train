#include <algorithm>
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <numeric>
#include <random>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
using S=std::string;
std::mt19937_64 rng(202701010425ULL);
S j(const S& s){S o="\"";for(char c:s){if(c=='"'||c=='\\')o+='\\';if(c=='\n')o+="\\n";else o+=c;}return o+"\"";}
S name(char tag){S s=tag=='p'?"Mve":"Jor";for(int i=0;i<5;++i)s+=char('a'+rng()%26);return s;}
struct St {S op,a,b;int phase;bool controlled=false;};
S render(const St& x,bool uk,int style){
    const S& a=x.a;const S& b=x.b;const bool fact=x.op=="r_fact",neg=x.op=="r_ifnot";
    if(!uk){
      if(fact){switch(style){case 0:return a+" has trait "+b+".";case 1:return "Trait "+b+" applies to "+a+".";case 2:return "For "+a+", we know trait "+b+" is present.";default:return a+" is a person with trait "+b+".";}}
      if(!neg){switch(style){case 0:return "Anyone with trait "+a+" also has trait "+b+".";case 1:return "Trait "+b+" applies to every person who has trait "+a+".";case 2:return "If a person has trait "+a+", that person has trait "+b+".";default:return "Trait "+a+" is sufficient for trait "+b+".";}}
      switch(style){case 0:return "No person with trait "+a+" has trait "+b+".";case 1:return "Trait "+b+" is absent in anyone with trait "+a+".";case 2:return "If a person has trait "+a+", that person does not have trait "+b+".";default:return "Trait "+a+" excludes trait "+b+".";}
    }
    if(fact){switch(style){case 0:return "Особа "+a+" має ознаку "+b+".";case 1:return "Ознака "+b+" властива особі "+a+".";case 2:return "Про особу "+a+" відомо, що вона має ознаку "+b+".";default:return "У особи "+a+" є ознака "+b+".";}}
    if(!neg){switch(style){case 0:return "Кожен, хто має ознаку "+a+", має також ознаку "+b+".";case 1:return "Ознака "+b+" властива всім, хто має ознаку "+a+".";case 2:return "Якщо особа має ознаку "+a+", то вона має ознаку "+b+".";default:return "Наявність ознаки "+a+" є достатньою умовою наявності ознаки "+b+".";}}
    switch(style){case 0:return "Ніхто з тих, хто має ознаку "+a+", не має ознаки "+b+".";case 1:return "Ознака "+b+" відсутня у всіх, хто має ознаку "+a+".";case 2:return "Якщо особа має ознаку "+a+", то вона не має ознаки "+b+".";default:return "Ознака "+a+" виключає наявність ознаки "+b+".";}
}
S question(const S& a,const S& b,bool uk,int style){
    if(!uk){switch(style){case 0:return "Does "+a+" have trait "+b+"?";case 1:return "For "+a+", is trait "+b+" present?";case 2:return "Is trait "+b+" present in "+a+"?";default:return "From these statements, does "+a+" possess trait "+b+"?";}}
    switch(style){case 0:return "Чи має особа "+a+" ознаку "+b+"?";case 1:return "Чи властива ознака "+b+" особі "+a+"?";case 2:return "Чи є ознака "+b+" у особи "+a+"?";default:return "Чи має, згідно з наведеними твердженнями, особа "+a+" ознаку "+b+"?";}
}
S target(const St& st){if(st.op=="r_fact")return "["+j(st.op)+",{\"who\":"+j(st.a)+",\"trait\":"+j(st.b)+"}]";return "["+j(st.op)+",{\"trait\":"+j(st.a)+",\"trait2\":"+j(st.b)+"}]";}
int main(int argc,char**argv){
    if(argc!=2)throw std::runtime_error("output path");
    std::ofstream o(argv[1]);if(!o)throw std::runtime_error("cannot open output");
    std::set<S> used;
    for(int w=0;w<256;++w){
      auto unique=[&](char t){S x;do{x=name(t);}while(!used.insert(x).second);return x;};
      std::array<S,3> p;for(auto& x:p)x=unique('p');
      bool root_swap=w>=128,shared=(w%2)==0;
      int pre_edges=root_swap?0:1+(w/2)%2,nodes=root_swap?5:3+(w/4)%2;
      std::vector<S> pre(pre_edges+1);if(!root_swap)for(auto& x:pre)x=unique('t');
      std::array<std::vector<S>,3> branches;for(auto& b:branches){b.resize(nodes);for(auto& x:b)x=unique('t');}
      S goal=unique('t'),decoy=unique('t'),extra0=unique('t'),extra1=shared?extra0:unique('t'),extra2=shared?extra0:unique('t');
      std::array<int,3> perm{0,1,2};std::shuffle(perm.begin(),perm.end(),rng);
      std::vector<St> st;
      auto add=[&](S op,S a,S b,bool c=false){st.push_back({op,a,b,int(rng()%4),c});};
      if(root_swap){for(int k=0;k<3;++k)add("r_fact",p[k],branches[perm[k]].front(),true);}
      else {
           for(int k=0;k<3;++k){
             std::vector<S> prefix(pre_edges+1);
             if(k==0)prefix=pre;else for(auto& x:prefix)x=unique('t');
             add("r_fact",p[k],prefix.front());
             for(int m=0;m<pre_edges;++m)add("r_if",prefix[m],prefix[m+1]);
             add("r_if",prefix.back(),branches[perm[k]].front(),true);
           }
      }
      add("r_fact",p[0],extra0);add("r_fact",p[1],extra1);add("r_fact",p[2],extra2);
      for(int k=0;k<3;++k){
          auto& b=branches[perm[k]];
          for(int m=0;m+1<nodes;++m)add("r_if",b[m],b[m+1]);
          add(k==1||(k==2&&(w/8)%2)?"r_ifnot":"r_if",b.back(),k==2?decoy:goal);
      }
      std::shuffle(st.begin(),st.end(),rng);
      int qphase=int(rng()%4),depth=root_swap?nodes:pre_edges+1+nodes;const S world="localityproof-"+std::to_string(425000+w);
      for(int label=0;label<3;++label){
        const S answer=label==0?"true":label==1?"false":"unknown",who=p[0];
        auto gold=st;
        if(root_swap){
          auto assignment=perm;std::swap(assignment[0],assignment[label]);
          for(auto& x:gold)if(x.controlled){int who_idx=int(std::find(p.begin(),p.end(),x.a)-p.begin());x.b=branches[assignment[who_idx]].front();}
        }else {
          auto assignment=perm;std::swap(assignment[0],assignment[label]);
          for(auto& x:gold)if(x.controlled){auto it=std::find_if(perm.begin(),perm.end(),[&](int k){return x.b==branches[k].front();});if(it==perm.end())throw std::runtime_error("bad controlled edge");x.b=branches[assignment[it-perm.begin()]].front();}
        }
        for(int style=0;style<4;++style)for(bool uk:{false,true}){
          S prompt,formal;std::vector<size_t> ends;
          for(const auto& x:gold){
            if(!prompt.empty())prompt+=" ";
            prompt+=render(x,uk,(x.phase+style)%4);ends.push_back(prompt.size());
            if(!formal.empty())formal+="; ";
            formal+=x.op+"("+x.a+", "+x.b+")";
          }
          prompt+="\n"+question(who,goal,uk,(style+qphase)%4);auto qe=prompt.size();
          prompt+=uk?"\nВідповідь:":"\nAnswer:";
          formal+="; q_logic("+who+", "+goal+") => "+answer+".";
          const S lang=uk?"uk":"en";
          o<<"{\"id\":"<<j(world+"/"+std::to_string(label)+"/"+std::to_string(style)+"/"+lang)<<",\"world_id\":"<<j(world)<<",\"group_id\":"<<j(world)<<",\"split\":\"train\",\"subject\":\"logic\",\"answer\":"<<j(answer)<<",\"question\":[\"q_logic\",{\"who\":"<<j(who)<<",\"trait\":"<<j(goal)<<"}],\"statements\":[";
          for(size_t i=0;i<gold.size();++i){if(i)o<<',';o<<target(gold[i]);}
          o<<"],\"statement_ends\":[";for(size_t i=0;i<ends.size();++i){if(i)o<<',';o<<ends[i];}
          o<<"],\"question_end\":"<<qe<<",\"formal\":"<<j(formal)<<",\"prompt\":"<<j(prompt)<<",\"contrast\":{\"depth\":"<<depth<<",\"style\":"<<style<<",\"intervention\":"<<j(root_swap?"root_swap":"interior_edge")<<",\"shared_fact\":"<<(shared?"true":"false")<<"},\"wording\":{\"language\":"<<j(lang)<<",\"writer\":\"program:localityproof-425\"},\"licence\":\"CC0-1.0\"}\n";
        }
      }
    }
    std::cout<<"6144 rows, 256 matched worlds\n";
}

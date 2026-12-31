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
std::mt19937_64 rng(2026123103ULL);
S j(const S& s){S o="\"";for(char c:s){if(c=='"'||c=='\\')o+='\\';if(c=='\n')o+="\\n";else o+=c;}return o+"\"";}
S name(char tag){S s=tag=='p'?"Nym":"Zyq";for(int i=0;i<5;++i)s+=char('a'+rng()%26);return s;}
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
      std::array<S,14> t;for(auto& x:t)x=unique('t');
      int depth=3+w%5,e=depth+1;std::vector<St> st;
      auto add=[&](S op,S a,S b,bool c=false){st.push_back({op,a,b,int(rng()%4),c});};
      add("r_fact",p[0],t[0]);add("r_fact",p[0],t[e]);add("r_fact",p[1],t[e+1]);add("r_fact",p[1],t[e+4]);
      add("r_fact",p[2],t[e+2]);add("r_fact",p[2],t[e+4]);
      for(int k=0;k<depth;++k)add("r_if",t[k],t[k+1],k+1==depth);
      add("r_if",t[e],t[e+1]);add("r_if",t[e+1],t[e+2]);add("r_if",t[e],t[e+2]);
      add("r_if",t[e+4],t[e+5]);add("r_if",t[e+3],t[e+5]);add("r_ifnot",t[e+3],t[e]);
      std::shuffle(st.begin(),st.end(),rng);
      int qphase=int(rng()%4);const S world="g3compose-"+std::to_string(10000+w);
      const int absent=1+int(rng()%2);
      for(int label=0;label<3;++label){
        const S answer=label==0?"true":label==1?"false":"unknown";
        const S who=p[label==2?absent:0],goal=t[depth];
        auto gold=st;for(auto& x:gold)if(x.controlled)x.op=(label==1||(label==2&&(w%2)))?"r_ifnot":"r_if";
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
          o<<"],\"question_end\":"<<qe<<",\"formal\":"<<j(formal)<<",\"prompt\":"<<j(prompt)<<",\"contrast\":{\"depth\":"<<depth<<",\"style\":"<<style<<"},\"wording\":{\"language\":"<<j(lang)<<",\"writer\":\"program:g3compose-12914\"},\"licence\":\"CC0-1.0\"}\n";
        }
      }
    }
    std::cout<<"6144 rows, 256 worlds\n";
}


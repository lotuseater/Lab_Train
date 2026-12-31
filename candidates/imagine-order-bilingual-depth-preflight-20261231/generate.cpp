#include <algorithm>
#include <array>
#include <cassert>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <random>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <tuple>
#include <vector>

using Edge=std::pair<int,int>;
using Graph=std::vector<Edge>;
using Rank=std::vector<int>;
using Layout=std::array<Rank,2>;
std::mt19937_64 rng(2026123102ULL);
std::string letter(int n){return std::string(1,char('A'+n));}
std::string json(const std::string& s){std::string out="\"";for(char c:s){if(c=='"'||c=='\\')out+='\\';if(c=='\n')out+="\\n";else out+=c;}return out+"\"";}
Rank order(int n,const Graph& g){
    Rank indeg(n),rank(n),ready;for(auto [a,b]:g)++indeg[b];
    for(int a=0;a<n;++a)if(!indeg[a])ready.push_back(a);
    for(int i=0;i<n;++i){if(ready.empty())throw std::logic_error("cycle");
        auto j=std::uniform_int_distribution<size_t>(0,ready.size()-1)(rng);
        int a=ready[j];ready.erase(ready.begin()+j);rank[a]=i;
        for(auto [u,v]:g)if(u==a&&!--indeg[v])ready.push_back(v);
    }return rank;
}
int dist(int n,const Graph& g,int a,int b){
    Rank d(n,-1),q{a};d[a]=0;for(size_t j=0;j<q.size();++j)
        for(auto [u,v]:g)if(u==q[j]&&d[v]<0){d[v]=d[u]+1;q.push_back(v);}
    return d[b];
}
struct Axis{Graph g;int a,b;};
Axis make_axis(int n,int depth,int family){
    Rank p(n);std::iota(p.begin(),p.end(),0);std::shuffle(p.begin(),p.end(),rng);
    Graph g;for(int j=0;j<depth;++j)g.emplace_back(p[j],p[j+1]);
    // Add side paths without shortening any backbone edge distance.
    int extra=depth+1;
    if(family==1){int t=std::uniform_int_distribution<int>(0,depth-2)(rng);g.emplace_back(p[t],p[extra]);g.emplace_back(p[extra],p[t+2]);++extra;}
    for(;extra<n-1;++extra){int t=std::uniform_int_distribution<int>(0,depth)(rng);if(extra%2)g.emplace_back(p[t],p[extra]);else g.emplace_back(p[extra],p[t]);}
    std::sort(g.begin(),g.end());return {g,p[0],p[depth]};
}
int signs(const std::vector<Layout>& layouts,int ax,int a,int b){int mask=0;for(auto& l:layouts)mask|=l[ax][a]<l[ax][b]?1:2;return mask==3?2:1;}
std::vector<Layout> choose(int n,const std::vector<Layout>& all){
    int best=-1;std::vector<Layout> selected;
    for(int i=0;i<12;++i)for(int j=i+1;j<12;++j)for(int k=j+1;k<12;++k){
        int score=0;for(int ax=0;ax<2;++ax)for(int a=0;a<n;++a)for(int b=a+1;b<n;++b){
            bool x=all[i][ax][a]<all[i][ax][b],y=all[j][ax][a]<all[j][ax][b],z=all[k][ax][a]<all[k][ax][b];score+=x!=y||y!=z;
        }if(score>best){best=score;selected={all[i],all[j],all[k]};}
    }return selected;
}
std::string axisword(int ax){return ax?"above":"left";}
std::string relation(int ax,int a,int b,bool uk){
    return letter(a)+(uk?(ax?" вище за ":" ліворуч від "):(ax?" is above ":" is left of "))+letter(b)+". ";
}
int main(int argc,char**argv){if(argc!=2)throw std::runtime_error("output folder");
    std::string dir=argv[1];std::ofstream out[2]{std::ofstream(dir+"/pilot-a.jsonl"),std::ofstream(dir+"/pilot-b.jsonl")};
    std::set<std::string> unique;int rows=0;
    for(int w=0;w<24;++w){int n=14+w%3,dep=5+w%5,family=w/12;std::array<Axis,2> ax{make_axis(n,dep,family),make_axis(n,5+(w+2)%5,family)};
        for(auto& a:ax)if(dist(n,a.g,a.a,a.b)<5||dist(n,a.g,a.a,a.b)>9)throw std::logic_error("depth");
        std::vector<Layout> all;for(int i=0;i<12;++i)all.push_back({order(n,ax[0].g),order(n,ax[1].g)});
        auto scene=choose(n,all);std::vector<std::tuple<int,int,int>> facts;for(int k=0;k<2;++k)for(auto [a,b]:ax[k].g)facts.emplace_back(k,a,b);
        std::shuffle(facts.begin(),facts.end(),rng);
        std::ostringstream hdr;hdr<<"Geometry:";for(int i=0;i<n;++i)hdr<<' '<<letter(i);hdr<<" | 1 1 | ";
        for(size_t i=0;i<facts.size();++i){auto [k,a,b]=facts[i];if(i)hdr<<"; ";hdr<<axisword(k)<<' '<<letter(a)<<' '<<letter(b)<<" 0.05";}
        auto canon=facts;std::sort(canon.begin(),canon.end());std::ostringstream key;key<<n;for(auto [k,a,b]:canon)key<<':'<<k<<','<<a<<','<<b;
        if(!unique.insert(key.str()).second)throw std::logic_error("duplicate world");
        std::ostringstream lay;lay<<"[";lay<<std::fixed<<std::setprecision(6);
        for(int s=0;s<3;++s){if(s)lay<<',';lay<<'[';for(int a=0;a<n;++a){if(a)lay<<',';lay<<"{\"label\":"<<json(letter(a))<<",\"x\":"<<double(scene[s][0][a]+1)/(n+1)<<",\"y\":"<<double(scene[s][1][a]+1)/(n+1)<<",\"w\":0.04,\"h\":0.04}";}lay<<']';}lay<<']';
        int qi=0;
        for(int k=0;k<2;++k){int a=ax[k].a,b=ax[k].b,unknownA=-1,unknownB=-1;
            std::vector<Edge> candidates, cross;
            Rank degree(n);for(auto [i,j]:ax[k].g){++degree[i];++degree[j];}
            for(int i=0;i<n;++i)for(int j=i+1;j<n;++j)if(degree[i]&&degree[j]&&dist(n,ax[k].g,i,j)<0&&dist(n,ax[k].g,j,i)<0&&signs(scene,k,i,j)==2){candidates.emplace_back(i,j);if(dist(n,ax[1-k].g,i,j)>0||dist(n,ax[1-k].g,j,i)>0)cross.emplace_back(i,j);}
            if(!cross.empty())candidates=cross;
            if(!candidates.empty()){auto p=candidates[std::uniform_int_distribution<size_t>(0,candidates.size()-1)(rng)];unknownA=p.first;unknownB=p.second;if(rng()&1)std::swap(unknownA,unknownB);}
            if(unknownA<0)throw std::logic_error("no witness");
            std::array<Edge,3> queries{{{a,b},{b,a},{unknownA,unknownB}}};
            for(int answer=0;answer<3;++answer){auto [u,v]=queries[answer];
                for(bool uk:{false,true}){
                    std::string prompt=hdr.str()+"\nGeometry query: "+axisword(k)+" "+letter(u)+" "+letter(v)+"\n";
                    prompt+=uk?"Літери розташовані на сторінці. ":"Letters stand on a page. ";
                    for(auto [f,x,y]:facts)prompt+=relation(f,x,y,uk);
                    if(uk)prompt+="Питання: чи "+letter(u)+(k?" вище за ":" ліворуч від ")+letter(v)+"? Відповідайте одним словом: yes (так), no (ні), unknown (якщо це не випливає з тверджень).";
                    else prompt+="Question: is "+letter(u)+(k?" above ":" left of ")+letter(v)+"? Answer with one word: yes, no, or unknown if the statements do not decide it.";
                    std::string cls=answer==2?"unknown":"decided",shape=family?"diamond":"path-with-branches";
                    auto& o=out[family];
                    o<<"{\"answer\":"<<answer<<",\"chain\":"<<(answer==0?dist(n,ax[k].g,u,v):0)<<",\"class\":"<<json(cls)<<",\"depth\":"<<dist(n,ax[k].g,a,b)<<",\"distance\":"<<(answer==2?0:dist(n,ax[k].g,a,b))<<",\"header\":\"geometry\",\"kind\":"<<json("order-"+shape+"-"+std::to_string(n)+"-"+cls)<<",\"named_query\":{\"kind\":"<<json(axisword(k))<<",\"a\":"<<json(letter(u))<<",\"b\":"<<json(letter(v))<<"},\"options\":[\"yes\",\"no\",\"unknown\"],\"orders_among_twelve\":"<<signs(all,k,u,v)<<",\"orders_shown\":"<<signs(scene,k,u,v)<<",\"question\":"<<json(prompt)<<",\"question_index\":"<<qi++<<",\"reply\":\"words\",\"scene\":"<<lay.str()<<",\"shape\":"<<json(shape)<<",\"language\":"<<json(uk?"uk":"en")<<",\"video\":"<<json("hope-order-preflight-"+std::to_string(w))<<"}\n";++rows;
                }
            }
        }
    }
    std::cout<<"rows="<<rows<<" worlds="<<unique.size()<<"\n";
}

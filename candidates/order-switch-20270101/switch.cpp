#include <nlohmann/json.hpp>
#include <random>
#include <numeric>
#include <iostream>
#include <fstream>
#include <set>
#include <tuple>
#include <optional>
#include <algorithm>
#include <array>
#include <stdexcept>
namespace h {
enum class Axis {left,above};
enum class Relation {yes,no,unknown};
}
struct Edge {h::Axis axis;size_t u,v;};
using json=nlohmann::json;
struct Query {h::Axis axis;size_t u,v;};
void require(bool x){if(!x)throw std::runtime_error("causal bank mismatch");}
const char* axis_name(h::Axis a){return a==h::Axis::left?"left":"above";}
h::Axis other(h::Axis a){return a==h::Axis::left?h::Axis::above:h::Axis::left;}
std::vector<size_t> topo(size_t n,const std::vector<Edge>& es,h::Axis a,std::optional<Query> q={}){
    std::vector<std::vector<size_t>> adj(n);std::vector<size_t> deg(n);
    auto add=[&](size_t u,size_t v){adj[u].push_back(v);++deg[v];};
    for(const auto& e:es)if(e.axis==a)add(e.u,e.v);
    if(q&&q->axis==a)add(q->u,q->v);
    std::vector<size_t> ranks(n,n);
    for(size_t k=0;k<n;++k){
        size_t u=0;while(u<n&&(deg[u]||ranks[u]!=n))++u;
        require(u<n);ranks[u]=k;for(auto v:adj[u])--deg[v];
    }
    return ranks;
}
// Independent DFS, not the teacher's bitset closure.
bool reaches(size_t n,const std::vector<Edge>& es,Query q){
    std::vector<bool> seen(n);std::vector<size_t> stack{q.u};seen[q.u]=true;
    while(!stack.empty()){
        auto u=stack.back();stack.pop_back();
        for(const auto& e:es)if(e.axis==q.axis&&e.u==u&&!seen[e.v]){
            if(e.v==q.v)return true;
            seen[e.v]=true;stack.push_back(e.v);
        }
    }return false;
}
h::Relation gold(size_t n,const std::vector<Edge>& es,Query q){
    const bool yes=reaches(n,es,q),no=reaches(n,es,{q.axis,q.v,q.u});require(!(yes&&no));
    return yes?h::Relation::yes:no?h::Relation::no:h::Relation::unknown;
}
json layouts(size_t n,const std::vector<std::string>& names,const std::vector<Edge>& es,Query q,h::Relation g){
    json result=json::array();
    for(int w=0;w<2;++w){
        std::optional<Query> constraint;
        if(g==h::Relation::unknown)constraint=w?Query{q.axis,q.v,q.u}:q;
        const auto x=topo(n,es,h::Axis::left,constraint),y=topo(n,es,h::Axis::above,constraint);
        json frame=json::array();
        for(size_t i=0;i<n;++i)frame.push_back({{"label",names[i]},{"x",double(x[i]+1)/double(n+1)},{"y",double(y[i]+1)/double(n+1)},{"w",0.01},{"h",0.01}});
        result.push_back(std::move(frame));
    }return result;
}
std::string prompt(const std::vector<std::string>& names,const std::vector<Edge>& es,Query q){
    std::string s="Geometry:";
    for(const auto& name:names)s+=" "+name;
    s+=" | 1 1 | ";
    for(size_t k=0;k<es.size();++k){
        if(k)s+="; ";
        const auto& e=es[k];
        s+=std::string(axis_name(e.axis))+" "+names[e.u]+" "+names[e.v]+" 0.01";
    }
    if(es.empty())s+="none";
    s+="\nGeometry query: "+std::string(axis_name(q.axis))+" "+names[q.u]+" "+names[q.v];
    s+="\nDo the given relations require this strict order? Answer yes, no, or unknown.";
    return s;
}

void generate(std::string path,unsigned worlds,uint64_t seed,bool held){
    std::mt19937_64 rng(seed);
    std::ofstream out(path);require(bool(out));
    constexpr size_t n=16;
    for(unsigned w=0;w<worlds;++w){
        const auto ax=rng()%2?h::Axis::left:h::Axis::above,ay=other(ax);
        std::vector<std::string> names;std::set<std::string> seen;
        while(names.size()<n){
            auto name="P"+std::to_string(10000+rng()%90000);
            if(seen.insert(name).second)names.push_back(name);
        }
        std::array<size_t,n> p{};std::iota(p.begin(),p.end(),0);std::shuffle(p.begin(),p.end(),rng);
        // Four immutable triples. Join into two chains of eight nodes.
        // The query compares centres 1 and 4. The two other centres are decoys.
        using Order=std::array<size_t,4>;
        const std::array<Order,4> orders{{{0,1,2,3},{0,3,2,1},{1,0,2,3},{0,1,3,2}}};
        std::array<Query,4> qs{{{ax,p[1],p[4]},{ay,p[0],p[6]},{ay,p[10],p[7]},{ay,p[2],p[8]}}};
        if(rng()%2)std::swap(qs[0].u,qs[0].v);
        if(rng()%2)std::swap(qs[1],qs[2]);
        std::array<int,4> before{};
        std::array<int,2*n> degrees{};
        std::set<std::pair<size_t,size_t>> neighborhood;
        for(size_t k=0;k<4;++k){
            std::vector<Edge> es;
            auto add=[&](size_t a,size_t b){es.push_back({ax,p[a],p[b]});};
            for(size_t t=0;t<12;t+=3){add(t,t+1);add(t+1,t+2);}
            for(size_t i=0;i<2;++i){
                size_t a=3*orders[k][2*i],b=3*orders[k][2*i+1];
                add(12+i,a);add(a+2,b);add(b+2,14+i);
            }
            std::array<int,2*n> d{};
            std::set<std::pair<size_t,size_t>> near;
            for(auto e:es){
                ++d[e.u];++d[n+e.v];
                for(auto z:{p[1],p[4]})if(e.u==z||e.v==z)near.emplace(e.u,e.v);
            }
            if(!k){degrees=d;neighborhood=near;}
            require(d==degrees&&near==neighborhood&&near.size()==4);
            for(auto [a,b]:{std::pair{0,3},{3,6},{7,9},{9,10},{2,11},{8,5}})
                es.push_back({ay,p[a],p[b]});
            std::shuffle(es.begin(),es.end(),rng);
            for(size_t j=0;j<4;++j){
                auto q=qs[j];auto g=gold(n,es,q);int y=static_cast<int>(g);
                if(!k)before[j]=y;
                require(before[0]!=2);
                require(y==(j?before[j]:k==1?2:k==2?1-before[0]:before[0]));
                auto id=std::string(held?"switch-held-":"switch-train-")+std::to_string(w);
                json row={{"video",id},{"kind","causal-order-v1"},{"question_index",4*k+j},
                    {"question",prompt(names,es,q)},{"reply","words"},{"options",{"yes","no","unknown"}},
                    {"answer",y},{"scene",layouts(n,names,es,q,g)},
                    {"causal_variant",k},{"causal_query",j},{"entity_count",n}};
                out<<row.dump()<<'\n';
            }
        }
    }
    out.close();require(bool(out));
}
int main(){
    generate("train.jsonl",64,2027010103,false);
    generate("valid.jsonl",32,2027010104,true);
}


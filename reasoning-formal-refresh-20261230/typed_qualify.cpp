#include "labnn/reasoning/torch_typed_formal_graph.h"
#include <nlohmann/json.hpp>
#include <iostream>
using namespace labnn::reasoning;
int main(){
 std::string line; size_t n=0, f=0, e=0, s=0, sf=0;
 while(std::getline(std::cin,line)){
 if(line.empty())continue;
 auto j=nlohmann::json::parse(line);++n;
 auto p=parse_formal(j.at("formal").get<std::string>());if(!p){std::cout<<"parse "<<n<<" "<<p.error()<<"\n";continue;}
 auto cls=formal_answer_class(j.at("subject").get<std::string>(),j.at("answer").get<std::string>());
 auto forward=typed_problem(*p,false);f+=forward&&forward->target[size_t(forward->query)]==cls;
 auto exact=typed_problem(*p,true);bool ok=exact&&exact->target[size_t(exact->query)]==cls;e+=ok;
 if(!ok)std::cout<<"exact "<<n<<" "<<(exact?std::to_string(exact->target[size_t(exact->query)]):exact.error())<<" expected "<<cls<<"\n";
 if(j.at("subject")=="counts"){++s; auto p2=typed_problem(*p,true,CountCompile::sum);sf+=p2&&p2->target[size_t(p2->query)]==cls;}
 }
 std::cout<<"rows="<<n<<" forward="<<f<<" exact="<<e<<" count_sum="<<sf<<"/"<<s<<"\n";return n&&e==n&&s==sf?0:1;
}

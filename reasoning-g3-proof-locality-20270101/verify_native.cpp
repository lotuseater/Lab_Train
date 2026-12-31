#include "labnn/reasoning/formal_engine.h"
#include <iostream>
#include <string>
int main(){using namespace labnn::reasoning;std::string line;size_t seen=0;
while(std::getline(std::cin,line)){auto a=line.find('\t'),b=line.find('\t',a+1);if(a==line.npos||b==line.npos)return 2;
auto p=parse_formal(std::string_view(line).substr(0,a));if(!p){std::cerr<<"parse "<<seen<<" "<<p.error()<<'\n';return 3;}
auto g=check_grounded(*p,std::string_view(line).substr(b+1));if(!g){std::cerr<<"ground "<<seen<<" "<<g.error()<<'\n';return 4;}
auto y=solve(*p);if(!y||*y!=std::string_view(line).substr(a+1,b-a-1)){std::cerr<<"solve "<<seen<<" "<<(y?*y:y.error())<<'\n';return 5;}++seen;}
std::cout<<seen<<"/"<<seen<<" Native formal parse, grounding and solve PASS\n";return seen==6144?0:6;}

#include <nlohmann/json.hpp>
#include <iostream>
#include <fstream>
#include <map>
#include <sstream>
#include <set>
#include <array>
#include <stdexcept>
using namespace std;
using J=nlohmann::json;
void check(bool ok){if(!ok)throw runtime_error("invalid causal panel");}
int main(int argc,char** argv){
 check(argc==2);
 ifstream input(argv[1]);check(bool(input));
 string line;
 map<string,array<int,16>> bits;
 int hits=0,affected=0,rows=0,base4=0;
 while(getline(input,line)){
  auto r=J::parse(line);
  int idx=r.at("question_index"),y=r.at("answer");
  string world=r.at("video"),prompt=r.at("question");
  check(idx>=0&&idx<16&&idx==4*r.at("causal_variant").get<int>()+r.at("causal_query").get<int>());
  auto& flags=bits[world][idx];check(!flags);
  auto pos=prompt.find("\nGeometry query: ");check(pos!=string::npos);
  istringstream query(prompt.substr(pos+17));
  string axis,a,b,rel,u,v,m;
  check(bool(query>>axis>>a>>b));
  auto start=prompt.find(" | 1 1 | ");check(start!=string::npos);
  istringstream es(prompt.substr(start+9,pos-start-9));
  bool ao=false,ai=false,bo=false,bi=false,direct=false;
  map<string,int> ids;
  auto id=[&](const string& s){return ids.try_emplace(s,int(ids.size())).first->second;};
  bool graph[16][16]{};
  while(es>>rel>>u>>v>>m)if(rel==axis){
   ao|=a==u;ai|=a==v;bo|=b==u;bi|=b==v;
   direct|=(a==u&&b==v)||(b==u&&a==v);
   int x=id(u),z=id(v);check(ids.size()<=16);graph[x][z]=true;
  }
  for(int k=0;k<16;k++)for(int i=0;i<16;i++)for(int j=0;j<16;j++)
   graph[i][j]|=graph[i][k]&&graph[k][j];
  for(int k=0;k<16;k++)check(!graph[k][k]);
  int x=id(a),z=id(b);check(ids.size()<=16);
  check(y==(graph[x][z]?0:graph[z][x]?1:2));
  int pred=ao&&bi?0:bo&&ai?1:2;
  base4+=idx%4==0&&pred==y;
  if(!direct&&((ao&&ai)||(bo&&bi)))pred=2;
  flags=1+(pred==y);hits+=pred==y;affected+=idx%4==0&&pred==y;++rows;
 }
 int all4=0,all16=0;
 for(auto& [w,arr]:bits){
  bool ok=true,full=true;
  for(int i=0;i<16;i++){check(arr[i]!=0);full&=arr[i]==2;if(i%4==0)ok&=arr[i]==2;}
  all4+=ok;all16+=full;
 }
 check(rows>0);
 cout<<"closure "<<rows<<"/"<<rows<<" endpoint "<<hits<<" affected "<<affected<<" simple_affected "<<base4<<" all4 "<<all4<<" all16 "<<all16<<" worlds "<<bits.size()<<endl;
}

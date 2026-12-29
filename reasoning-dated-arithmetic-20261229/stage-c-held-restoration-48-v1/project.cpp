#include "dated_notice_projection.h"
#include <iostream>
#include <map>
#include <chrono>
using namespace labnn::dated_notice;
int main(){
 std::map<std::string,Op> ops{{"put",Op::put},{"replace",Op::replace},{"withdraw",Op::withdraw},{"draft",Op::draft},{"copy",Op::copy},{"confirm",Op::confirm}};
 size_t n; while(std::cin>>n){
 std::vector<Notice> ns; for(size_t i=0;i<n;i++){Notice x; std::string op,val;std::cin>>x.id>>x.field>>x.source>>x.prior>>op>>x.observed>>x.from>>x.until>>val;x.op=ops.at(op);if(val!="-")x.value=std::stoll(val);ns.push_back(x);}
 auto t=std::chrono::steady_clock::now();auto es=Projector::compile(ns);auto ns_time=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-t).count();
 std::cout<<es.size()<<" "<<ns_time<<"\n"; for(auto&e:es){std::cout<<e.episode<<"\t"<<e.support;if(e.put)std::cout<<"\t"<<e.put->from<<"\t"<<e.put->until<<"\t"<<e.put->text;std::cout<<"\n";}
 }
}

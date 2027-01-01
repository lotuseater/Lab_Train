#include <array>
#include <cstdint>
#include <fstream>
#include <string>
#include <iostream>
using I=std::int64_t;
using S=std::string;
int main(int argc,char**argv){
 if(argc!=3)return 2;
 std::ofstream in(argv[1],std::ios::binary),key(argv[2],std::ios::binary);
 if(!in||!key)return 3;
 const std::array<I,4> starts{37,16777208,91177304,2147483632};
 const std::array<S,5> en{"Copy the exact integer ","Are the integers ","Is the first integer smaller than the second: ","Compute the exact integer sum ","Compute the exact integer difference "};
 const std::array<S,5> uk{"Перепишіть точно число ","Чи рівні цілі числа ","Чи перше ціле число менше за друге: ","Обчисліть цілу суму ","Обчисліть цілу різницю "};
 const std::array<S,5> j1{""," and "," and "," + "," - "},j2{""," та "," та "," + "," - "};
 int g=0;
 for(int band=0;band<4;++band)for(int i=0;i<8;++i){
  I a=starts[band]+2*i;if(i%2)a=-a-1;
  I d=a+1;
  bool collision=static_cast<float>(a)==static_cast<float>(d);
  for(int op=0;op<5;++op){
   for(bool ua:{false,true})for(int twin=0;twin<2;++twin){
    I x=a,y=0,v=0;
    switch(op){
    case 0:x=twin?d:a;v=x;break;
    case 1:y=twin?d:a;v=x==y;break;
    case 2:x=twin?d:a;y=twin?a:d;v=x<y;break;
    case 3:y=twin?-d:-a;v=x+y;break;
    case 4:y=twin?a:d;v=x-y;break;
    }
    S q=(ua?uk:en)[op]+std::to_string(x);
    if(op)q+=(ua?j2:j1)[op]+std::to_string(y);
    if(op==1||op==2)q+=ua?"? Дайте 1, якщо так, або 0, якщо ні.":"? Answer 1 for yes, or 0 for no.";
    else q+=ua?". Дайте лише десяткове ціле число.":". Give only the decimal integer.";
    S lng=ua?"uk":"en",id="exactint-0101-"+std::to_string(g)+"-"+lng+"-"+std::to_string(twin);
    in<<"{\"id\":\""<<id<<"\",\"group\":"<<g<<",\"language\":\""<<lng<<"\",\"twin\":"<<twin<<",\"band\":"<<band<<",\"op\":"<<op<<",\"prompt\":\""<<q<<"\"}\n";
    key<<"{\"id\":\""<<id<<"\",\"answer\":\""<<v<<"\",\"collision\":"<<(collision?"true":"false")<<"}\n";
   } ++g;
  }
 }
 return in&&key?0:4;
}

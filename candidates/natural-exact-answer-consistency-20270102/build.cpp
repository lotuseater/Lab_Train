#include "labnative/json.hpp"
#include <algorithm>
#include <array>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <numeric>
#include <random>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>
namespace j=labnative::json;
using I=std::int64_t;
using V=j::Value;
namespace fs=std::filesystem;
struct Q { I n,d; Q(I a,I b=1):n(a),d(b){if(b<=0)throw std::runtime_error("denominator");auto g=std::gcd(a,b);n/=g;d/=g;} };
std::string t(I v){return std::to_string(v);}
std::string uk(I n,const char* one,const char* few,const char* many){I a=n%10,b=n%100;return t(n)+" "+(b>=11&&b<=14?many:a==1?one:a>=2&&a<=4?few:many);}
std::string fraction(Q v){return t(v.n)+(v.d==1?"":"/"+t(v.d));}
I c2(I n){return n*(n-1)/2;}
I c3(I n){return n*(n-1)*(n-2)/6;}
struct Row {std::string prompt,response;};
struct Example{
 std::string family,topic;
 std::vector<I> p;
 Q answer{0};
 std::array<Row,2> language;
};
std::string result(Q a,std::string units,bool uk) {return std::string(uk?"Відповідь: ":"Answer: ")+fraction(a)+(units.empty()?"":" "+units)+"\n";}
Example make(int f,const std::vector<I>& p,bool variant,bool dev){
 Example e;e.p=p;auto a=p[0],b=p[1],c=p[2],d=p.size()>3?p[3]:0;
 auto A=t(a),B=t(b),C=t(c),D=t(d);
 auto put=[&](std::string en,std::string uk,std::string re,std::string ru,std::string ue="",std::string uu=""){
   e.language[0]={std::move(en),result(e.answer,ue,false)+re};
   e.language[1]={std::move(uk),result(e.answer,uu,true)+ru};
 };
 if(f==0){
  e.family="weighted-mean";e.topic="mathematics";I total=a*b+c*d;e.answer=Q(total,a+c);
  put(variant?"A notebook contains "+A+" measurements with mean "+B+", and another "+C+" with mean "+D+". What is the exact mean of all measurements combined?":
              "Combine two sets of measurements: "+A+" observations averaging "+B+" units and "+C+" observations averaging "+D+" units. Find the exact combined average.",
      variant?"У першому зошиті "+uk(a,"вимірювання","вимірювання","вимірювань")+" із середнім "+B+", у другому "+C+" із середнім "+D+". Яке точне середнє всіх вимірювань разом?":
              "Об'єднали дві вибірки: "+uk(a,"вимірювання","вимірювання","вимірювань")+" із середнім "+B+" і "+uk(c,"вимірювання","вимірювання","вимірювань")+" із середнім "+D+". Знайдіть точне спільне середнє.",
      "The total is "+A+"×"+B+" + "+C+"×"+D+" = "+t(total)+". Divide by "+A+"+"+C+" = "+t(a+c)+", giving "+fraction(e.answer)+".",
      "Сума: "+A+"×"+B+" + "+C+"×"+D+" = "+t(total)+". Ділимо на "+A+"+"+C+" = "+t(a+c)+": отримуємо "+fraction(e.answer)+".","units","од.");
 }else if(f==1){
  e.family="inventory-ledger";e.topic="mathematics";I correction=p[4],daily=c-d;e.answer=Q(a+b*daily+correction);
  const auto E=t(correction);
  put(variant?"An archive initially contains "+A+" records. For "+B+" days, "+C+" records are added and "+D+" removed each day. A final correction adds "+E+" records. What is the exact count now?":
              "A catalogue starts with "+A+" entries. On each of the next "+B+" days, it gains "+C+" and loses "+D+" entries. After those days one extra batch of "+E+" entries is added. Find the exact final count.",
      variant?"В архіві спочатку "+uk(a,"запис","записи","записів")+". Протягом "+uk(b,"дня","днів","днів")+" щодня додають "+uk(c,"запис","записи","записів")+" і вилучають "+uk(d,"запис","записи","записів")+". Після цього додають ще "+uk(correction,"запис","записи","записів")+". Скільки записів тепер?":
              "Початкова кількість записів у каталозі: "+A+". Протягом "+uk(b,"дня","днів","днів")+" щоденно додають "+C+" і вилучають "+D+". Наприкінці додають ще "+uk(correction,"запис","записи","записів")+". Знайдіть точну кількість.",
      "The daily net change is "+C+"−"+D+" = "+t(daily)+". Thus "+A+" + "+B+"×("+t(daily)+") + "+E+" = "+fraction(e.answer)+".",
      "Щоденна зміна: "+C+"−"+D+" = "+t(daily)+". Отже, "+A+" + "+B+"×("+t(daily)+") + "+E+" = "+fraction(e.answer)+".","records","зап.");
 }else if(f==2){
  e.family="material-ratio";e.topic="mathematics";e.answer=Q(a*c,b);
  put(variant?"A workshop uses "+A+" grams of clay for "+B+" identical tiles. How many grams are needed for "+C+" tiles if the rate stays the same? Give an exact fraction if necessary.":
              "Making "+B+" identical ceramic tiles consumes "+A+" grams of clay. At the same rate, find the exact amount for "+C+" tiles.",
      variant?"Майстерня використовує "+A+" г глини на "+uk(b,"однакову плитку","однакові плитки","однакових плиток")+". Скільки грамів треба на "+uk(c,"плитку","плитки","плиток")+" за тієї самої норми? За потреби дайте точний дріб.":
              "На виготовлення "+uk(b,"однакової керамічної плитки","однакових керамічних плиток","однакових керамічних плиток")+" витрачають "+A+" г глини. За тієї самої норми знайдіть точну масу для "+uk(c,"плитки","плиток","плиток")+".",
      "Each tile uses "+A+"/"+B+" g. Multiply by "+C+": "+A+"×"+C+"/"+B+" = "+fraction(e.answer)+" g.",
      "На одну плитку припадає "+A+"/"+B+" г. Множимо на "+C+": "+A+"×"+C+"/"+B+" = "+fraction(e.answer)+" г.","g","г");
 }else if(f==3){
  e.family="exactly-one-independent";e.topic="probability";I ways=a*(d-c)+(b-a)*c;e.answer=Q(ways,b*d);
  put(variant?"Two independent library deliveries arrive on time with probabilities "+A+"/"+B+" and "+C+"/"+D+", respectively. What is the exact probability that exactly one arrives on time?":
              "An independent pair of book deliveries has on-time probabilities "+A+"/"+B+" and "+C+"/"+D+". Find the probability that one, but not both, is on time. Use an exact fraction.",
      variant?"Дві незалежні доставки книг прибувають вчасно з імовірностями "+A+"/"+B+" та "+C+"/"+D+" відповідно. Яка точна ймовірність, що вчасно прибуде рівно одна?":
              "Для двох незалежних доставок книг імовірності вчасного прибуття дорівнюють "+A+"/"+B+" і "+C+"/"+D+". Знайдіть точним дробом імовірність, що вчасною буде одна, але не обидві.",
      "The disjoint cases are first on time and second late, or the reverse. Their combined mass is ("+A+"×"+t(d-c)+" + "+t(b-a)+"×"+C+")/("+B+"×"+D+") = "+fraction(e.answer)+".",
      "Несумісні випадки: перша вчасна, друга ні, або навпаки. Сумарна ймовірність: ("+A+"×"+t(d-c)+" + "+t(b-a)+"×"+C+")/("+B+"×"+D+") = "+fraction(e.answer)+".");
 }else if(f==4){
  e.family="exactly-two-marked";e.topic="probability";I total=c3(a+b),ways=c2(a)*b;e.answer=Q(ways,total);
  put(variant?"A game bag holds "+A+" marked counters and "+B+" plain counters. Three are drawn uniformly without replacement. Find the exact chance of drawing exactly two marked counters.":
              "From a shuffled bag of "+A+" marked and "+B+" plain tokens, take three without replacement, each unordered triple equally likely. What is the probability of precisely two marked tokens?",
      variant?"У мішечку "+uk(a,"позначений жетон","позначені жетони","позначених жетонів")+" та "+uk(b,"звичайний жетон","звичайні жетони","звичайних жетонів")+". Випадково витягають три без повернення. Знайдіть точну ймовірність отримати рівно два позначені.":
              "У мішечку є "+uk(a,"позначений жетон","позначені жетони","позначених жетонів")+" та "+uk(b,"звичайний жетон","звичайні жетони","звичайних жетонів")+". З нього беруть три без повернення; усі неупорядковані трійки рівноймовірні. Яка ймовірність рівно двох позначених жетонів?",
      "Choose two marked and one plain: C("+A+",2)×"+B+" = "+t(ways)+". There are C("+t(a+b)+",3) = "+t(total)+" equally likely triples; the ratio is "+fraction(e.answer)+".",
      "Вибираємо два позначені й один звичайний: C("+A+",2)×"+B+" = "+t(ways)+". Усього C("+t(a+b)+",3) = "+t(total)+" рівноймовірних трійок; частка "+fraction(e.answer)+".");
 }else{
  e.family="conditional-number-pairs";e.topic="probability";I all=0,ok=0;
  // First count the possible second numbers for each first number under the modular condition.
  for(I x=0;x<a;++x){I first=(c-x%c)%c; if(first>=b)continue;all+=1+(b-1-first)/c;if(x>first)ok+=1+(std::min(b,x)-1-first)/c;}
  e.answer=Q(ok,all);if(ok<=0||ok>=all)throw std::runtime_error("degenerate conditional");
  put(variant?"Choose independently one integer x uniformly from 0 through "+t(a-1)+" and one integer y uniformly from 0 through "+t(b-1)+". Given that x+y is divisible by "+C+", find the exact probability that x>y.":
              "Two sets of numbered cards are 0…"+t(a-1)+" and 0…"+t(b-1)+". Select one from each uniformly and independently, keeping their order (x,y). Among pairs whose sum is divisible by "+C+", what fraction have x>y?",
      variant?"Незалежно оберіть рівномірно ціле x від 0 до "+t(a-1)+" і ціле y від 0 до "+t(b-1)+". Відомо, що x+y ділиться на "+C+". Знайдіть точну ймовірність x>y.":
              "Два набори карток пронумеровано 0…"+t(a-1)+" та 0…"+t(b-1)+". Рівномірно й незалежно вибираємо по одній, зберігаючи порядок (x,y). Яка частка пар із сумою, кратною "+C+", має x>y?",
      "All ordered pairs initially have equal probability. Filtering by the sum gives "+t(all)+" admissible pairs, of which "+t(ok)+" satisfy x>y. Therefore the conditional probability is "+fraction(e.answer)+".",
      "Спочатку всі впорядковані пари рівноймовірні. Після відбору за сумою лишається "+t(all)+" допустимих пар, із яких "+t(ok)+" мають x>y. Отже, умовна ймовірність дорівнює "+fraction(e.answer)+".");
 }
 // Dev uses a third natural wording per language, absent from supervised samples.
 if(dev){
  if(f==0){
   e.language[0].prompt="One group of "+A+" readings has mean "+B+". A second group of "+C+" readings has mean "+D+". What is the exact mean of the pooled readings, accounting for both group sizes?";
   e.language[1].prompt="Перша група містить "+uk(a,"показник","показники","показників")+" із середнім "+B+". У другій групі — "+uk(c,"показник","показники","показників")+", середнє "+D+". Яке точне середнє об'єднаної множини з урахуванням розмірів груп?";
  }else if(f==1){
   e.language[0].prompt="The record counter initially displays "+A+". For each of "+B+" consecutive days the change log shows +"+C+" and −"+D+". Then another "+t(p[4])+" records are inserted. What does the counter show after these changes?";
   e.language[1].prompt="Початкове значення лічильника записів — "+A+". Упродовж "+uk(b,"дня","днів","днів")+" поспіль щодня реєструють зміни +"+C+" та −"+D+". Потім додають ще "+uk(p[4],"запис","записи","записів")+". Що покаже лічильник?";
  }else if(f==2){
   e.language[0].prompt="The material log shows "+A+" g of clay for "+B+" identical tiles. Using the same material per tile, calculate the exact mass for a production count of "+C+".";
   e.language[1].prompt="За журналом витрат на "+A+" г глини припадає "+uk(b,"однакова плитка","однакові плитки","однакових плиток")+". Яка точна маса потрібна, якщо заплановано "+uk(c,"таку саму плитку","такі самі плитки","таких самих плиток")+"?";
  }else if(f==3){
   e.language[0].prompt="For two independent book arrivals, the on-time chances are "+A+" out of "+B+" and "+C+" out of "+D+". How likely is a mismatch in punctuality, meaning only one arrives on time? Give an exact fraction.";
   e.language[1].prompt="Для двох незалежних доставок шанс вчасного прибуття дорівнює "+A+" із "+B+" та "+C+" із "+D+". Яка точна ймовірність, що результати щодо вчасності різні, тобто лише одна доставка вчасна?";
  }else if(f==4){
   e.language[0].prompt="There are "+A+" marked counters mixed with "+B+" unmarked counters. A uniform random triple is removed, with no returns. What fraction of triples contain precisely two marked counters?";
   e.language[1].prompt="Змішано "+uk(a,"позначений жетон","позначені жетони","позначених жетонів")+" і "+uk(b,"непозначений жетон","непозначені жетони","непозначених жетонів")+". Навмання й без повернення дістають трійку. Яка частка таких трійок містить рівно два позначені жетони?";
  }else{
   e.language[0].prompt="Form an ordered pair (x,y) by independently and uniformly choosing x from 0 to "+t(a-1)+" and y from 0 to "+t(b-1)+". Retain only pairs with a sum divisible by "+C+". Of the retained pairs, what exact fraction has first number larger than second?";
   e.language[1].prompt="Утворіть впорядковану пару (x,y): незалежно й рівномірно виберіть x від 0 до "+t(a-1)+" та y від 0 до "+t(b-1)+". Залиште лише пари із сумою, кратною "+C+". Яка точна частка залишених пар має перше число більше за друге?";
  }
 }
 return e;
}
int main(int argc,char**argv)try{
 if(argc!=2)throw std::runtime_error("build OUT");
 fs::path out=argv[1];fs::create_directories(out);
 std::ofstream train(out/"train.jsonl"),dev(out/"dev.jsonl"),keys(out/"key.jsonl");if(!train||!dev||!keys)throw std::runtime_error("open output");
 std::mt19937_64 rng(202701020615ULL);
 const auto rnd=[&](I lo,I hi){return lo+I(rng()%std::uint64_t(hi-lo+1));};
 for(int f=0;f<6;++f){std::set<std::vector<I>> unique;
  for(int w=0;w<80;){std::vector<I> p;
   if(f==0)p={rnd(3,25),rnd(8,80),rnd(4,29),rnd(8,81)};
   if(f==1)p={rnd(1000000000,4000000000),rnd(4,30),rnd(2,120),rnd(1,110),rnd(2,200)};
   if(f==2)p={rnd(90,4500),rnd(3,37),rnd(4,90)};
   if(f==3){I b=rnd(3,17),d=rnd(4,19);p={rnd(1,b-1),b,rnd(1,d-1),d};}
   if(f==4)p={rnd(3,15),rnd(3,15),0};
   if(f==5)p={rnd(4,16),rnd(4,18),rnd(2,6)};
   if((f==0&&p[1]==p[3])||(f==1&&p[2]==p[3])||(f==2&&p[1]==p[2]))continue;
   if(f==5){I n=0,k=0;for(I x=0;x<p[0];++x)for(I y=0;y<p[1];++y)if((x+y)%p[2]==0){++n;k+=x>y;}if(k==0||k==n)continue;}
   auto canonical=p;
   if(f==0)canonical=std::min(p,std::vector<I>{p[2],p[3],p[0],p[1]});
   if(f==2){auto q=Q(p[0],p[1]);canonical={q.n,q.d,p[2]};}
   if(f==3){auto x=Q(p[0],p[1]),y=Q(p[2],p[3]);canonical=std::min(std::vector<I>{x.n,x.d,y.n,y.d},std::vector<I>{y.n,y.d,x.n,x.d});}
   if(!unique.insert(canonical).second)continue;
   auto e=make(f,p,(w%2)==1,w>=64);std::string group="nat-exact-20270102/"+e.family+"/"+t(w);
   const std::string split=w<64?"train":"dev";auto& os=w<64?train:dev;
   std::vector<V> params;for(auto v:p)params.push_back(j::number(v));
   keys<<j::dump(j::object({{"group_id",j::string(group)},{"family",j::string(e.family)},{"split",j::string(split)},{"parameters",j::array(std::move(params))},{"numerator",j::number(e.answer.n)},{"denominator",j::number(e.answer.d)}}))<<'\n';
   for(int l=0;l<2;++l){std::string lang=l?"uk":"en";auto& r=e.language[l];os<<j::dump(j::object({{"id",j::string(group+"/"+lang)},{"group_id",j::string(group)},{"topic",j::string(e.topic)},{"language",j::string(lang)},{"prompt",j::string(r.prompt)},{"response",j::string(r.response)}}))<<'\n';}
   ++w;
  }
 }
 std::cout<<"768 train / 192 dev bilingual rows, 384 / 96 distinct worlds\n";return 0;
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}

// Deterministic, model-independent candidate stream. C++23, std only.
// Generate candidate EN/UK worlds; do not select by approximate token counts.
#include <array>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>
using S=std::string;
static S num(int x){return std::to_string(x);}
struct Rng{
    std::uint64_t x;
    std::uint64_t next(){std::uint64_t z=(x+=0x9e3779b97f4a7c15ULL);z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;z=(z^(z>>27))*0x94d049bb133111ebULL;return z^(z>>31);}
    int between(int a,int b){return a+int(next()%std::uint64_t(b-a+1));}
};
static S json(const S& s){
    S t="\"";
    for(unsigned char c:s){
        if(c=='\\'||c=='"'){t+='\\';t+=char(c);}
        else if(c=='\n')t+="\\n";
        else if(c=='\r')t+="\\r";
        else if(c=='\t')t+="\\t";
        else if(c<32)throw std::runtime_error("unexpected control");
        else t+=char(c);
    }
    return t+"\"";
}
struct Labels{S first,second,units1,units2;};
static Labels labels(int f,bool uk){
    if(!uk){
        static const std::array<Labels,6> x{{
            {"Stock","Sent","items","items"},{"Balance","Refund","credits","credits"},
            {"Finish","Slack","minutes","minutes"},{"Accepted","Scrap","pieces","pieces"},
            {"Qualified","Score","people","points"},{"Remaining","Revised","pages","pages"}}};
        return x.at(f);
    }
    static const std::array<Labels,6> x{{
        {"Запас","Видано","од.","од."},{"Залишок","Повернення","кредитів","кредитів"},
        {"Завершення","Резерв","хв","хв"},{"Прийнято","Брак","шт.","шт."},
        {"Кількість учасників","Сума балів","осіб","балів"},{"Залишилось","Повторено","стор.","стор."}}};
    return x.at(f);
}
static S answer(const Labels& l,int a,int b,int style,bool uk){
    const S x=num(a),y=num(b);
    // Concise numeric reporting is itself an ordinary valid answer when the
    // question explicitly specifies ordered measures. No added tokens merely
    // to hit a tokenizer length, and no cropping of either numerical value.
    switch(style){
        case 0:return x+", "+y;
        case 1:return x+", "+y+".";
        case 2:return x+"; "+y;
        case 3:return x+"; "+y+".";
        case 4:return "("+x+", "+y+")";
        case 5:return x+" "+y;
        case 6:return x+"\n"+y;
        case 7:return x+(uk?" і ":" and ")+y;
        case 8:return x+(uk?" і ":" and ")+y+".";
        case 9:return x+" "+l.units1+"; "+y+" "+l.units2+".";
        case 10:return x+" "+l.units1+", "+y+" "+l.units2;
        case 11:return x+" "+l.units1+(uk?" і ":" and ")+y+" "+l.units2+".";
        case 12:return l.first+": "+x+"; "+l.second+": "+y;
        case 13:return l.first+" "+x+", "+l.second+" "+y;
        case 14:return l.first+" = "+x+", "+l.second+" = "+y;
        default:return l.first+": "+x+". "+l.second+": "+y+".";
    }
}
static S format(const Labels& l,int style,bool uk){
    // The ordered values are complete outputs, not a clipped explanatory
    // answer. Form is prescribed before calculation and never sees the gold.
    if(uk){
        static const std::array<S,16> x{{
            "Подайте лише два числа, розділені комою.",
            "Подайте два числа через кому з крапкою наприкінці.",
            "Подайте лише два числа, розділені крапкою з комою.",
            "Подайте два числа через крапку з комою, завершивши відповідь крапкою.",
            "Запишіть упорядковану пару чисел у дужках.",
            "Запишіть два числа через пробіл.",
            "Подайте два числа, кожне в окремому рядку.",
            "Запишіть два числа, сполучені словом і.",
            "Запишіть два числа, сполучені словом і, з крапкою наприкінці.",
            "Укажіть два числа з одиницями вимірювання, розділивши їх крапкою з комою.",
            "Укажіть обидва числа з одиницями вимірювання через кому.",
            "Подайте числа з одиницями вимірювання, сполучені словом і.",
            "Запишіть дві підписані величини через крапку з комою.",
            "Назвіть кожну величину та її число через кому.",
            "Подайте дві підписані рівності зі знаком дорівнює.",
            "Подайте дві підписані величини в окремих реченнях."}};
        return x.at(style)+" Показники у порядку: "+l.first+", "+l.second+".";
    }
    static const std::array<S,16> x{{
        "Return only the two numbers separated by a comma.",
        "Return the two numbers separated by a comma, ending with a period.",
        "Return only the two numbers separated by a semicolon.",
        "Return the two numbers separated by a semicolon, ending with a period.",
        "Write an ordered pair of numbers in parentheses.",
        "Write the two numbers separated by a space.",
        "Write the two numbers on separate lines.",
        "Write the two numbers joined by the word and.",
        "Write the two numbers joined by and, ending with a period.",
        "Report the two numerical values with units, separated by a semicolon.",
        "Report the two numerical values with units, separated by a comma.",
        "Report the two quantities with units, joining them by and.",
        "Report the two labelled values separated by a semicolon.",
        "Name each measure and its value, separating them by a comma.",
        "Write two labelled equalities with equals signs.",
        "Write two labelled quantities in separate statements."}};
    return x.at(style)+" The requested names, in order, are "+l.first+" and "+l.second+".";
}
struct Problem{S prompt;int first,second;};
static S entry(int i,bool uk){return (uk?"Запис ":"Entry ")+num(i)+": ";}
static Problem make(int f,bool uk,Rng& r,int n,int prose,int style){
    auto l=labels(f,uk); S p;int a=0,b=0;
    if(f==0){
        int opening=r.between(300,480);a=opening;
        p=uk?"Комірник звіряє журнал видачі товару. На початку на складі було "+num(opening)+" одиниць. Усі надходження зараховано до запасу, усі видані одиниці списано. Жодних інших рухів не було.\n"
            :"A storekeeper reconciles an inventory journal. Opening stock was "+num(opening)+" items. Every received item joins the usable stock and every issued item leaves it. There were no movements other than the entries below.\n";
        for(int i=1;i<=n;++i){
            int in=r.between(6,35),out=r.between(7,30);a+=in-out;b+=out;
            const int wording=(prose+r.between(0,2))%3;
            p+=entry(i,uk);
            if(uk)p+=(wording==0?"До складу надійшло "+num(in)+" одиниць, а покупцям цього разу видали "+num(out)+" одиниць.\n":wording==1?"Після приймання "+num(in)+" одиниць працівники видали замовникам "+num(out)+" одиниць із загального запасу.\n":"Зареєстровано надходження "+num(in)+" одиниць та видачу "+num(out)+" одиниць зі складу в межах цього робочого запису.\n");
            else p+=(wording==0?"The delivery added "+num(in)+" usable items, while customer orders took "+num(out)+" items out of the same stock.\n":wording==1?"After accepting "+num(in)+" items from the supplier, the team issued "+num(out)+" items to customers from the shared store.\n":"The signed stock record shows a receipt of "+num(in)+" items and an issue of "+num(out)+" items, both fully processed.\n");
        }
        p+=uk?"Знайдіть запас після останнього запису та загальну кількість виданих одиниць. Не плутайте видачу з чистою зміною запасу.\n":"Find the usable stock after the final entry and the total number of items issued throughout the journal. Do not confuse aggregate issues with the net change of inventory.\n";
    }else if(f==1){
        int start=r.between(1000,1300);a=start;
        p=uk?"Касир веде бюджет майстерні. Початковий баланс становив "+num(start)+" кредитів. Вартість покупки дорівнює кількості одиниць, помноженій на ціну одиниці; повернення одразу збільшує баланс. Нижче наведено всі операції.\n"
            :"A workshop treasurer reconciles a purchasing account. The initial balance was "+num(start)+" credits. Purchase cost is quantity times the stated unit price; each refund is credited directly back to the balance. All transactions are listed below.\n";
        for(int i=1;i<=n;++i){
            int q=r.between(2,8),price=r.between(3,10),refund=r.between(0,9);a-=q*price-refund;b+=refund;
            const int wording=(prose+r.between(0,2))%3;
            p+=entry(i,uk);
            if(uk)p+=(wording==0?"Майстерня придбала "+num(q)+" одиниць за ціною "+num(price)+" кредитів кожна й отримала повернення "+num(refund)+" кредитів.\n":wording==1?"Сплачено за "+num(q)+" одиниць по "+num(price)+" кредитів; після перевірки рахунку зараховано "+num(refund)+" кредитів повернення.\n":"У рахунку кількість становить "+num(q)+", ціна одиниці — "+num(price)+" кредитів, а окремий кредит повернення — "+num(refund)+".\n");
            else p+=(wording==0?"The workshop bought "+num(q)+" units at "+num(price)+" credits apiece and received a refund of "+num(refund)+" credits on the account.\n":wording==1?"The recorded quantity was "+num(q)+" at a unit price of "+num(price)+" credits, followed by a separate refund of "+num(refund)+" credits.\n":"The invoice lists "+num(q)+" units, each costing "+num(price)+" credits, and a confirmed reimbursement of "+num(refund)+" credits to the same budget.\n");
        }
        p+=uk?"Обчисліть остаточний баланс і суму всіх повернень; не віднімайте повернення як витрату.\n":"Calculate the final available balance and the sum of the refunds; a refund is not an additional purchase expense.\n";
    }else if(f==2){
        int deadline=r.between(650,820);a=0;
        p=uk?"Редакційна команда планує послідовний робочий день. Ліміт часу становить "+num(deadline)+" хвилин від початку дня. Для кожного завдання до робочого часу додається підготовка; завдання не перекриваються, інших перерв немає.\n"
            :"An editorial team plans a sequential working day. Its deadline is "+num(deadline)+" minutes after the start of the day. Each task consumes its working time plus a separate preparation period. Tasks never overlap and no other break is scheduled.\n";
        for(int i=1;i<=n;++i){
            int work=r.between(15,42),prep=r.between(3,10);a+=work+prep;
            const int wording=(prose+r.between(0,2))%3;
            p+=entry(i,uk);
            if(uk)p+=(wording==0?"Редагування займає "+num(work)+" хвилин, а підготовка матеріалів перед ним потребує ще "+num(prep)+" хвилин.\n":wording==1?"Для цього завдання виділено "+num(work)+" хвилин роботи та "+num(prep)+" хвилин на передачу матеріалів, обидва періоди окремі.\n":"За планом робота потребує "+num(work)+" хвилин, підготовчий етап — "+num(prep)+" хвилин; їх виконують послідовно.\n");
            else p+=(wording==0?"Editing occupies "+num(work)+" minutes, and preparing its source material before the edit occupies another "+num(prep)+" minutes.\n":wording==1?"The task has "+num(work)+" minutes of productive work and "+num(prep)+" minutes for handover; both periods are separate.\n":"The work allocation is "+num(work)+" minutes with a distinct preparation allocation of "+num(prep)+" minutes, performed in sequence.\n");
        }
        b=deadline-a;
        p+=uk?"Знайдіть час завершення від початку дня та невикористаний резерв до ліміту.\n":"Determine the finishing time measured from the start of the day and the unused time before the deadline.\n";
    }else if(f==3){
        p=uk?"Контролер перевіряє незалежні партії виробів. Спочатку відбраковують дефектні вироби. Частину з них ремонтують успішно й повертають до прийнятих; решта браку остаточна. У кожному записі ремонт стосується саме цієї партії.\n"
            :"A quality inspector reviews independent batches of products. Defective pieces are initially rejected. A subset is successfully repaired and moved back to the accepted stock; the unrepaired remainder is scrap. Each repair count belongs to that same batch.\n";
        for(int i=1;i<=n;++i){
            int count=r.between(18,55),bad=r.between(3,13),good=r.between(0,bad);a+=count-bad+good;b+=bad-good;
            const int wording=(prose+r.between(0,2))%3;
            p+=entry(i,uk);
            if(uk)p+=(wording==0?"Оглянуто "+num(count)+" виробів, спочатку відхилено "+num(bad)+", після ремонту прийнято ще "+num(good)+" з відхилених.\n":wording==1?"У партії "+num(count)+" виробів; "+num(bad)+" спочатку визнали дефектними, а "+num(good)+" із них успішно відремонтували.\n":"Під час перевірки "+num(count)+" виробів виявлено "+num(bad)+" дефектних; повторну перевірку після ремонту пройшли "+num(good)+" із дефектних.\n");
            else p+=(wording==0?"Inspection covered "+num(count)+" pieces, initially rejected "+num(bad)+", and later accepted "+num(good)+" of those rejects after successful repair.\n":wording==1?"The batch contained "+num(count)+" pieces; "+num(bad)+" were first classified as defective and "+num(good)+" of those were repaired successfully.\n":"Of the "+num(count)+" inspected pieces, "+num(bad)+" failed the first inspection; "+num(good)+" of the failed pieces passed after repair.\n");
        }
        p+=uk?"Обчисліть загальну кількість прийнятих виробів після ремонту та кількість остаточного браку.\n":"Find the total count of accepted pieces after all repairs and the total count of pieces that remain scrap.\n";
    }else if(f==4){
        int hours=r.between(5,9),score=r.between(50,75),abs=r.between(1,3);
        p=uk?"Комісія відбирає учасників за єдиним правилом. Потрібно відпрацювати щонайменше "+num(hours)+" годин, набрати щонайменше "+num(score)+" балів і мати не більше "+num(abs)+" пропусків. Усі умови обов’язкові; кожен запис описує окрему особу.\n"
            :"A committee selects participants by one uniform rule. A participant must work at least "+num(hours)+" hours, earn at least "+num(score)+" points, and have no more than "+num(abs)+" absences. Every condition is mandatory and each entry describes a different person.\n";
        for(int i=1;i<=n;++i){
            int h=r.between(hours-3,hours+5),s=r.between(score-15,score+20),d=r.between(0,abs+2);
            if(i==1){h=hours+r.between(0,3);s=score+r.between(0,8);d=r.between(0,abs);}
            if(i==2){h=hours-1;}
            if(h>=hours&&s>=score&&d<=abs){++a;b+=s;}
            const int wording=(prose+r.between(0,2))%3;
            p+=entry(i,uk);
            if(uk)p+=(wording==0?"Учасник відпрацював "+num(h)+" годин, отримав "+num(s)+" балів за роботу й мав "+num(d)+" пропусків.\n":wording==1?"Звіт про особу містить "+num(h)+" годин роботи, результат "+num(s)+" балів та "+num(d)+" пропусків; інших умов немає.\n":"Зафіксовано "+num(h)+" відпрацьованих годин, "+num(s)+" набраних балів і "+num(d)+" пропусків цього учасника.\n");
            else p+=(wording==0?"The participant completed "+num(h)+" hours of work, earned "+num(s)+" points for the work, and had "+num(d)+" absences.\n":wording==1?"The individual's report lists "+num(h)+" working hours, a score of "+num(s)+" points, and "+num(d)+" absences; no other conditions apply.\n":"The recorded evidence is "+num(h)+" completed hours, "+num(s)+" points earned, and "+num(d)+" absences for this applicant.\n");
        }
        p+=uk?"Порахуйте осіб, які відповідають усім вимогам, і суму їхніх балів. Бали решти людей не додавайте.\n":"Count the people satisfying every condition and add only their scores. Points earned by people who do not qualify must not contribute.\n";
    }else{
        p=uk?"Група учнів читає незалежні розділи посібника. У кожному записі зазначено обсяг розділу, вперше прочитані сторінки та повторно прочитані сторінки з уже прочитаних. Повторення не зменшує кількість непрочитаних сторінок.\n"
            :"A study group reads independent chapters of a manual. Each entry gives the chapter length, pages read for the first time, and pages reread out of those already read. Revisiting a page never reduces the outstanding unread count.\n";
        for(int i=1;i<=n;++i){
            int total=r.between(21,65),done=r.between(12,total),review=r.between(0,done/2);a+=total-done;b+=review;
            const int wording=(prose+r.between(0,2))%3;
            p+=entry(i,uk);
            if(uk)p+=(wording==0?"Розділ має "+num(total)+" сторінок; уперше прочитано "+num(done)+" сторінок і з них повторено "+num(review)+".\n":wording==1?"У цьому розділі "+num(total)+" сторінок, виконано первинне читання "+num(done)+" сторінок, а "+num(review)+" уже прочитаних сторінок повторено.\n":"За планом "+num(total)+" сторінок; новими були "+num(done)+" прочитаних сторінок, окремо повторили "+num(review)+" із них.\n");
            else p+=(wording==0?"The chapter contains "+num(total)+" pages; the group read "+num(done)+" pages for the first time and revisited "+num(review)+" of those.\n":wording==1?"The length is "+num(total)+" pages, initial reading covered "+num(done)+" pages, and "+num(review)+" previously read pages were revisited.\n":"The assignment comprises "+num(total)+" pages; "+num(done)+" different pages have been read, and an additional "+num(review)+" of those were reviewed again.\n");
        }
        p+=uk?"Знайдіть сумарний непрочитаний залишок і кількість повторно прочитаних сторінок, не зараховуючи повторення як нове читання.\n":"Find the total number of unread pages remaining and the total number of revised pages, without counting rereading as initial reading.\n";
    }
    p+=format(l,style,uk);
    if(a<0||b<0)throw std::runtime_error("generated negative outcome");
    return {p,a,b};
}
int main(int argc,char** argv){
    int en=12288,uk=1024;
    if(argc==3){en=std::stoi(argv[1]);uk=std::stoi(argv[2]);}
    else if(argc!=1){std::cerr<<"usage: generate [EN_PER_FAMILY UK_PER_FAMILY]\n";return 2;}
    if(en<1||uk<1||en>20000||uk>20000)return 2;
    for(int lang=0;lang<2;++lang)for(int f=0;f<6;++f)for(int k=0;k<(lang?uk:en);++k){
        bool u=lang!=0;
        const S id="hope-long-ordinary-20270101-r2-"+S(u?"uk":"en")+"-"+num(f)+"-"+num(k);
        Rng r{0x5d8a17c3e4b09f62ULL ^ (std::uint64_t(lang)<<56) ^ (std::uint64_t(f)<<48) ^ std::uint64_t(k)};
        const int n=r.between(3,7),prose=r.between(0,2),style=r.between(0,15);
        auto z=make(f,u,r,n,prose,style);
        auto out=answer(labels(f,u),z.first,z.second,style,u);
        std::cout<<"{\"id\":"<<json(id)<<",\"group_id\":"<<json(id+"-world")<<",\"language\":"<<json(u?"uk":"en")
                 <<",\"topic\":"<<json(f==4?"ordinary-long-language-logic":"ordinary-long-math-control")
                 <<",\"prompt\":"<<json(z.prompt)<<",\"response\":"<<json(out)<<"}\n";
    }
}


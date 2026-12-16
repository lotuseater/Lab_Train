"use strict";
function generate(){
const rows=[];
const F=[
{family:"range",sig:"int f(int x, int lo, int hi)", body:["return lo <= x && x <= hi;","return lo < x && x < hi;"],spec:["Return 1 exactly when x belongs to [lo, hi), otherwise 0. Assume -1000 <= x, lo, hi <= 1000 and lo < hi.","Поверніть 1 тоді й лише тоді, коли x належить [lo, hi), інакше 0. Вважайте, що -1000 <= x, lo, hi <= 1000 та lo < hi."],fix:"return lo <= x && x < hi;",cases:g=>{let lo=3*g-39,hi=lo+2+g%9;return [[lo,lo,hi],[hi,lo,hi]]},answer:([x,l,h],v)=>[+(v?l<x&&x<h:l<=x&&x<=h),+(l<=x&&x<h)]},
{family:"clamp",sig:"int f(int x, int lo, int hi)",body:["return std::max(x, lo);","return std::min(x, hi);"],spec:["Clamp x to the inclusive interval [lo, hi]. Assume -1000 <= x, lo, hi <= 1000 and lo < hi.","Обмежте x замкненим інтервалом [lo, hi]. Вважайте, що -1000 <= x, lo, hi <= 1000 та lo < hi."],fix:"return std::min(hi, std::max(lo, x));",cases:g=>{let l=5*g-50,h=l+1+g%11;return [[l-1-g%5,l,h],[h+1+g%7,l,h]]},answer:([x,l,h],v)=>[v?Math.min(x,h):Math.max(x,l),Math.max(l,Math.min(x,h))]},
{family:"slice-sum",sig:"int f(const std::vector<int>& a, int lo, int hi)",body:["int s=0; for(int i=lo+1;i<hi;++i) s+=a[i]; return s;","int s=0; for(int i=lo;i<=hi;++i) s+=a[i]; return s;"],spec:["Sum the elements with indices lo <= i < hi (zero-based). Assume a has 6 elements, each in [-100,100], and 0 <= lo < hi < 6.","Підсумуйте елементи з індексами lo <= i < hi (нумерація з нуля). Вважайте, що a містить 6 елементів з [-100,100] та 0 <= lo < hi < 6."],fix:"int s=0; for(int i=lo;i<hi;++i) s+=a[i]; return s;",cases:g=>{let l=g%2,h=l+2+g%3;let a=Array.from({length:6},(_,i)=>(g*7+i*11)%31-15),b=a.slice();a[l]=0;a[h]=g+1;b[l]=-g-1;b[h]=0;return [[a,l,h],[b,l,h]]},answer:([a,l,h],v)=>[(v?a.slice(l,h+1):a.slice(l+1,h)).reduce((s,x)=>s+x,0),a.slice(l,h).reduce((s,x)=>s+x,0)]},
{family:"equal-count",sig:"int f(const std::vector<int>& a, int t)",body:["int n=0; for(int x:a) if(x<=t) ++n; return n;","int n=0; for(int x:a) if(x>=t) ++n; return n;"],spec:["Count the elements equal to t. Assume at most 100 elements, all integers in [-1000,1000].","Порахуйте елементи, що дорівнюють t. Вважайте, що є не більше 100 елементів, усі цілі числа з [-1000,1000]."],fix:"int n=0; for(int x:a) if(x==t) ++n; return n;",cases:g=>{let t=g-11,k=1+g%4;let a=Array.from({length:6},(_,i)=>i<k?t:t-1-(i+g)%7),b=Array.from({length:6},(_,i)=>i>=6-k?t:t+1+(i+g)%5);return [[a,t],[b,t]]},answer:([a,t],v)=>[a.filter(x=>v?x>=t:x<=t).length,a.filter(x=>x===t).length]},
{family:"nearest-quotient",sig:"int f(int x, int d)",body:["return x/d;","return (x+d-1)/d;"],spec:["Return x/d rounded to the nearest integer, with exact halves rounded up. Assume 0 <= x <= 1000 and 2 <= d <= 20.","Поверніть x/d, округлене до найближчого цілого, причому точну половину округлюйте вгору. Вважайте, що 0 <= x <= 1000 та 2 <= d <= 20."],fix:"return (2*x+d)/(2*d);",cases:g=>{let d=4+2*(g%9),q=1+g;return [[q*d+1+g%(d/2-1),d],[q*d+d/2+g%(d/2),d]]},answer:([x,d],v)=>[v?Math.ceil(x/d):Math.floor(x/d),Math.floor((2*x+d)/(2*d))]}
];
const callArg=x=>Array.isArray(x)?"std::vector<int>{"+x.join(", ")+"}":String(x);
for(const f of F) for(let g=0;g<24;g++){
const group="cppcc-1213-"+f.family+"-"+String(g).padStart(2,"0");
const cases=f.cases(g);if(g%2) cases.reverse();
for(let v=0;v<2;v++) for(let c=0;c<2;c++){
const args=cases[c],code=f.sig+" { "+f.body[v]+" }",call="f("+args.map(callArg).join(", ")+")";
const [actual,expected]=f.answer(args,v),match=actual===expected;
for(const lang of ["en","uk"]){
const en=lang==="en",prompt=(en?"C++17. Assume the standard <vector> and <algorithm> headers are included. ":"C++17. Вважайте, що стандартні заголовки <vector> та <algorithm> підключені. ")+f.spec[en?0:1]+"\n"+code+"\n"+(en?"Test call: ":"Тестовий виклик: ")+call+"\n"+(en?"Give the actual return, required return and whether this test matches. Then give a function body that satisfies the full contract; a passing test alone is not proof.":"Укажіть фактичне і потрібне повернені значення та чи збігаються вони в цьому тесті. Потім наведіть тіло функції, яке задовольняє весь контракт; один успішний тест не є доказом.");
const response=en?"Actual: "+actual+". Required: "+expected+". "+(match?"MATCH for this input only.":"MISMATCH; this is a counterexample.")+"\nContract-compliant body: "+f.fix:"Фактичне: "+actual+". Потрібне: "+expected+". "+(match?"ЗБІГ лише для цього вводу.":"НЕЗБІГ; це контрприклад.")+"\nТіло, що відповідає контракту: "+f.fix;
rows.push({schema:"lab.cpp-contract-contrast.v1",id:group+"-v"+v+"-c"+c+"-"+lang,group_id:group,family:f.family,variant:v,case:c,lang,topic:"cpp-software",split:"train_candidate",prompt,answer:{actual,expected,match},response,code,call,args,repair:f.fix,author:"program:cpp-contract-contrast-1213-v1"});
}
}
}
return rows;
}
if(typeof module!=="undefined"){module.exports={generate};if(require.main===module) process.stdout.write(generate().map(r=>JSON.stringify(r)).join("\n")+"\n");}

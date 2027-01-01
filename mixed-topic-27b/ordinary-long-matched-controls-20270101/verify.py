#!/usr/bin/env python3
"""Independent prompt/response verifier. Does not import or execute generator.
Only candidate streams, never held/prior version rows.
"""
import argparse, collections, hashlib, json, re, sys
PAT=re.compile(r"^hope-long-ordinary-20270101-r2-(en|uk)-([0-5])-(\d+)$")
INT=re.compile(r"\d+")
def nums(x):return list(map(int,INT.findall(x)))
EN=[
 ("A storekeeper","Find the usable stock","Stock","Sent"),
 ("A workshop treasurer","Calculate the final available balance","Balance","Refund"),
 ("An editorial team","Determine the finishing time","Finish","Slack"),
 ("A quality inspector","Find the total count of accepted pieces","Accepted","Scrap"),
 ("A committee","Count the people satisfying every condition","Qualified","Score"),
 ("A study group","Find the total number of unread pages","Remaining","Revised")]
UK=[
 ("Комірник","Знайдіть запас","Запас","Видано"),
 ("Касир","Обчисліть остаточний баланс","Залишок","Повернення"),
 ("Редакційна команда","Знайдіть час завершення","Завершення","Резерв"),
 ("Контролер","Обчисліть загальну кількість","Прийнято","Брак"),
 ("Комісія","Порахуйте осіб","Кількість учасників","Сума балів"),
 ("Група учнів","Знайдіть сумарний непрочитаний","Залишилось","Повторено")]
FORM_EN=[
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
 "Write two labelled quantities in separate statements."]
FORM_UK=[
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
 "Подайте дві підписані величини в окремих реченнях."]
UNITS_EN=[("items","items"),("credits","credits"),("minutes","minutes"),("pieces","pieces"),("people","points"),("pages","pages")]
UNITS_UK=[("од.","од."),("кредитів","кредитів"),("хв","хв"),("шт.","шт."),("осіб","балів"),("стор.","стор.")]
def answer_form(style,a,b,first,second,units,uk):
    x,y=str(a),str(b);u,v=units;joining=" і " if uk else " and "
    exact=[
      f"{x}, {y}",f"{x}, {y}.",f"{x}; {y}",f"{x}; {y}.",f"({x}, {y})",f"{x} {y}",f"{x}\n{y}",
      x+joining+y,x+joining+y+".",f"{x} {u}; {y} {v}.",f"{x} {u}, {y} {v}",x+" "+u+joining+y+" "+v+".",
      f"{first}: {x}; {second}: {y}",f"{first} {x}, {second} {y}",f"{first} = {x}, {second} = {y}",f"{first}: {x}. {second}: {y}."]
    return exact[style]
def require(t,why):
    if not t:raise ValueError(why)
def parse(row):
    require(set(row)=={"id","group_id","language","topic","prompt","response"},"unexpected fields")
    m=PAT.fullmatch(row["id"]);require(m,"unknown id namespace")
    lang,f,index=m.groups();f=int(f);index=int(index)
    require(row["language"]==lang and row["group_id"]==row["id"]+"-world","world or language")
    require(row["topic"]==("ordinary-long-language-logic" if f==4 else "ordinary-long-math-control"),"topic")
    uk=lang=="uk";intro,question,first,second=(UK if uk else EN)[f]
    lines=row["prompt"].splitlines()
    require(6<=len(lines)<=10,"entry count") # intro + 3..7 entries + question + format
    require(lines[0].startswith(intro) and lines[-2].startswith(question),"wrong family or question")
    require(first in lines[-1] and second in lines[-1] and not nums(lines[-2]) and not nums(lines[-1]),"query or output form")
    init=nums(lines[0]); want_init=[1,1,1,0,3,0][f];require(len(init)==want_init,"initial fields")
    entries=[]
    for i,line in enumerate(lines[1:-2],1):
        require(line.startswith(("Запис " if uk else "Entry ")+str(i)+": "),"missing entry or order")
        d=nums(line);require(d[0]==i and len(d)==1+([2,3,2,3,3,3][f]),"fact count")
        entries.append(d[1:])
    # Independent aggregates / constraints, not generator's running state.
    cols=list(zip(*entries))
    if f==0:
        received,sent=map(sum,cols);final=init[0]+received-sent;expected=(final,sent)
        require(all(init[0]+sum(x-y for x,y in entries[:j])>=0 for j in range(1,len(entries)+1)),"stock negative")
    elif f==1:
        spent=sum(q*p for q,p,_ in entries);refund=sum(x[2] for x in entries);expected=(init[0]-spent+refund,refund)
        require(all(init[0]-sum(q*p-r for q,p,r in entries[:j])>=0 for j in range(1,len(entries)+1)),"budget negative")
    elif f==2:
        finish=sum(cols[0])+sum(cols[1]);expected=(finish,init[0]-finish)
    elif f==3:
        require(all(0<=repaired<=reject<=total for total,reject,repaired in entries),"invalid batch")
        scrap=sum(cols[1])-sum(cols[2]);expected=(sum(cols[0])-scrap,scrap)
    elif f==4:
        h,s,d=init
        passing={i for i,(x,y,z) in enumerate(entries) if x>=h}
        passing&={i for i,(x,y,z) in enumerate(entries) if y>=s}
        passing&={i for i,(x,y,z) in enumerate(entries) if z<=d}
        require(0<len(passing)<len(entries),"logic coverage")
        expected=(len(passing),sum(entries[i][1] for i in passing))
    else:
        require(all(0<=r<=done<=total for total,done,r in entries),"invalid pages")
        expected=(sum(cols[0])-sum(cols[1]),sum(cols[2]))
    require(all(x>=0 for x in expected),"negative result")
    forms=FORM_UK if uk else FORM_EN
    matched=[i for i,text in enumerate(forms) if lines[-1].startswith(text+" ")]
    require(len(matched)==1,"ambiguous or missing response form")
    style=matched[0];answer=row["response"]
    require(tuple(nums(answer))==expected,"incorrect numerical pair")
    require(answer==answer_form(style,*expected,first,second,(UNITS_UK if uk else UNITS_EN)[f],uk),"incorrect answer reporting form")
    return lang,f,index,len(entries),expected,style
def main():
    p=argparse.ArgumentParser();p.add_argument("path",nargs="?",default="-");p.add_argument("--en-per-family",type=int,default=12288);p.add_argument("--uk-per-family",type=int,default=1024);a=p.parse_args()
    file=sys.stdin.buffer if a.path=="-" else open(a.path,"rb")
    h=hashlib.sha256();ids=set();worlds=set();prompts=set();counts=collections.Counter();entries=collections.Counter();formats=collections.Counter();chars=collections.defaultdict(list);answers=collections.Counter()
    for line in file:
        h.update(line);row=json.loads(line);lang,f,k,n,gold,style=parse(row)
        require(row["id"] not in ids and row["group_id"] not in worlds,"duplicate id/world")
        psha=hashlib.sha256(row["prompt"].encode()).hexdigest();require(psha not in prompts,"duplicate prompt")
        ids.add(row["id"]);worlds.add(row["group_id"]);prompts.add(psha)
        counts[lang,f]+=1;entries[lang,n]+=1;formats[lang,style]+=1;chars[lang].append(len(row["prompt"]));answers[lang,len(row["response"])]+=1
    for lang,want in (("en",a.en_per_family),("uk",a.uk_per_family)):
        for f in range(6):
            require(counts[lang,f]==want,"incorrect family count")
            require(all(f"hope-long-ordinary-20270101-r2-{lang}-{f}-{k}" in ids for k in range(want)),"id range gap")
    result={"schema":"ordinary-control-candidates.audit.v1","rows":len(ids),"unique_worlds":len(worlds),"unique_prompts":len(prompts),"independent_exact":len(ids),
            "stream_sha256":h.hexdigest(),"family_counts":{str(k):v for k,v in sorted(counts.items())},"entry_counts":{str(k):v for k,v in sorted(entries.items())},"answer_format_counts":{str(k):v for k,v in sorted(formats.items())},
            "prompt_character_min_max_mean":{lang:[min(x),max(x),sum(x)/len(x)] for lang,x in chars.items()},"native_matching":"not measured; no tokenizer estimate accepted"}
    print(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2))
if __name__=="__main__":main()


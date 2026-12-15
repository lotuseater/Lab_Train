"""Deterministic bilingual exercises. All evidence, observations and tools are local fixtures."""
from itertools import combinations,permutations
from fractions import Fraction as F
from random import Random
from math import ceil
import json

NAMES='Aster Atlas Birch Cedar Coral Echo Finch Grove Hazel Indigo Iris Juniper Kite Linden Maple North Olive Pine Reed Sage Terra Vale Willow Zephyr'.split()
CITIES='Львів Вінниця Полтава Черкаси Одеса Дніпро Харків Київ Луцьк Тернопіль Ужгород Житомир Чернігів Рівне Суми Кропивницький Запоріжжя Миколаїв'.split()
PEOPLE='Іра Ніна Лада Віра Софія Леся Інна Олена Марта Ліна'.split()
EN_PEOPLE='Amy Noah Maya Elena Lin Drew Terry Dana Kai Luis Ada Robin Dawn'.split()
# EN noun plural, UK genitive plural, caption (nominative plural), EN venue, UK venue.
ITEMS=[
('books','книжок','книжки','library','бібліотека'),
('postcards','листівок','листівки','museum','музей'),
('bicycles','велосипедів','велосипеди','rental desk','прокат'),
('seedlings','саджанців','саджанці','nursery','розсадник'),
('laptops','ноутбуків','ноутбуки','school','школа'),
('tickets','квитків','квитки','theatre','театр'),
('prints','відбитків','відбитки','photo studio','фотостудія'),
('boxes','коробок','коробки','warehouse','склад'),
('chairs','стільців','стільці','café','кав’ярня'),
('parcels','посилок','посилки','post office','пошта'),
('posters','плакатів','плакати','gallery','галерея'),
('lamps','ламп','лампи','workshop','майстерня'),
('maps','мап','мапи','tourist office','туристичний центр'),
('notebooks','зошитів','зошити','bookshop','книгарня'),
('photographs','фотографій','фотографії','archive','архів'),
('games','ігор','ігри','club','клуб'),
]
def dump(o):
    return json.dumps(o,ensure_ascii=False,separators=(',',':'))
def clock(t):
    return f'{t//60:02}:{t%60:02}'
def names(r,uk):
    return r.sample(CITIES if uk else NAMES,4)
def pack(topic,k,i,uk):
    # One independently sampled case per group. No parallel translation or shared target.
    return f'skills-v2/{topic}/{k:02}/{i:03}/'+('uk' if uk else 'en')
def make(topic,k,i,uk):
    r=Random(pack(topic,k,i,uk))
    def l(en,ua):return ua if uk else en
    def choice(*opts):return r.choice(opts)
    def varied(lines):
        lines=list(lines);r.shuffle(lines)
        return '\n'.join(lines)
    a,b,c,d=names(r,uk)
    x,y,z,w=r.sample(range(11,95),4)
    u,v,t=r.sample(range(2,10),3)
    item,gen,plural,en,ua=choice(*ITEMS)
    n1,n2,n3,n4=r.sample(PEOPLE if uk else EN_PEOPLE,4)
    day=r.randrange(1,23)
    stamp=l(f'{day} May',f'{day} травня')
    def code():return choice(*'ABCDEFGHKLPRSTW')+str(r.randrange(110,998))
    m,n,o,p=r.sample(sorted({code() for _ in range(12)}),4)
    if topic=='recall':
        if k==0:
            recs=list(zip([a,b,c,d],[n1,n2,n3,n4],[m,n,o,p]))
            q=l(f'Branch directory, {stamp}. Columns are branch, contact and reference.',
                f'Довідник філій за {stamp}. Стовпці містять назву філії, контактну особу й код.')
            q+='\n'+varied(' | '.join(row) for row in recs)
            q+='\n'+choice(l(f'Which reference belongs to the branch where {n1} is the contact?',f'Який код має філія, де контактна особа — {n1}?'),
                             l(f'I need the reference for {a}. Copy just the code.',f'Знайди код філії «{a}». Випиши тільки код.'))
            ans=m
        elif k==1:
            old=clock(480+u*15);new=clock(480+v*15);other=clock(480+t*15)
            q=l(f'{stamp} • {en} schedule. The original notice lists {a} at {old} and {b} at {other}. A correction moves {a} to {new}. The rest stands.',
                f'Розклад на {stamp}. Спершу подію «{a}» призначили на {old}, а «{b}» — на {other}. За уточненням «{a}» тепер починається о {new}. Решта без змін.')
            if r.randrange(2):
                q+=' '+l(f'What time should I put on the updated invitation for {a}?',f'Який час указати в оновленому запрошенні на «{a}»?')
                ans=new
            else:
                q+=' '+l(f'When does {b} start according to the corrected schedule?',f'Коли за уточненим розкладом починається «{b}»?')
                ans=other
        elif k==2:
            seq=r.sample(CITIES if uk else NAMES,7)
            j=r.randint(1,5)
            q=l('The handover followed this route, in order. ','Передача відбувалася в такій послідовності. ')+' → '.join(seq)+'. '
            if r.randrange(2):
                q+=l(f'Where was the parcel immediately before {seq[j]}?',f'Який пункт стоїть безпосередньо перед «{seq[j]}»?')
                ans=seq[j-1]
            else:
                q+=l(f'Name the stop between {seq[j-1]} and {seq[j+1]}.',f'Назви пункт між «{seq[j-1]}» і «{seq[j+1]}».')
                ans=seq[j]
        elif k==3:
            q=l(f'At the {en}, {n1} filed request {m} for {item}. {n2} handles {o}. {n3} took over {m} this morning. {n1} still handles {p}.',
                f'Реєстр заявок, {ua}. Заявку {m} спочатку вела {n1}. За {o} відповідає {n2}. Відсьогодні {m} веде {n3}. За {p} досі відповідає {n1}.')
            key,ans=choice((m,n3),(o,n2),(p,n1))
            q+=' '+l(f'Who is responsible for {key} now?',f'Хто зараз відповідає за {key}?')
        elif k==4:
            q=l(f'Desk notes for {stamp}. The standard limit is {x} {item} per branch. Exceptions are {a} ({y}) and {c} ({z}).',
                f'Нотатки за {stamp}. Стандартний ліміт для філії — {x} од. Винятки для філій «{a}» і «{c}» — відповідно {y} і {z}.')
            key,val=choice((a,y),(b,x),(c,z))
            q+=' '+l(f'What limit applies to {key}? Give the number.',f'Який ліміт у філії «{key}»? Вкажи число.')
            ans=str(val)
        elif k==5:
            q=l('Read this index of archive boxes. Each line gives a collection, shelf and box number.',
                'Прочитай опис архіву. У кожному рядку вказано назву фонду, полицю та номер коробки.')
            q+='\n'+varied(f'{j} / {h} / {i}' for j,h,i in [(a,m,x),(a,n,y),(b,m,z),(b,o,w)])
            q+='\n'+l(f'Which box is on shelf {m} in collection {b}?',f'Який номер коробки на полиці {m} у фонді «{b}»?')
            ans=str(z)
        elif k==6:
            q=l(f'Meeting notes. {n1} proposed naming the project “{a}”. {n2} suggested “{b}”. The team adopted “{c}” and reserved “{d}” for a future project.',
                f'Протокол. {n1} запропонувала назву «{a}», а {n2} — «{b}». Команда затвердила назву «{c}». Назву «{d}» залишили для наступного проєкту.')
            ask,ans=choice((l('Which name was approved?', 'Яку назву затвердили?'),c),
                (l(f'Which name did {n2} suggest?',f'Яку назву запропонувала {n2}?'),b),
                (l('Which name is reserved for later?', 'Яку назву відклали на майбутнє?'),d))
            q+=' '+ask
        else:
            q=l(f'Catalogue change log. The code for {a} changed from {m} to {n} on {stamp}. The entry for {b} still uses {o}.',
                f'Журнал змін каталогу. Для запису «{a}» код {m} замінили на {n}. Дата зміни — {stamp}. Запис «{b}» досі має код {o}.')
            ask,ans=choice((l('What was the old code for the changed entry?', 'Який код мав змінений запис до оновлення?'),m),
                    (l('Give the replacement code.', 'Назви новий код.'),n),
                    (l('Which code stayed the same?', 'Який код залишився без змін?'),o))
            q+=' '+ask
    elif topic=='analysis':
        if k==0:
            # Correct denominator can reverse raw-count ranking.
            base=r.randint(2,12);j=r.randint(1,7)
            c1=base*j;c2=(base+1)*j;nA=10*base;nB=15*(base+1)
            higher=a
            if r.randrange(2):a,b,c1,c2,nA,nB=b,a,c2,c1,nB,nA
            q=l(f'Quality log for {item}. {a} found {c1} defects among {nA} units. {b} found {c2} among {nB}. Which site had the higher defect rate? Show why.',
                f'Перевірка якості. У філії «{a}» брак виявили у {c1} з {nA} од., у «{b}» — у {c2} з {nB}. Де частка браку більша? Покажи розрахунок.')
            ans=f'{higher}. {c1}/{nA} = {F(c1,nA)} '+('>' if higher==a else '<')+f' {F(c2,nB)} = {c2}/{nB}.'
        elif k==1:
            step=r.randint(2,12)
            nums=[x+step*j for j in range(6)];pos=r.randrange(1,5)
            actual=nums[pos];nums[pos]+=choice(1,-1)
            q=l(f'A counter should increase by {step} each time. One interior reading was copied incorrectly. Correct it.',
                f'Лічильник щоразу збільшується на {step}. Одне проміжне значення переписали з помилкою. Виправ його.')+' '+', '.join(map(str,nums))+'.'
            ans=f'{nums[pos]} → {actual}. {nums[pos-1]} + {step} = {actual} = {nums[pos+1]} − {step}.'
        elif k==2:
            total=x+y;avg=F(x*u+y*v,total)
            q=l(f'Two batches contain {x} and {y} {item}. Their mean processing times are {u} and {v} minutes per item, respectively. What is the exact overall mean?',
                f'Розміри двох партій — {x} та {y} од. Середній час обробки однієї одиниці — {u} та {v} хв відповідно. Обчисли точне середнє для обох партій разом.')
            ans=f'({x} × {u} + {y} × {v}) / ({x} + {y}) = {avg} '+l('min.','хв.')
        elif k==3:
            both=min(x,y)//2
            q=l(f'{x} people attended session {a} and {y} attended {b}. Exactly {both} attended both sessions. How many attended just one?',
                f'Кількість учасників зустрічі «{a}» — {x}, а зустрічі «{b}» — {y}. Кількість тих, хто відвідав обидві зустрічі, — {both}. Скільки відвідало лише одну?')
            ans=f'({x} − {both}) + ({y} − {both}) = {x+y-2*both}.'
        elif k==4:
            eligible=[]
            limit=choice(x,y,z,w)
            rows=[]
            for j,(site,amount) in enumerate(zip([a,b,c,d],[x,y,z,w])):
                approved=bool(r.randrange(2))
                if approved and amount<=limit:eligible.append(site)
                rows.append(f'{site} | {amount} | '+(l('yes','так') if approved else l('no','ні')))
            q=l(f'Select every approved order with at most {limit} {item}. Columns are site, units, approved. Keep the given order.',
                f'Вибери всі схвалені замовлення обсягом до {limit} од. включно. Стовпці містять філію, обсяг і позначку про схвалення. Збережи порядок.')+'\n'+'\n'.join(rows)
            ans=', '.join(eligible) or l('None qualify.','Жодне не підходить.')
        elif k==5:
            q=l(f'The {en} reported {x} requests per week before a redesign and {y} after. A new advertising campaign began on the same day. Does this establish the effect of the redesign?',
                f'Кількість запитів на тиждень до зміни дизайну — {x}, після — {y}. Того самого дня розпочалася рекламна кампанія. Чи можна встановити вплив дизайну за цими даними?')
            ans=l(f'No. The change was {y-x:+d} requests per week. The campaign also changed, so the figures cannot isolate the redesign’s effect.',
                  f'Ні. Зміна тижневої кількості запитів становить {y-x:+d}. Одночасний запуск реклами не дає відокремити вплив дизайну.')
        elif k==6:
            u*=choice(1,-1)
            q=l(f'{a} processed {x} {item}, {b} processed {y}, and {c} processed {z}. Someone reports a total of {x+y+z+u}. How far off is it?',
                f'У звіті за філіями наведено такі обсяги обробки замовлень. «{a}» — {x}, «{b}» — {y}, «{c}» — {z}. У підсумку вказано {x+y+z+u}. Яка похибка?')
            ans=(l(f'Overstated by {u}. ',f'Завищено на {u}. ') if u>0 else l(f'Understated by {-u}. ',f'Занижено на {-u}. '))+f'{x} + {y} + {z} = {x+y+z}.'
        else:
            threshold=r.randint(30,85)
            lower=10*threshold;observed=lower+choice(-2,-1,0,1,2)
            q=l(f'A team meets its target if at least {threshold}% of 1,000 requests are resolved. {observed} are resolved. Has it met the target?',
                f'Мета команди — виконати щонайменше {threshold}% із 1000 запитів. Виконано {observed}. Чи досягнуто мети?')
            ans=(l('Yes. ','Так. ') if observed>=lower else l('No. ','Ні. '))+l(f'The cutoff is {lower}.',f'Потрібно щонайменше {lower}.')
    elif topic=='planning':
        start=r.randrange(16,26)*30
        if k==0:
            durations=[5*j for j in (u,v,t)]
            i1,i2,i3=durations
            q=l(f'At {clock(start)} jobs {m} and {n} can start in parallel. They take {i1} and {i2} minutes. Job {o} takes {i3} minutes and needs both results. What is the earliest finish?',
                f'О {clock(start)} можна одночасно почати роботи {m} і {n}. Їхня тривалість — {i1} і {i2} хв відповідно. Після виконання обох робіт потрібно ще {i3} хв на {o}. Коли найраніше закінчимо?')
            mid=start+max(i1,i2)
            ans=f'{o} — {clock(mid)}–{clock(mid+i3)}. '+l(f'Wait {max(i1,i2)} minutes for both jobs.',f'На перші дві роботи разом потрібно {max(i1,i2)} хв.')
        elif k==1:
            q=l(f'Pack {x} {item} in containers holding at most {u} each. Use as few containers as possible and fill each before opening another. Give the count and last load.',
                f'Розклади товар у контейнери місткістю {u} од. Загальна кількість — {x}. Заповнюй кожен контейнер перед тим, як узяти наступний. Скільки їх знадобиться і скільки одиниць буде в останньому?')
            count=ceil(x/u);last=x-(count-1)*u
            ans=l(f'Containers needed — {count}. Last load — {last}.',f'Кількість контейнерів — {count}. В останньому — {last}.')
        elif k==2:
            end=start+180
            q=l(f'The event starts at {clock(end)}. Travel takes {x} minutes, setup takes {y} minutes after arrival, and you need {u} spare minutes after setup. When must you leave at the latest?',
                f'Подія почнеться о {clock(end)}. Дорога триватиме {x} хв, підготовка після прибуття — {y} хв. Після підготовки залиш {u} хв запасу. Коли найпізніше можна вирушити?')
            ans=f'{clock(end-x-y-u)}. '+l(f'Allow {x+y+u} minutes.',f'Заклади {x+y+u} хв.')
        elif k==3:
            duration=5*u;pause=5*v
            q=l(f'At {clock(start)} room {m} is free for {duration-1} minutes, then reserved for {pause} minutes, then free all afternoon. Schedule the earliest uninterrupted {duration}-minute interview.',
                f'З {clock(start)} зал {m} вільний протягом {duration-1} хв, потім зайнятий на {pause} хв, а далі вільний до вечора. Вибери найраніший час для співбесіди без перерв тривалістю {duration} хв.')
            begin=start+duration-1+pause
            ans=f'{m} — {clock(begin)}–{clock(begin+duration)}.'
        elif k==4:
            jobs=[m,n,o,p]
            q=l('Give a valid order for four tasks. ','Укажи допустимий порядок виконання чотирьох завдань. ')
            edges=list(zip(jobs,jobs[1:]))
            q+='\n'+varied(l(f'{x1} must finish before {y1}.',f'{x1} потрібно завершити до початку {y1}.') for x1,y1 in edges)
            valid=[s for s in permutations(jobs) if all(s.index(j)<s.index(h) for j,h in edges)]
            assert len(valid)==1
            ans=' → '.join(valid[0])
        elif k==5:
            v1=x+u*t;v2=y+v*t
            q=l(f'Choose the cheaper service for {t} days. {a} charges {x} up front plus {u} per day. {b} charges {y} up front plus {v} per day. Compare totals.',
                f'Вибери дешевший сервіс. Кількість днів користування — {t}. «{a}» бере {x} грн разово і {u} грн за день, «{b}» — {y} грн разово і {v} грн за день. Порівняй витрати.')
            ans=f'{a} — {v1}, {b} — {v2}. '+(a if v1<v2 else b if v2<v1 else l('Tie.','Однаково.'))
        elif k==6:
            q=l(f'The {en} needs {x+y} {item} by Friday. It has {x} and can get packs of {u} only. Order the minimum and report the surplus.',
                f'До п’ятниці потрібно {x+y} од. товару. У наявності {x}, а замовляти можна лише пачками по {u}. Скільки пачок замовити і який буде надлишок?')
            qty=ceil(y/u)
            ans=l(f'Order {qty} packs. Surplus — {qty*u-y}.',f'Кількість пачок — {qty}. Надлишок — {qty*u-y}.')
        else:
            h,j=sorted([5*u,5*v])
            q=l(f'Room {m} is available {clock(start)}–{clock(start+90)}. {n1} can attend {clock(start+h)}–{clock(start+100)} and {n2} can attend {clock(start+j)}–{clock(start+75)}. Find their longest joint slot in that room.',
                f'Зал {m} вільний з {clock(start)} до {clock(start+90)}. {n1} може прийти з {clock(start+h)} до {clock(start+100)}, {n2} — з {clock(start+j)} до {clock(start+75)}. Знайди найдовший спільний проміжок у цьому залі.')
            ans=f'{clock(start+j)}–{clock(start+75)}, {75-j} '+l('min.','хв.')
    elif topic=='tool-use':
        # Local mock contracts. No calls or real credentials.
        if k<=3:
            if k==0:
                tool='catalogue';fields={'collection':a,'ref':m}
                desc=l(f'Look up {m} in collection {a}. Ignore the archived code {n}.',f'Знайди запис {m} у фонді «{a}». Архівний код {n} ігноруй.')
            elif k==1:
                tool='convert';fields={'value':x,'from':'cm','to':'mm'}
                desc=l(f'Convert {x} cm to millimetres for order {m}.',f'Для замовлення {m} переведи {x} см у міліметри.')
            elif k==2:
                tool='rooms';fields={'room':m,'minutes':5*u,'after':clock(540+v*5)}
                desc=l(f'Find a {5*u}-minute slot for {m} after {fields["after"]}.',f'Знайди вільний час у залі {m} після {fields["after"]}. Тривалість — {5*u} хв.')
            else:
                tool='list_items';fields={'site':a,'limit':u,'available':True}
                desc=l(f'Show up to {u} available entries at {a}. Exclude unavailable items.',f'Для філії «{a}» покажи до {u} доступних записів. Недоступні пропусти.')
            schema=','.join(key+':'+{str:'string',int:'integer',bool:'boolean'}[type(val)] for key,val in fields.items())
            q=l('Mock tool','Умовний інструмент')+f' {tool}({schema}). '+desc+' '+l('Return only the JSON arguments, without a wrapper.','Поверни лише аргументи у форматі JSON без обгортки.')
            if k==1:q+=' '+l('Use cm and mm.','Використай cm і mm.')
            ans=dump(fields)
            assert json.loads(ans)==fields
        elif k==4:
            data=[{'ref':h,'cost':v1,'open':ok} for h,v1,ok in [(m,x,True),(n,y,True),(o,z,False),(p,w,True)]]
            r.shuffle(data)
            q=l('A local search returned these offers. Give only the reference of the cheapest open offer.','Локальний пошук повернув пропозиції. Випиши лише код найдешевшої відкритої пропозиції.')+'\n'+dump(data)
            ans=min((h for h in data if h['open']),key=lambda h:h['cost'])['ref']
        elif k==5:
            q=l(f'Mock tool reserve(room, start, duration_minutes) needs all three arguments. I want room {m} at {clock(600+v*10)}. Ask only for the missing detail.',
                f'Умовна функція reserve(room, start, duration_minutes) потребує трьох аргументів. Мені потрібен зал {m} о {clock(600+v*10)}. Уточни тільки те, чого бракує.')
            ans=choice(l('How many minutes should I reserve it for?','На скільки хвилин потрібен зал?'), l(f'How many minutes do you need room {m} for?',f'На скільки хвилин забронювати зал {m}?'), l('What duration in minutes should I use?','Яка тривалість бронювання у хвилинах?'))
        elif k==6:
            first=[m,n];second=[n,o,p]
            r.shuffle(first);r.shuffle(second)
            q=l('Combine these two mock result pages. Keep references in first-seen order and remove duplicates. Return a JSON array.',
                'Об’єднай дві сторінки результатів. Вилучи дублікати та збережи порядок першої появи кодів. Поверни масив JSON.')+'\n'+dump(first)+'\n'+dump(second)
            ans=dump(list(dict.fromkeys(first+second)))
        else:
            doc={'ref':m,'stats':{'planned':x,'actual':y},'previous':{'actual':z}}
            path=choice('stats.actual','previous.actual','stats.planned')
            q=l('From this mock response, extract the number at ','З цієї умовної відповіді випиши число за шляхом ')+path+'.\n'+dump(doc)
            section,field=path.split('.');ans=str(doc[section][field])
    elif topic=='english-evidence':
        assert not uk
        if k==0:
            q=f'The {a} {en} said on {stamp} that it intends to add {x} {item} by June. An editor writes “The {en} has added {x} {item}.” Does the notice support that wording?'
            ans=f'No. The notice announces a plan to add {x} {item}. It gives no completion report.'
        elif k==1:
            key=choice(m,n)
            q=f'Use only this register. Delivery {m} contains {x} {item} and reached {a}. Delivery {n} went to {b} with its quantity left blank. How many {item} were in {key}?'
            ans=f'{x}.' if key==m else f'The register gives no quantity for {n}.'
        elif k==2:
            q=f'An unsigned note says {x} people attended {a}. The same day’s signed attendance register records {y}. Our policy gives signed registers priority. Which count should we publish, and what conflict should we flag?'
            ans=f'Publish {y} from the signed register. Flag the unsigned count of {x} for reconciliation.'
        elif k==3:
            proposed=choice(x,y)
            q=f'Fact-check the headline “{a} received {proposed} {item}” against the receipt dated {stamp}. It records {x} {item} for {a} and {y} for {b}. Give a verdict and cite the relevant line in your own words.'
            ans=('Supported.' if proposed==x else 'Incorrect.')+f' The receipt assigns {x} {item} to {a}.'
        elif k==4:
            q=f'Of {x+y} visitors at {a}, {x} volunteered for a survey. All volunteers liked the exhibit. Can I report that every visitor liked it?'
            ans=f'No. Only the {x} volunteers reported their views. The other {y} visitors’ opinions are unknown.'
        elif k==5:
            x=min(x,100-u)
            q=f'At the {a} {en}, weekly use rose from {x}% to {x+u}%. A draft says it rose by {u}%. Check the units and give a precise replacement.'
            ans=f'Use rose by {u} percentage points, from {x}% to {x+u}%.'
        elif k==6:
            k1,k2=sorted([x,y])
            q=f'The {a} {en} lists between {k1} and {k2} {item} in storage, inclusive. Could a total of {z} fit this statement? Is it confirmed?'
            ans=(f'It is possible because {k1} ≤ {z} ≤ {k2}. The exact count is unconfirmed.' if k1<=z<=k2 else
                 f'No. {z} is outside the stated range of {k1} to {k2}.')
        else:
            q=f'On {stamp}, {n1} told the {a} {en} that {n2} expected {x} {item} to arrive. A summary calls this a direct quote from {n2}. What can the source actually establish?'
            ans=f'{n1} reported that {n2} expected {x} {item}. The account gives no direct quotation from {n2}.'
    elif topic=='logic':
        if k==0:
            # Arithmetic progression invariant for all n >= 0.
            q=l(f'Prove by induction that aₙ = {x} + {u}n when a₀ = {x} and aₙ₊₁ = aₙ + {u}.',
                f'Доведи індукцією, що aₙ = {x} + {u}n, якщо a₀ = {x} та aₙ₊₁ = aₙ + {u}.')
            ans=l('Base','База')+f' n = 0: {x} + {u}·0 = {x}. '+l('Step','Крок')+f': aₙ₊₁ = aₙ + {u} = {x} + {u}n + {u} = {x} + {u}(n + 1).'
            assert all(x+u*j+u==x+u*(j+1) for j in range(30))
        elif k==1:
            q=l(f'For integer n ≥ 0 prove by induction that {x+1}ⁿ − 1 is divisible by {x}.',
                f'Доведи індукцією, що для цілого n ≥ 0 число {x+1}ⁿ − 1 ділиться на {x}.')
            ans=f'n = 0: {x+1}⁰ − 1 = 0. '+l('Assume','Нехай')+f' {x+1}ⁿ − 1 = {x}k, k ∈ ℤ. '+l('Then','Тоді')+f' {x+1}ⁿ⁺¹ − 1 = {x+1}({x+1}ⁿ − 1) + {x} = {x}({x+1}k + 1).'
            assert all(pow(x+1,j,x)==1 for j in range(20))
        elif k==2:
            facts=[m,f'{m} → {n}',f'{n} → {o}',f'{p} → {o}']
            r.shuffle(facts)
            q=l(f'Derive {o} by modus ponens. Cite line numbers.',f'Виведи {o} за правилом modus ponens. Вкажи номери рядків.')+'\n'+'\n'.join(f'{i+1}. {v1}' for i,v1 in enumerate(facts))
            ans=f'5. {n} ({facts.index(m)+1}, {facts.index(f"{m} → {n}")+1}).\n6. {o} (5, {facts.index(f"{n} → {o}")+1}).'
        elif k==3:
            facts=[f'{m} ∨ {n}',f'¬{m} ∨ {o}',f'¬{n} ∨ {o}']
            q=l(f'Use resolution to derive the unit clause {o}.',f'Методом резолюцій виведи одиничну клаузу {o}.')+' '+' '.join(f'({j}) {s}.' for j,s in enumerate(facts,1))
            ans=f'(4) {n} ∨ {o} [1, 2]. (5) {o} [4, 3].'
        elif k==4:
            q=l(f'Does {m} → {n} together with {n} imply {m}? Give a proof or countermodel.',
                f'Чи випливає {m} із засновків {m} → {n} та {n}? Наведи доведення або контрприклад.')
            ans=l('No. ','Ні. ')+f'{m} = 0, {n} = 1. '+l('Both premises are true and the conclusion is false.','Обидва засновки істинні, а висновок хибний.')
            if r.randrange(2):
                q=l(f'Does {m} → {n} together with {m} imply {n}? Give a proof or countermodel.',
                    f'Чи випливає {n} із засновків {m} → {n} та {m}? Наведи доведення або контрприклад.')
                ans=l('Yes. ','Так. ')+f'{m} → {n}, {m} ⊢ {n} (modus ponens).'
        elif k==5:
            q=l(f'Given {m} → {n}, {n} → {o} and ¬{o}, derive ¬{m} in two steps.',
                f'За умов {m} → {n}, {n} → {o} та ¬{o} виведи ¬{m} за два кроки.')
            ans=f'1. {n} → {o}, ¬{o} ⊢ ¬{n}.\n2. {m} → {n}, ¬{n} ⊢ ¬{m}.'
        elif k==6:
            q=l(f'Start with {m}. Rules are {m} → {n}, {n} ∧ {p} → {o}, {o} → {p}. Which atoms can forward chaining derive, including the initial fact?',
                f'Початковий факт — {m}. Правила — {m} → {n}, {n} ∧ {p} → {o}, {o} → {p}. Які атоми можна отримати прямим виведенням разом із початковим фактом?')
            ans=f'{m}, {n}. '+l(f'The second rule still needs {p}, and deriving {p} would require {o}.',
                f'Для другого правила бракує {p}, а для виведення {p} потрібен {o}.')
        else:
            q=l(f'Prove or refute: for every positive integer n, {x}n + {u} is divisible by {x}. Give the simplest witness if false.',
                f'Доведи або спростуй твердження «Для кожного натурального n ≥ 1 число {x}n + {u} ділиться на {x}». Якщо воно хибне, наведи найменший контрприклад.')
            ans=l('False. ','Хибне. ')+f'n = 1: {x+u} mod {x} = {u} ≠ 0.'
            assert (x+u)%x==u
            if r.randrange(2):
                q=q.replace(f'{x}n + {u}',f'{x}n + {x*u}')
                ans=l('True. ','Істинне. ')+f'{x}n + {x*u} = {x}(n + {u}).'
    else:raise ValueError(topic)
    return q,ans

TOPICS=['recall','analysis','planning','tool-use','english-evidence','logic']
def examples():
    # Each task type contributes 120 distinct prompts. Keep the corpus balanced
    # across types and languages without repeating a row to increase exposure.
    seen=set()
    for topic in TOPICS:
        for k in range(8):
            for uk in ([False] if topic=='english-evidence' else [False,True]):
                count=0
                for i in range(4000):
                    q,ans=make(topic,k,i,uk)
                    if q.casefold() in seen:continue
                    seen.add(q.casefold())
                    yield topic,'uk' if uk else 'en',q,ans,pack(topic,k,i,uk)
                    count+=1
                    if count==(120 if topic=='english-evidence' else 60):break
                else:raise RuntimeError((topic,k,count))

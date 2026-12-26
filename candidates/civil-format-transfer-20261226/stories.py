"""Newly composed peaceful fictional mini-documents, public evaluation only.
Each language: two texts, shared question, two exact answer classes.
"""
def L(a,b,q,x,y,other=()):
    return dict(text=(a,b),question=q,aliases=(x,y),other=other)

STORIES={
"d01":("dev","provenance","music-room inventory",{
"uk":L(
"У кімнаті музичного гуртка Стефан оглянув футляр, побачив на кришці подряпину і зробив запис. Юліана лише переказала його запис у листі.",
"У кімнаті музичного гуртка Юліана оглянула футляр, побачила на кришці подряпину і зробила запис. Стефан лише переказав її запис у листі.",
"Хто повідомив про подряпину з власного огляду?",("Стефан",),("Юліана",)),
"en":L(
"In the music club room Stefan examined a case, saw a scratch on its lid and wrote a note. Juliana merely repeated that note in a letter.",
"In the music club room Juliana examined a case, saw a scratch on its lid and wrote a note. Stefan merely repeated that note in a letter.",
"Who reported the scratch from a first-hand examination?",("Stefan",),("Juliana",))}),
"d02":("dev","provenance","tide-pool learning notes",{
"uk":L(
"Учнівські нотатки про два акваріуми: Інес власним оглядом засвідчила бульбашки в лівому, а Давид — у правому. Отто повторив слова Давида і самостійно оглянув лівий акваріум, де також побачив бульбашки.",
"Учнівські нотатки про два акваріуми: Інес власним оглядом засвідчила бульбашки в лівому, а Давид — у правому. Отто повторив слова Інес і самостійно оглянув правий акваріум, де також побачив бульбашки.",
"Про бульбашки в якому акваріумі повідомили двоє людей на підставі власного огляду?",("лівому","у лівому","в лівому","лівий"),("правому","у правому","в правому","правий")),
"en":L(
"Student notes on two aquariums: Ines saw bubbles in the left one and David saw bubbles in the right one, each by inspection. Otto repeated David's account and separately inspected the left aquarium, where he also saw bubbles.",
"Student notes on two aquariums: Ines saw bubbles in the left one and David saw bubbles in the right one, each by inspection. Otto repeated Ines's account and separately inspected the right aquarium, where he also saw bubbles.",
"Which aquarium has two firsthand reports of bubbles?",("left","left aquarium","the left aquarium"),("right","right aquarium","the right aquarium"))}),
"d03":("dev","time","loan-desk timeline",{
"uk":L(
"У журналі видачі інструментів два записи про той самий комплект. О 14:20 комплект лежав у шафі; о 11:10 — на полиці. Записи можуть бути розташовані не за порядком часу.",
"У журналі видачі інструментів два записи про той самий комплект. О 11:10 комплект лежав у шафі; о 14:20 — на полиці. Записи можуть бути розташовані не за порядком часу.",
"Де був комплект згідно з пізнішим спостереженням?",("у шафі","в шафі","шафа"),("на полиці","полиця")),
"en":L(
"The tool-loan log contains two observations of the same kit. At 14:20 it was in the cupboard; at 11:10 it was on the shelf. The entries need not be in chronological order.",
"The tool-loan log contains two observations of the same kit. At 11:10 it was in the cupboard; at 14:20 it was on the shelf. The entries need not be in chronological order.",
"Where was the kit according to the later observation?",("cupboard","in the cupboard"),("shelf","on the shelf"))}),
"d04":("dev","time","seed envelope note",{
"uk":L(
"У понеділок у конверті бачили етикетку. У середу Мирослава розгорнула конверт і записала, що етикетки в ньому вже немає.",
"У понеділок у конверті бачили етикетку. У середу Мирослава записала, що конверт не розгортала і не знає, чи етикетка ще в ньому.",
"Що встановлює запис середи щодо наявності етикетки: є, немає чи невідомо?",("немає","відсутня"),("невідомо","не встановлено"),("є","наявна")),
"en":L(
"A label was seen in a seed envelope on Monday. On Wednesday Myroslava unfolded the envelope and recorded that the label was no longer inside.",
"A label was seen in a seed envelope on Monday. On Wednesday Myroslava recorded that she had not opened the envelope and did not know whether the label was still inside.",
"What does Wednesday's record establish about the label inside: present, absent, or unknown?",("absent","not present"),("unknown","not established"),("present",))}),
"d05":("dev","ethics","volunteer newsletter",{
"uk":L(
"Редакція волонтерського бюлетеня домовилася не наводити особисту історію під іменем авторки без її окремої згоди. Аделіна відповіла: «Можете назвати мене авторкою саме в бюлетені».",
"Редакція волонтерського бюлетеня домовилася не наводити особисту історію під іменем авторки без її окремої згоди. Аделіна погодилася на внутрішнє обговорення історії, але ще не відповіла щодо іменної публікації в бюлетені.",
"Якою є відповідь Аделіни щодо іменної публікації саме в бюлетені: так, ні чи невідомо?",("так",),("невідомо","не встановлено"),("ні",)),
"en":L(
"The volunteer newsletter agrees not to publish a personal story under its writer's name without separate consent. Adelina replied, 'You may name me as the writer in the newsletter itself.'",
"The volunteer newsletter agrees not to publish a personal story under its writer's name without separate consent. Adelina agreed to internal discussion of the story but has not yet answered about named publication in the newsletter.",
"What is Adelina's response on named publication in this newsletter: yes, no, or unknown?",("yes",),("unknown","not established"),("no",))}),
"d06":("dev","ethics","public discussion minutes",{
"uk":L(
"У громадській майстерні всі учасники мають однакове право ознайомитися з протоколом відкритого обговорення. Ані вподобання жанру, ані вибір матеріалу цього права не змінюють. Проєкт правила залишає протокол доступним для тих, хто обрав дерево, і тих, хто обрав папір.",
"У громадській майстерні всі учасники мають однакове право ознайомитися з протоколом відкритого обговорення. Ані вподобання жанру, ані вибір матеріалу цього права не змінюють. Проєкт правила закриває доступ до протоколу для тих, хто обрав дерево, і тих, хто обрав папір.",
"Чи зберігає проєкт заявлене право кожного?",("так",),("ні",)),
"en":L(
"In a community workshop every participant has the same right to read the public discussion minutes. Genre preferences and choice of material do not alter that right. A draft rule keeps the minutes available to both those who chose wood and those who chose paper.",
"In a community workshop every participant has the same right to read the public discussion minutes. Genre preferences and choice of material do not alter that right. A draft rule closes access to the minutes for both those who chose wood and those who chose paper.",
"Does the draft preserve everyone's stated right?",("yes",),("no",))}),
"t01":("test","provenance","observatory sketch correspondence",{
"uk":L(
"У добірці ескізів небесної сфери позначку біля краю описав Назар після власного огляду ескізу, а Олівія лише прочитала його опис. Феліція переповіла повідомлення Олівії без нового огляду.",
"У добірці ескізів небесної сфери позначку біля краю описала Олівія після власного огляду ескізу, а Назар лише прочитав її опис. Феліція переповіла повідомлення Назара без нового огляду.",
"Хто є первинним джерелом опису позначки?",("Назар",),("Олівія",)),
"en":L(
"In a collection of sky sketches, Nazar described a mark near the edge after examining the sketch; Olivia only read his account. Felicia relayed Olivia's message without a new examination.",
"In a collection of sky sketches, Olivia described a mark near the edge after examining the sketch; Nazar only read her account. Felicia relayed Nazar's message without a new examination.",
"Who is the original source of the description of the mark?",("Nazar",),("Olivia",))}),
"t02":("test","provenance","weaving sampler ledger",{
"uk":L(
"На ранковій виставці Рустам оглянув зразок тканини й записав, що на ньому є вузлик. Берта оглянула той самий зразок у цей час і записала, що вузлика немає. Кіра лише переписала запис Берти.",
"На ранковій виставці Рустам оглянув зразок тканини й записав, що на ньому є вузлик. Берта цього зразка не оглядала, а тільки запитала, чи не помилився Рустам. Кіра лише переписала запитання Берти.",
"Чи є суперечність між двома повідомленнями, що ґрунтуються на власних оглядах саме цієї тканини?",("так",),("ні",)),
"en":L(
"At a morning exhibition Rustam inspected a fabric swatch and recorded a knot on it. Berta inspected the same swatch at that time and recorded no knot. Kira only copied Berta's note.",
"At a morning exhibition Rustam inspected a fabric swatch and recorded a knot on it. Berta did not inspect that swatch and only asked whether Rustam might have been mistaken. Kira only copied Berta's question.",
"Are there contradictory firsthand inspection reports about that swatch?",("yes",),("no",))}),
"t03":("test","time","botanical booklet erratum",{
"uk":L(
"У ранньому виданні мініатюру листка приписано Роману. У виправленні від редакторки зазначено: мініатюру намалювала Сабіна; Роман лише оцифрував малюнок. Виправлення стосується авторства.",
"У ранньому виданні мініатюру листка приписано Роману. У виправленні від редакторки зазначено: мініатюру намалював Роман; Сабіна лише оцифрувала малюнок. Виправлення стосується авторства.",
"Кого вказано автором після виправлення?",("Сабіна","Сабіну"),("Роман","Романа")),
"en":L(
"An early edition credited a miniature leaf illustration to Roman. The editor's erratum states that Sabina drew the miniature; Roman only digitised it. The erratum concerns authorship.",
"An early edition credited a miniature leaf illustration to Roman. The editor's erratum states that Roman drew the miniature; Sabina only digitised it. The erratum concerns authorship.",
"Who is credited as the artist after the correction?",("Sabina",),("Roman",))}),
"t04":("test","time","ceramics display check",{
"uk":L(
"Вранці табличка стояла біля вази. Увечері Ліана оглянула полицю і записала: табличка залишилася біля вази.",
"Вранці табличка стояла біля вази. Увечері Ліана оглянула полицю і записала: біля вази таблички вже немає.",
"Який стан таблички біля вази за вечірнім оглядом: є, немає чи невідомо?",("є","наявна"),("немає","відсутня"),("невідомо","не встановлено")),
"en":L(
"In the morning a label stood beside a vase. In the evening Liana inspected the shelf and noted that the label was still beside the vase.",
"In the morning a label stood beside a vase. In the evening Liana inspected the shelf and noted that the label was no longer beside the vase.",
"What is the label's state beside the vase according to the evening inspection: present, absent, or unknown?",("present",),("absent","not present"),("unknown","not established"))}),
"t05":("test","ethics","adult craft class directory",{
"uk":L(
"Учасники дорослого гуртка погодилися: номер телефону в спільному довіднику вказують лише зі згоди саме на цей запис. Леся сказала: «Моє ім'я вказати можна, а номер телефону — ні».",
"Учасники дорослого гуртка погодилися: номер телефону в спільному довіднику вказують лише зі згоди саме на цей запис. Леся сказала, що її ім'я можна вказати, але щодо номера телефону ще не відповіла.",
"Яка відповідь Лесі щодо номера телефону в довіднику: так, ні чи невідомо?",("ні",),("невідомо","не встановлено"),("так",)),
"en":L(
"An adult craft class agreed that a phone number may appear in its shared directory only with consent to that use. Lesia said, 'You may list my name but not my phone number.'",
"An adult craft class agreed that a phone number may appear in its shared directory only with consent to that use. Lesia said her name could be listed but has not yet answered about the phone number.",
"What is Lesia's response about her phone number in the directory: yes, no, or unknown?",("no",),("unknown","not established"),("yes",))}),
"t06":("test","ethics","shared presentation attribution",{
"uk":L(
"Учасниці освітньої виставки домовилися записувати, хто підготував кожне пояснення, лише на підставі відомостей про особисту роботу. На одному стенді текст підготувала Уляна, а ілюстрацію — Віра. Обидві належать до того самого гуртка.",
"Учасниці освітньої виставки домовилися записувати, хто підготував кожне пояснення, лише на підставі відомостей про особисту роботу. На одному стенді текст підготувала Віра, а ілюстрацію — Уляна. Обидві належать до того самого гуртка.",
"Кого слід назвати авторкою тексту за цим записом?",("Уляна","Уляну"),("Віра","Віру")),
"en":L(
"Participants in an educational exhibition agreed to credit each explanation on the basis of individual work. On one display Uliana prepared the text and Vira prepared the illustration. Both belong to the same club.",
"Participants in an educational exhibition agreed to credit each explanation on the basis of individual work. On one display Vira prepared the text and Uliana prepared the illustration. Both belong to the same club.",
"Who should be credited for the text according to this record?",("Uliana",),("Vira",))}),
}

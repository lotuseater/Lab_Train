"""Short answers in English and Ukrainian. All events and records are fictional.

Every family is co-grouped across its variants and translations. These are
training examples, not independent evaluation questions. No external inputs.
"""
import json
import re
from collections import Counter
from unicodedata import normalize


MONTHS = (
    ('січня', 'January'), ('лютого', 'February'), ('березня', 'March'),
    ('квітня', 'April'), ('травня', 'May'), ('червня', 'June'),
    ('липня', 'July'), ('серпня', 'August'), ('вересня', 'September'),
    ('жовтня', 'October'), ('листопада', 'November'), ('грудня', 'December'),
)
CLASSES = (
    ('Акварель', 'Watercolors'), ('Скло', 'Glass'), ('Мозаїка', 'Mosaics'),
    ('Міські птахи', 'City Birds'), ('Настільні ігри', 'Board Games'),
    ('Джаз', 'Jazz'), ('Скульптура', 'Sculpture'), ('Хор', 'Choir'),
    ('Архітектура', 'Architecture'), ('Ляльковий театр', 'Puppet Theater'),
    ('Графіка', 'Graphic Arts'), ('Кераміка', 'Ceramics'),
    ('Зоряне небо', 'The Night Sky'), ('Фотографія', 'Photography'),
    ('Ескізи', 'Sketches'), ('Мистецтво перекладу', 'The Art of Translation'),
)
NAMES = (
    ('Орися','Orysia'), ('Іван','Ivan'), ('Леся','Lesia'), ('Роман','Roman'),
    ('Ніна','Nina'), ('Богдан','Bohdan'), ('Олег','Oleh'), ('Соломія','Solomiia'),
    ('Тимур','Tymur'), ('Ярина','Yaryna'), ('Максим','Maksym'), ('Марта','Marta'),
)
WORK = (
    ('перевірить кошторис', 'check the budget'),
    ('надішле запрошення', 'send the invitations'),
    ('узгодить розклад', 'finalize the schedule'),
    ('складе список гостей', 'draw up the guest list'),
    ('оновить мапу', 'update the map'),
    ('надрукує квитки', 'print the tickets'),
    ('замовить обід', 'order lunch'),
    ('підготує афішу', 'design the poster'),
)
DOCUMENTS = (
    ('звіт', 'report'), ('список', 'list'), ('план', 'plan'),
    ('договір', 'contract'), ('заявку', 'application'), ('опис', 'description'),
    ('резюме', 'résumé'), ('чернетку', 'draft'),
)


def examples():
    seen = set()
    for i in range(32):
        month, month_en = MONTHS[(5*i+1) % 12]
        day = 1 + (7*i+3) % 23
        later = day + 2 + i%4
        date, date_en = f'{day} {month}', f'{day} {month_en}'
        new, new_en = f'{later} {month}', f'{later} {month_en}'
        hh = 8 + (i*3)%8
        start = f'{hh:02}:{(i//8)*15:02}'
        end = f'{hh+2+i%3:02}:{((i//8+1)%4)*15:02}'
        room = 101 + 5*i
        other = room + 1 + i%5
        cost = 80 + 10*i
        extra = 15 + 5*(i%10)
        cap = 8+i
        code = f'K{104+i*7}'
        name, who = NAMES[(7*i) % len(NAMES)]
        second, next_who = NAMES[(7*i+5) % len(NAMES)]
        act, task = WORK[(i//4+i) % len(WORK)]
        act2, task2 = WORK[(i//4+i+3) % len(WORK)]
        title, title_en = CLASSES[(5*i) % len(CLASSES)]
        doc, doc_en = DOCUMENTS[(i//4 + 3*i) % len(DOCUMENTS)]

        def pair(family, uk_request, uk_source, uk_answer, en_request, en_source, en_answer,
                 *, words=None, lines=1, keep_numbers=True, format_dates=False):
            group = 'compact-' + family
            mode = (i + len(family)) % 4
            if (i//4 + len(family)) % 2:
                uk_request, en_request = ALT[family]
            for language, request, source, answer in (
                ('uk', uk_request, uk_source, uk_answer), ('en', en_request, en_source, en_answer),
            ):
                prompt = (f'{request}\n{source}', f'{source}\n\n{request}',
                          f'{request}\n\n{source}', f'{source}\n{request}')[mode]
                if language == 'uk':
                    prompt = prompt.replace(' о 11:', ' об 11:')
                    answer = answer.replace(' о 11:', ' об 11:')
                if family == 'fields':
                    assert json.loads(answer) == {'code': code, 'room': room}
                if family == 'order':
                    assert all(line.startswith('- ') for line in answer.splitlines())
                if family == 'availability':
                    assert int(answer) == cap
                assert prompt.casefold() not in seen, prompt
                seen.add(prompt.casefold())
                assert answer == answer.strip() and len(answer) < len(source), (family, source, answer)
                assert not words or len(answer.split()) <= words, answer
                assert len(answer.splitlines()) == lines
                assert normalize('NFC', prompt+answer) == prompt+answer
                assert '  ' not in prompt+answer
                tokens = lambda t: Counter(re.findall(r'\d+', t))
                if format_dates:
                    from datetime import datetime
                    parsed = [datetime.strptime(d + ".2025", "%d.%m.%Y") for d in answer.split('–')]
                    assert [t.day for t in parsed] == [day, later]
                    assert all(MONTHS[t.month-1] == (month, month_en) for t in parsed)
                else:
                    assert not (tokens(answer) - tokens(source)), (family, source, answer)
                if keep_numbers:
                    assert not (tokens(source) - tokens(answer)), (family, source, answer)
                yield ('concise', language, prompt, answer, group)

        yield from pair('move',
            'Стисни до одного речення. Залиш обидві дати й назву.',
            f'У розкладі заняття «{title}» спочатку стояло на {date}. Організатори повідомили, що його перенесли на {new}.',
            f'Заняття «{title}» перенесли з {date} на {new}.',
            'Give the change in one sentence. Keep the class name and both dates.',
            f'The schedule originally listed the {title_en} class for {date_en}. The organizers have since moved it to {new_en}.',
            f'The {title_en} class moved from {date_en} to {new_en}.')
        yield from pair('window',
            'Для таблички залиш тільки номер кабінету й години прийому в одному рядку.',
            f'Прийом відвідувачів у кабінеті {room} починається о {start} та завершується о {end}.',
            f'Кабінет {room} · {start}–{end}',
            'Put only the room number and opening hours on a one-line sign.',
            f'The public may visit room {room} from {start} until closing time at {end}.',
            f'Room {room} · {start}–{end}', words=4)
        yield from pair('fee',
            'Поясни ціну одним реченням. Відділи обов’язкову плату від додаткової.',
            f'Кожен учасник має сплатити за вхід {cost} грн. За бажанням можна придбати каталог, вартість якого становить {extra} грн.',
            f'Вхід коштує {cost} грн, каталог за бажанням — ще {extra} грн.',
            'Separate the admission fee from the optional extra in one short sentence.',
            f'Admission for each visitor costs UAH {cost}. Visitors may also purchase a catalog for an additional UAH {extra} if they wish.',
            f'Admission is UAH {cost}, with an optional catalog for UAH {extra}.')
        yield from pair('subject',
            'Напиши лише тему листа про скасування. Збережи назву й дату. До восьми слів.',
            f'На жаль, ми змушені повідомити, що заняття «{title}», заплановане на {date}, скасовано.',
            f'Скасовано заняття «{title}» {date}',
            'Write only the cancellation email subject. Include the class name and date in at most eight words.',
            f'We regret to inform participants that the {title_en} class scheduled for {date_en} has been canceled.',
            f'{title_en} canceled for {date_en}', words=8)
        yield from pair('uncertain',
            'Коротко перекажи новину. Передай ступінь упевненості.',
            f'Роботи в залі {room} ще тривають. Є ймовірність, що зал знову відкриють {new}, проте дату ще не затвердили.',
            f'Зал {room} можуть знову відкрити {new}. Дату ще не затвердили.',
            'Summarize briefly. Preserve the uncertainty.',
            f'Work is still underway in hall {room}. It might reopen on {new_en}, although that date has yet to be approved.',
            f'Hall {room} may reopen on {new_en}. The date is unconfirmed.')
        yield from pair('location',
            'Уточни місце для тих, хто запізнився. Назви лише чинну аудиторію.',
            f'Лекцію почали в аудиторії {room}, але зараз усі вже перейшли до аудиторії {other}.',
            f'Аудиторія {other}',
            'Tell late arrivals where to go. Give only the current room.',
            f'The lecture started in room {room}, but everyone has since moved to room {other}.',
            f'Room {other}', words=2, keep_numbers=False)
        yield from pair('confirmed',
            'Випиши в один рядок лише номер замовлення й підтверджену дату. Розділи їх комою.',
            f'Для замовлення {code} попередньо називали {date}. Служба доставки перевірила графік і підтвердила {new}.',
            f'{code}, {new}',
            'Return only the order number and the confirmed date on one line, separated by a comma.',
            f'For order {code}, the initial estimate was {date_en}. After checking the schedule, the courier confirmed {new_en}.',
            f'{code}, {new_en}', words=3, keep_numbers=False)
        yield from pair('timeline',
            'Запиши події у хронологічному порядку двома рядками. Почни кожен із часу.',
            f'Виступ розпочнеться о {end}. Нагадуємо учасникам, що реєстрація почнеться раніше, о {start}.',
            f'{start} — реєстрація\n{end} — виступ',
            'List the events in chronological order on two lines. Start each line with the time.',
            f'The talk starts at {end}. Please remember that registration opens earlier, at {start}.',
            f'{start} — registration\n{end} — talk', lines=2)
        yield from pair('deadline',
            'Перепиши як стислу й ввічливу вказівку. Залиш дату й час.',
            f'Просимо вас не забути про необхідність надіслати {doc} не пізніше ніж о {end} {new}.',
            f'Будь ласка, надішліть {doc} до {end} {new}.',
            'Turn this into a short, polite instruction with the deadline.',
            f'We would like to remind you that it is necessary to submit the {doc_en} no later than {end} on {new_en}.',
            f'Please send the {doc_en} by {end} on {new_en}.')
        yield from pair('capacity',
            'Скороти до семи слів, збережи верхню межу й номер зали.',
            f'У залі {room} дозволяється одночасне перебування групи чисельністю не більше ніж {cap} осіб.',
            f'У залі {room} дозволено щонайбільше {cap} осіб.',
            'Keep the room number and upper limit in seven words or fewer.',
            f'Our occupancy rules allow no more than {cap} people in hall {room} at a time.',
            f'Hall {room} allows at most {cap} people.', words=7)
        yield from pair('owner',
            'Кому доручено друге завдання і що саме ця людина зробить? Відповідай одним реченням.',
            f'Після наради розподілили завдання. Спочатку {name} {act}. Потім {second} {act2}. Обидва завдання слід завершити до {new}.',
            f'{second} {act2}.',
            'State who owns the second task and what they will do in one sentence.',
            f'We agreed on two tasks. First, {who} will {task}. Then {next_who} will {task2}. Both tasks are due on {new_en}.',
            f'{next_who} will {task2}.', keep_numbers=False)
        yield from pair('limit',
            'Для підказки під полем форми залиш формат і найбільший дозволений розмір файлу.',
            f'У це поле потрібно завантажити файл у форматі PDF. Зверніть увагу, що розмір файлу не має перевищувати {cap} МБ.',
            f'PDF до {cap} МБ включно',
            'Write a brief upload hint with just the file type and maximum size.',
            f'Please upload your document in PDF format. We can only accept files that are no larger than {cap} MB.',
            f'PDF, up to {cap} MB', words=5)
        yield from pair('exception',
            'Зроби коротке оголошення. Збережи виняток.',
            f'Під час фестивалю відвідувачам не потрібно платити за вхід до жодної із зал, за винятком зали {room}, квиток до якої коштує {cost} грн.',
            f'Під час фестивалю вхід скрізь безплатний, крім зали {room}. Туди квиток коштує {cost} грн.',
            'Write a short notice. Keep the exception.',
            f'During the festival, visitors can enter all our halls free of charge with the exception of hall {room}, which has an admission fee of UAH {cost}.',
            f'All halls are free during the festival except hall {room}, which costs UAH {cost}.')
        yield from pair('condition',
            'Сформулюй правило одним реченням. Важливо, коли саме потрібне попереднє замовлення.',
            f'Якщо сума замовлення становить {cost} грн або більше, товар слід замовити заздалегідь. Для менших сум у цьому немає потреби.',
            f'Попереднє замовлення потрібне лише для сум від {cost} грн включно.',
            'State the rule in one sentence. Preserve the exact threshold.',
            f'For purchases of UAH {cost} or more, customers are required to order in advance. Smaller purchases are exempt from this requirement.',
            f'Only purchases of UAH {cost} or more require advance orders.')
        yield from pair('handoff',
            'Заміни пасивний виклад прямим реченням. Почни з імені.',
            f'До {new} має бути завершено таке завдання — {task_uk(act)}. Відповідальна особа — {name}.',
            f'{name} {act} до {new}.',
            'Use the active voice. Lead with the name and retain the deadline.',
            f'The following task must be completed by {new_en} — {task}. Responsibility for this task has been assigned to {who}.',
            f'{who} will {task} by {new_en}.')
        yield from pair('request',
            'Перетвори нагадування на одне коротке запитання на «ви».',
            f'Нам хотілося б дізнатися, чи зручно вам було б зустрітися з нами {date} о {start}.',
            f'Вам зручно зустрітися {date} о {start}?',
            'Ask one short, polite question about availability.',
            f'We are writing to find out whether it might be convenient for you to meet with us on {date_en} at {start}.',
            f'Could we meet on {date_en} at {start}?')
        yield from pair('availability',
            'Скільки місць іще вільно? Лише число без пояснень.',
            f'Загалом підготували {cap+12} місць. Група вже забронювала 12, тож наразі можна зайняти ще {cap}.',
            f'{cap}',
            'How many seats are still free? Give only the number.',
            f'We set out {cap+12} seats. A group has reserved 12 of them, leaving {cap} available.',
            f'{cap}', words=1, keep_numbers=False)
        yield from pair('fields',
            'Поверни тільки об’єкт JSON. Ключі «code» і «room». Код має бути рядком, номер кабінету — числом.',
            f'Заявку з кодом {code} зареєстровано. Для співбесіди підійдіть до кабінету {room}.',
            f'{{"code":"{code}","room":{room}}}',
            'Return only a JSON object with keys "code" and "room". Use a string for the code and an integer for the room.',
            f'Your application code is {code}. When you arrive for your interview, please go to room {room}.',
            f'{{"code":"{code}","room":{room}}}')
        yield from pair('correction',
            'Перепиши без згадки про помилку. Залиш тільки чинний маршрут і час відправлення.',
            f'В оголошенні помилково вказали маршрут № {room}. Насправді о {end} вирушає автобус № {other}.',
            f'Автобус № {other} вирушає о {end}.',
            'Write the corrected departure notice. Omit the mistake.',
            f'A previous notice incorrectly listed route {room}. The bus scheduled to depart at {end} is actually the one on route {other}.',
            f'Bus {other} departs at {end}.', keep_numbers=False)
        yield from pair('order',
            'Дай два короткі пункти в порядку виконання. Почни кожен із дієслова й познач дефісом.',
            f'Перш ніж перейти до кабінету {other}, учасникам необхідно отримати бейдж у кабінеті {room}.',
            f'- Отримайте бейдж у кабінеті {room}.\n- Перейдіть до кабінету {other}.',
            'Give two short steps in order. Start each bullet with a hyphen followed by a verb.',
            f'Before proceeding to room {other}, each participant must pick up a name badge in room {room}.',
            f'- Collect your badge in room {room}.\n- Go to room {other}.', lines=2)
        yield from pair('stock',
            'Стисло поясни, що вже є, а чого ще немає. Два речення.',
            f'Станом на сьогодні паперових примірників видання «{title}» поки немає в продажу. Електронне видання вже можна придбати за {cost} грн.',
            f'Електронну версію «{title}» уже можна купити за {cost} грн. Паперової ще немає в продажу.',
            'Distinguish what is available now from what is still missing. Two short sentences.',
            f'At this time, printed copies of the book “{title_en}” are not yet available for purchase. The digital edition can already be purchased for UAH {cost}.',
            f'The ebook “{title_en}” is available for UAH {cost}. Print copies are not on sale yet.')
        yield from pair('range',
            'Випиши лише діапазон дат у форматі ДД.ММ–ДД.ММ. Додай нулі за потреби.',
            f'Приймаємо роботи від {date} до {new} включно.',
            f'{day:02}.{(5*i+1)%12+1:02}–{later:02}.{(5*i+1)%12+1:02}',
            'Return only the date range in DD.MM–DD.MM format, with leading zeros when needed.',
            f'We accept entries from {date_en} through {new_en}, inclusive.',
            f'{day:02}.{(5*i+1)%12+1:02}–{later:02}.{(5*i+1)%12+1:02}',
            keep_numbers=False, format_dates=True)
        yield from pair('no-promise',
            'Чи можна вже вважати заявку схваленою? Згадай код і поясни одним реченням.',
            f'Підтверджуємо отримання вашої заявки {code}. Рішення щодо її схвалення комісія ще не ухвалила.',
            f'Ні, заявку {code} отримали, але рішення ще немає.',
            'Has the application been approved? Include the code in a one-sentence answer.',
            f'This message confirms receipt of application {code}. The committee has not yet decided whether to approve it.',
            f'No, application {code} was received but is still awaiting a decision.')
        yield from pair('cut',
            'Прибери повтори й заміни віддієслівний іменник дієсловом. Збережи виконавця і строк.',
            f'Щодо перевірки документації слід зазначити, що {name} здійснить перевірку всієї документації до {date}.',
            f'{name} перевірить усю документацію до {date}.',
            'Remove repetition and replace the noun phrase with a direct verb. Keep the name and deadline.',
            f'With regard to the review of the documentation, we should point out that {who} will carry out a review of all documentation by {date_en}.',
            f'{who} will review all documentation by {date_en}.')


def task_uk(act):
    verb, rest = act.split(' ', 1)
    infinitive = {
        'перевірить': 'перевірити', 'надішле': 'надіслати', 'узгодить': 'узгодити',
        'складе': 'скласти', 'оновить': 'оновити', 'надрукує': 'надрукувати',
        'замовить': 'замовити', 'підготує': 'підготувати',
    }
    return infinitive[verb] + ' ' + rest


ALT = {
    'move': ('Обидві дати й назва заняття мають лишитися в одному короткому реченні.',
             'Write a one-sentence update with the original date, new date and class name.'),
    'window': ('Один рядок для дверей. Номер кабінету й години, без зайвих слів.',
               'For the door sign, give the room and hours only. Use one line.'),
    'fee': ('В одному реченні поясни, за що платять усі, а за що — лише охочі.',
            'In one sentence, tell visitors what they must pay and what they can choose to buy.'),
    'subject': ('Потрібна тема листа до восьми слів. Укажи, яке заняття на яку дату скасовано.',
                'Give me an email subject of up to eight words saying which class is canceled and when.'),
    'uncertain': ('Перекажи коротко, щоб попередню дату не сприйняли як затверджену.',
                  'Keep it short and make clear whether the date is final.'),
    'location': ('Куди йти зараз? У відповіді напиши слово «Аудиторія» та номер.',
                 'Where should I go now? Just write “Room” and the number.'),
    'confirmed': ('Дай номер замовлення, потім кому й остаточну дату. Більше нічого.',
                  'Just the order number followed by a comma and the final date.'),
    'timeline': ('Що відбудеться раніше, а що пізніше? Два рядки, спочатку час, тоді подія.',
                 'Put the earlier event first. Use one line per event, time before description.'),
    'deadline': ('Спрости прохання для короткого повідомлення. Збережи ввічливий тон і точний строк.',
                 'Make this a polite text message without losing the date or time.'),
    'capacity': ('До семи слів для таблички з номером зали й максимальною кількістю людей.',
                 'Write a sign with the hall number and maximum occupancy in at most seven words.'),
    'owner': ('Одним реченням назви тільки другого виконавця й доручення.',
              'One sentence, just the second person and their assignment.'),
    'limit': ('Які обмеження для завантаження? Лише формат і максимальний розмір.',
              'What can I upload? File format and size limit only.'),
    'exception': ('Уточни для відвідувачів, куди можна безплатно і скільки коштує виняток. Стисло.',
                  'In brief, which halls are free and how much is the exception?'),
    'condition': ('Одним реченням поясни, від якої суми треба замовляти наперед.',
                  'In one sentence, at what purchase amount does advance ordering become necessary?'),
    'handoff': ('Почни з виконавця. В одному короткому реченні скажи, що й коли треба зробити.',
                'Start with the person, then give the task and deadline. One sentence.'),
    'request': ('Постав одне ввічливе запитання про запропоновану зустріч на конкретну дату й час.',
                'Make this one polite question that includes the proposed date and time.'),
    'availability': ('Напиши кількість незайнятих місць цифрами. Жодних інших слів чи знаків.',
                     'How many seats remain unreserved? Digits only.'),
    'fields': ('Витягни дані як JSON без пояснень. Поле code — рядок, room — ціле число.',
               'Extract valid JSON with a string field code and an integer field room. No commentary.'),
    'correction': ('Для пасажирів лиши тільки правильний номер автобуса й час відправлення.',
                   'For passengers, give just the correct bus number and departure time.'),
    'order': ('Запиши послідовність дій двома рядками. На початку кожного постав дефіс, потім дієслово.',
              'Two lines in the order I should act. A hyphen and then an action verb on each line.'),
    'stock': ('Окреме коротке речення про кожен формат книжки. Не загуби ціну.',
              'Use one short sentence per edition and keep the price.'),
    'range': ('Укажи початок і кінець прийому робіт у вигляді ДД.ММ–ДД.ММ без додаткового тексту.',
              'Start and end dates only, written as DD.MM–DD.MM.'),
    'no-promise': ('Чи це вже схвалення? Одне коротке речення з кодом заявки.',
                   'Is that an approval? One short sentence including the application code.'),
    'cut': ('Скажи просто, хто перевірить документацію та до якого строку.',
            'In plain language, who will review the documentation and by when?'),
}

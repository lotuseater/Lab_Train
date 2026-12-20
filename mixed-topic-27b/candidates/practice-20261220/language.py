"""Original Ukrainian edits and bilingual short answers. All situations are fictional."""
import re


def repair(row):
    """Return a corrected (prompt, response) for affected 1215 train rows only."""
    if (row.get('split'), row.get('topic'), row.get('group_id'), row.get('language')) != (
            'train', 'concise', 'concise.py:compact-capacity', 'uk'):
        return None
    found = re.fullmatch(r'У залі (\d+) дозволено щонайбільше ([23][1-4]) осіб\.', row['response'])
    if not found:
        return None
    room, count = found.groups()
    old = f'У залі {room} дозволяється одночасне перебування групи чисельністю не більше ніж {count} осіб.'
    if row['prompt'].count(old) != 1:
        raise ValueError('unexpected capacity prompt')
    noun = 'особа' if count.endswith('1') else 'особи'
    verb = 'може' if count.endswith('1') else 'можуть'
    new = f'У залі {room} одночасно {verb} перебувати щонайбільше {count} {noun}.'
    return row['prompt'].replace(old, new), f'Зала {room} — щонайбільше {count} {noun}.'


def _item(topic, family, group, variant, lang, prompt, response):
    return dict(topic=topic, family=family, group=group, variant=variant, lang=lang,
                prompt=prompt, response=response)


# Inanimate direct objects. The singular is accusative, as in "видали одну картку".
_OBJECTS = (
    ('На стійці видали', 'картку', 'картки', 'карток'),
    ('До каталогу додали', 'світлину', 'світлини', 'світлин'),
    ('За день бібліотека отримала', 'книжку', 'книжки', 'книжок'),
    ('Ми встигли переглянути', 'заявку', 'заявки', 'заявок'),
    ('Друкарня вже надіслала', 'листівку', 'листівки', 'листівок'),
    ('У крамниці продали', 'чашку', 'чашки', 'чашок'),
    ('Для виставки відібрали', 'малюнок', 'малюнки', 'малюнків'),
    ('Гурток замовив', 'олівець', 'олівці', 'олівців'),
    ('На склад привезли', 'ящик', 'ящики', 'ящиків'),
    ('У залі поставили', 'стілець', 'стільці', 'стільців'),
    ('До архіву передали', 'лист', 'листи', 'листів'),
    ('У касі продали', 'квиток', 'квитки', 'квитків'),
    ('За літо в парку посадили', 'дерево', 'дерева', 'дерев'),
    ('За тиждень бюро отримало', 'замовлення', 'замовлення', 'замовлень'),
    ('Видавництво підготувало', 'видання', 'видання', 'видань'),
    ('У школі замінили', 'вікно', 'вікна', 'вікон'),
    ('В ательє пошили', 'пальто', 'пальта', 'пальт'),
    ('За зміну в цеху зібрали', 'колесо', 'колеса', 'коліс'),
)


def _agreement():
    requests = (
        'Перевір узгодження іменника з числівником. Збережи цифри. Напиши лише виправлене речення або повтори правильне без змін.',
        'Відредагуй тільки останнє слово, якщо потрібно. Поверни все речення без пояснення.',
        'Чи правильно вжито іменник після числа? У відповідь дай тільки остаточний текст, навіть якщо він збігається з початковим.',
    )
    for i, (start, one, few, many) in enumerate(_OBJECTS):
        # Contrast e.g. 11/21, 12/22 or 112/122. Keep every noun on one side of a split.
        base = (i % 2) * 100
        few_digit = 2 + i % 3
        for end, correct in [(11, many), (21, one), (10 + few_digit, many),
                             (20 + few_digit, few), (25 + i % 5, many), (31, one)]:
            n = base + end
            expected = f'{start} {n} {correct}.'
            alternatives = [w for w in dict.fromkeys((one, few, many)) if w != correct]
            bad = alternatives[(i + end) % len(alternatives)]
            for mode, form in [('keep', correct), ('edit', bad)]:
                request = requests[(i + end) % len(requests)]
                yield _item('ukrainian', 'number-agreement', f'noun-{i}', f'{mode}-{n}', 'uk',
                            f'{request}\n{start} {n} {form}.', expected)


# Names are given in the nominative. Switch both roles while keeping the item fixed.
_NAMES = (
    ('Марія', 'Олена', 'запрошення'), ('Ірина', 'Надія', 'ключі'),
    ('Леся', 'Софія', 'світлини'), ('Ольга', 'Віра', 'книжку'),
    ('Катерина', 'Юлія', 'квитки'), ('Марта', 'Дарина', 'листівку'),
    ('Христина', 'Тетяна', 'ноти'), ('Ганна', 'Наталя', 'зошит'),
    ('Поліна', 'Лідія', 'мікрофон'), ('Світлана', 'Оксана', 'карту'),
    ('Валерія', 'Галина', 'парасольку'), ('Олеся', 'Лариса', 'олівці'),
)


def _names():
    for i, (a, b, obj) in enumerate(_NAMES):
        for variant, (first, last) in enumerate(((a, b), (b, a))):
            call = first[:-1] + ('є' if first.endswith('ія') else 'ю' if first.endswith('я') else 'о')
            recipient = last[:-1] + ('ї' if last.endswith('ія') else 'і')
            if recipient == 'Ольгі':
                recipient = 'Ользі'
            prompt = (f'Попроси передати {obj}. Перше ім’я в списку належить тій, кому ти пишеш, '
                      'друге — тій, кому слід це передати. Почни зі звертання на «ти». '
                      f'Одне речення з обома іменами.\n{first}, {last}')
            yield _item('ukrainian', 'name-roles', f'names-{i}', f'order-{variant}', 'uk',
                        prompt, f'{call}, передай, будь ласка, {obj} {recipient}.')


# Clarify the intended referent without adding details beyond the prompt.
_AMBIGUOUS = (
    ('Марта зателефонувала Дарині, коли вона вийшла з театру.',
     'Хто вийшов із театру?', 'Марта', 'Дарина',
     'Вийшовши з театру, Марта зателефонувала Дарині.',
     'Коли Дарина вийшла з театру, їй зателефонувала Марта.'),
    ('Ярослав зустрів Данила біля його будинку.',
     'Чий це будинок?', 'Ярослава', 'Данила',
     'Ярослав зустрів Данила біля свого будинку.',
     'Ярослав зустрів Данила біля Данилового будинку.'),
    ('Сестра написала подрузі, що вона перемогла в конкурсі.',
     'Хто переміг у конкурсі?', 'Сестра', 'Подруга',
     'Сестра написала подрузі про свою перемогу в конкурсі.',
     'Сестра написала подрузі, що та перемогла в конкурсі.'),
    ('На стежці Петро побачив туриста, коли він дістав бінокль.',
     'Хто дістав бінокль?', 'Петро', 'Турист',
     'На стежці Петро дістав бінокль і в ту мить побачив туриста.',
     'На стежці Петро побачив туриста, який саме дістав бінокль.'),
    ('Анна підійшла до Ірини, коли вона поливала квіти.',
     'Хто поливав квіти?', 'Анна', 'Ірина',
     'Поливаючи квіти, Анна підійшла до Ірини.',
     'Анна підійшла до Ірини, яка саме поливала квіти.'),
    ('Тренер привітав учня, коли він повернувся зі змагань.',
     'Хто повернувся зі змагань?', 'Тренер', 'Учень',
     'Повернувшись зі змагань, тренер привітав учня.',
     'Тренер привітав учня, який повернувся зі змагань.'),
    ('Оксана поїхала до Лесі після її виступу.',
     'Хто виступав?', 'Оксана', 'Леся',
     'Після свого виступу Оксана поїхала до Лесі.',
     'Після Лесиного виступу Оксана поїхала до неї.'),
    ('Дідусь помахав онукові, коли він сідав в автобус.',
     'Хто сідав в автобус?', 'Дідусь', 'Онук',
     'Сідаючи в автобус, дідусь помахав онукові.',
     'Дідусь помахав онукові, який сідав в автобус.'),
)


def _clarify():
    for i, (source, question, first, last, left, right) in enumerate(_AMBIGUOUS):
        for variant, (hint, answer) in enumerate(((first, left), (last, right))):
            prompt = ('Усунь двозначність, урахувавши уточнення. Напиши лише одне речення.\n'
                      f'«{source}»\n{question} {hint}.')
            yield _item('ukrainian', 'resolve-reference', f'phrase-{i}', f'reading-{variant}',
                        'uk', prompt, answer)


# For each notice, cross "accepted/rejected" with "less/more" and strictness.
_LIMITS = (
    ('тривалість ролика у секундах', 'clip length in seconds', 45),
    ('кількість слів у заголовку', 'word count in the headline', 8),
    ('кількість сторінок у збірці', 'number of pages in the collection', 36),
    ('кількість кадрів у серії', 'number of frames in the sequence', 24),
    ('розмір файлу в мегабайтах', 'file size in megabytes', 12),
    ('ширина малюнка в пікселях', 'drawing width in pixels', 480),
    ('кількість авторів статті', 'number of authors of the article', 4),
    ('кількість рядків у вірші', 'number of lines in the poem', 16),
    ('тривалість запису у хвилинах', 'recording length in minutes', 3),
    ('кількість літер у назві', 'number of letters in the title', 20),
    ('довжина виробу в сантиметрах', 'length of the item in centimetres', 50),
    ('кількість кольорів у палітрі', 'number of colours in the palette', 6),
)


def _limits():
    for i, (uk, en, n) in enumerate(_LIMITS):
        for k, (uk_test, en_test, direct, inverse) in enumerate((
                ('менше ніж', 'less than', '<', '>='),
                ('більше ніж', 'greater than', '>', '<='),
                ('не більше ніж', 'at most', '<=', '>'),
                ('не менше ніж', 'at least', '>=', '<'))):
            for decision, operator in [('accept', direct), ('reject', inverse)]:
                opposed = decision == 'reject'
                ua = 'відхиляють' if opposed else 'приймають'
                eng = 'rejected' if opposed else 'accepted'
                prompts = {
                    'uk': (f'x — {uk}. Кожну роботу або приймають, або відхиляють. '
                           f'Роботу {ua} тоді й лише тоді, коли x {uk_test} {n}. '
                           'Запиши умову прийняття роботи. Тільки одна нерівність із x ліворуч. '
                           'Використай <, >, <= або >=.'),
                    'en': (f'Let x be the {en}. Every submission is either accepted or rejected. '
                           f'A submission is {eng} if and only if x is {en_test} {n}. '
                           'Give the condition for acceptance as one inequality with x on the left. '
                           'Use <, >, <= or >=.'),
                }
                for lang, prompt in prompts.items():
                    yield _item('concise', 'compact-bounds', f'limit-{i}', f'{decision}-{k}',
                                lang, prompt, f'x {operator} {n}')


_EVENTS = (
    ('Гончарство', 'Pottery'), ('Каліграфія', 'Calligraphy'),
    ('Шахи', 'Chess'), ('Сценічна мова', 'Stage Speech'),
    ('Портрет', 'Portraits'), ('Орнамент', 'Ornament'),
    ('Робототехніка', 'Robotics'), ('Краєзнавство', 'Local History'),
    ('Вокал', 'Singing'), ('Вишивка', 'Embroidery'),
    ('Фольклор', 'Folklore'), ('Хореографія', 'Dance'),
)


def _rooms():
    for i, (uk, en) in enumerate(_EVENTS):
        rooms = [str(217 + 4*i), str(316 - 4*i)]
        for selected in (0, 1, None):
            for rev in (False, True):
                for lang, title in [('uk', uk), ('en', en)]:
                    if lang == 'uk':
                        request = (f'Де відбудеться заняття «{title}»? Дай лише номер підтвердженої '
                                   'аудиторії. Якщо такої немає, напиши «невідомо».')
                        yes, no, unknown = 'підтверджено', 'на розгляді', 'невідомо'
                    else:
                        request = (f'Where will the {title} class meet? Return only the confirmed '
                                   'room number. If none is confirmed, write “unknown”.')
                        yes, no, unknown = 'confirmed', 'under review', 'unknown'
                    lines = [f'{room} — {yes if k == selected else no}' for k, room in enumerate(rooms)]
                    if rev:
                        lines.reverse()
                    response = unknown if selected is None else rooms[selected]
                    variant = f'room-{selected if selected is not None else "open"}-{int(rev)}'
                    yield _item('concise', 'compact-status', f'event-{i}', variant, lang,
                                '\n'.join([request, *lines]), response)


def rows():
    yield from _agreement()
    yield from _names()
    yield from _clarify()
    yield from _limits()
    yield from _rooms()

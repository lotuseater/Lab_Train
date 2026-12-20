"""Reviewed Ukrainian editing targets and original paired reading and summary tasks."""
import re


_GEC = {'ua-gec': 'data/ft/uk/packed-gec-L2048-v2',
        'ua-gec-instruct': 'data/ft/uk/instruction.jsonl'}
_INSTRUCTION = 'Переглянь, будь ласка, наступний текст. Виправи усі граматичні неточності.\n\n'
_LETTER = '[А-ЯІЇЄҐа-яіїєґ]'
# The reviewed GEC targets contain U+4E00 in dialogue and attribution positions.
# Do not rewrite other uses of the character or normalize numerical ranges.
_FALSE_DASH = re.compile(r'(^|[ ,])一(?= ?' + _LETTER + r'| \.\.\. ' + _LETTER + ')')
_DIALOGUE = re.compile(r'(?<=[,.?!…]) - (?=' + _LETTER + ')')
_MISSING_SPACE = re.compile(r'(^|[ “«])—(?=' + _LETTER + ')')
_EDITS = (
    ('будь яку інформацію', 'будь-яку інформацію'),
    ('По друге,', 'По-друге,'),
    ('все таки ', 'все-таки '),
    ('років зап\'ять?', 'років за п\'ять?'),
    ('згідно прогнозом', 'згідно з прогнозом'),
    ('згідно цими орієнтирами', 'згідно з цими орієнтирами'),
    ('Згідно тим, що мене вчили', 'Згідно з тим, чого мене вчили'),
    ('Ні Хтось просто вирішив', 'Ні. Хтось просто вирішив'),
    ('《 Привіт тобі, притулку священний...,》,一 ', '«Привіт тобі, притулку священний…» — '),
    ('Куди ви, лікарю 一 кричить мер.', 'Куди ви, лікарю? — кричить мер.'),
)


def _correct(answer):
    for old, new in _EDITS:
        answer = answer.replace(old, new)
    answer = _FALSE_DASH.sub(r'\1—', answer)
    answer = answer.replace(' ─ ', ' — ').replace(' ‒ ', ' — ')
    answer = re.sub(r'— -|—-|—–|-—', '—', answer)
    answer = _DIALOGUE.sub(' — ', answer)
    answer = _MISSING_SPACE.sub(r'\1— ', answer)
    answer = re.sub(r'(?<=[,.?!…])— ', ' — ', answer)
    answer = re.sub(r'([?!…]|\.{3})(["»”]), — ', r'\1\2 — ', answer)
    answer = answer.replace(' \u200b\u200b', ' ').replace('несправед\xadливе', 'несправедливе')
    return re.sub(r'(^| )\u2800 ', r'\1', answer)


def repair(r):
    if (r.get('topic'), r.get('language'), r.get('split')) != ('ukrainian', 'uk', 'train'):
        return None
    author, source = r.get('author'), r.get('source')
    p, a = r['prompt'], r['response']
    if author == 'qwen' and source == 'data/ft/uk-tasks/train/extractive.jsonl':
        if a == 'у Плімутській затоці,' and a in p and 'У якій водоймі сходяться річки Тамар і Плім?' in p:
            return p, a[:-1], 'uk-span-comma'
        return None
    if author not in _GEC or source != _GEC[author]:
        return None
    new_p = p
    if author == 'ua-gec-instruct' and p.startswith(_INSTRUCTION):
        new_p = _INSTRUCTION.replace('Виправи усі', 'Виправ усі') + p[len(_INSTRUCTION):]
    new_a = _correct(a)
    if new_a != a or new_p != p:
        reason = ('uk-imperative' if new_p != p else
                  'uk-dash-glyph' if '一' in a else 'uk-gec-edit')
        return new_p, new_a, reason


def _item(family, group, variant, p, a, lang='uk', topic='ukrainian'):
    return dict(topic=topic, family=family, group=group, variant=variant,
                lang=lang, prompt=p, response=a)


# Two adjacent factual answers and a plausible but unsupported question per text.
_PASSAGES = (
    ('rope', 'Для вистави купили два шнури. Довжина синього — 3,7 м, а білого — 3 м.',
     ('Яка довжина білого шнура?', '3 м'),
     ('Яка довжина синього шнура?', '3,7 м'),
     'Яка товщина білого шнура?'),
    ('pond', 'До дощу глибина ставка біля містка становила 1,2 м. Після зливи в тому самому місці вона сягнула 1,4 м.',
     ('Яка була глибина біля містка після зливи?', '1,4 м'),
     ('Яка була глибина біля містка до дощу?', '1,2 м'),
     'Яка була глибина посеред ставка до дощу?'),
    ('journal', 'Ескізи до вистави зробила Марта, а обкладинку програмки намалювала Юлія. Обидві навчалися у Львові.',
     ('Хто намалював обкладинку програмки?', 'Юлія'),
     ('Хто зробив ескізи до вистави?', 'Марта'),
     'Хто написав текст програмки?'),
    ('market', 'На ярмарку Олег продавав мед, а Віра — груші. За сусіднім столом теж торгували фруктами.',
     ('Що продавав Олег?', 'мед'),
     ('Що продавала Віра?', 'груші'),
     'Хто продавав фрукти за сусіднім столом?'),
    ('archive', 'Перший випуск датовано 1998 роком. Примірник потрапив до архіву у 2004 році, коли його подарувала редакторка.',
     ('Яким роком датовано перший випуск? Випиши лише число.', '1998'),
     ('Коли архів отримав примірник? Випиши лише рік цифрами.', '2004'),
     'У якому році заснували архів?'),
    ('gallery', 'Відкриття галереї планували на 16 травня. Насправді перших відвідувачів вона прийняла лише 18 травня.',
     ('Коли галерея прийняла перших відвідувачів?', '18 травня'),
     ('На яку дату спочатку планували відкриття?', '16 травня'),
     'Коли почали продавати квитки?'),
    ('return', 'Зі станції до табору група їхала автобусом. Назад усі поверталися човном.',
     ('Чим група дісталася до табору?', 'автобусом'),
     ('Чим учасники поверталися з табору?', 'човном'),
     'Чим учасники дісталися до станції перед виїздом до табору?'),
    ('parcel', 'Маса коробки з книжками — 4,8 кг. Порожня коробка важить 0,8 кг.',
     ('Скільки важить порожня коробка?', '0,8 кг'),
     ('Скільки важить коробка з книжками?', '4,8 кг'),
     'Скільки важить найважча книжка?'),
)


def _reading():
    for key, passage, first, second, unknown in _PASSAGES:
        for idx, (question, answer) in enumerate((first, second, (unknown, 'Не зазначено.'))):
            prompt = (f'{passage}\n\n{question}\nВипиши коротку відповідь дослівно з тексту. '
                      'Якщо відомостей бракує, напиши «Не зазначено».')
            yield _item('uk-close-reading', f'read-{key}', f'q-{idx}', prompt, answer)


# Interleave the two formats, independently of their current availability.
# A displayed price is not evidence of an item being on sale.
_TITLES = (
    ('harbor', 'Тиха гавань', 'Quiet Harbor', 265, 115),
    ('atlas', 'Стежки Полісся', 'Trails of Polissia', 180, 215),
    ('gardens', 'Сади навесні', 'Spring Gardens', 340, 190),
    ('clouds', 'Над хмарами', 'Above the Clouds', 155, 175),
)


def _stock():
    for i, (key, ua, en, paper, digital) in enumerate(_TITLES):
        for mask in range(4):
            for lang in ('uk', 'en'):
                uk = lang == 'uk'
                labels = ('Друковане', 'Електронне') if uk else ('Print', 'Ebook')
                status = ('немає в продажу', 'у продажу') if uk else ('unavailable', 'available')
                entries, lines = [], []
                for j, price in enumerate((paper, digital)):
                    name = labels[j]
                    available = bool(mask & (1 << j))
                    amount = f'{price} грн' if uk else f'UAH {price}'
                    entries.append(f'{name} | {amount} | {status[available]}')
                    if uk:
                        lines.append(f'{name} видання коштує {amount}.' if available
                                     else f'{name} видання недоступне.')
                    else:
                        edition = 'The ebook' if j else 'The print edition'
                        lines.append(f'{edition} costs {amount}.' if available else f'{edition} is unavailable.')
                if i % 2:
                    entries.reverse()
                if i // 2:
                    lines.reverse()
                if uk:
                    task = (f'Підготуй коротку відповідь читачеві про книжку «{ua}». '
                            'Одне речення на кожен формат. Ціну вкажи лише для того, що можна купити зараз. '
                            f'Почни з {"електронного" if i // 2 else "друкованого"} видання.')
                else:
                    task = (f'Write a brief reply about the book “{en}”. Use one sentence per format. '
                            'Give prices only for formats on sale now. '
                            f'Start with the {"ebook" if i // 2 else "print edition"}.')
                yield _item('format-stock', f'formats-{key}', f'stock-{mask}', task + '\n\n' + '\n'.join(entries),
                            ' '.join(lines), lang, 'concise')


def rows():
    yield from _reading()
    yield from _stock()

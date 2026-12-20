"""Keep passage and learner input intact. Edit the Ukrainian instruction or target."""
from hashlib import sha256
import re

_GEC = {'ua-gec': 'data/ft/uk/packed-gec-L2048-v2', 'ua-gec-instruct': 'data/ft/uk/instruction.jsonl'}
_QA = {'qwen': 'data/ft/uk-tasks/train/extractive.jsonl', 'ua-squad': 'data/ft/uk/instruction.jsonl'}
_MISSING = {'Цього в уривку не знайдеш.', 'З уривка цього не дізнатися.',
            'Тут про це не йдеться.', 'Уривок про це не повідомляє.'}
_SHORT = ('Далі йдуть уривок і питання до нього. Відповідай одним-двома словами з уривка; '
          'не знаходиш відповіді — напиши про це.')
_PREFIX = 'Усе, чим ти відповідаєш, — з уривка вище. '
_SUFFIX = ' — відповідь у кілька слів, не більше. Коли ж в уривці на неї не знайдеться рядка, так і напиши.'
_BELOW = ' — відповіді шукай в уривку нижче й обмежся кількома словами. Не знайдеш її там — так і напиши.'
_SEASON = 'Протягом якого сезону American Idol випав із десятки найкращих шоу в рейтингах?'
_QUESTIONS = {
    _SEASON: 'У якому сезоні American Idol уперше вибув із першої десятки рейтингу Нільсена?',
    'Як довг використовується хвилеріз.': 'Відколи використовують хвилеріз?',
    'З якої війни У Національному архіві є записи військових частин':
        'Від якої історичної події починаються записи військових частин у Національному архіві?',
    'Яка гоночна команда Формули-1 розробила C-X75, використовувані для зйомок.':
        'Інженерний підрозділ якої команди Формули-1 розробив моделі C-X75 для зйомок?',
    'Ріст розвитку сонячного водяного опалення становить у середньому, скільки на рік з 1999 року':
        'Яким був середній річний темп приросту в секторі сонячного водяного опалення з 1999 року?',
    'Які типи будівель будуються в основному по всьому світу??':
        'Які споруди, за текстом, становлять більшу частину забудови світу?',
    'Хто був першим учасником конкурсу American Idol, кого повернули у шоу в якості наставника?':
        'Кого з колишніх учасників American Idol першим запросили повернутися на шоу як наставника?',
    'Скільки супутників у системі BeiDou-1 використовується в якості резервного?':
        'Скільки резервних супутників входить до системи BeiDou-1?',
    'Що в решті решт втрачає в якості при цьому прагненні?':
        'Що стає лише інструментарієм, коли досконалості або оригінальності прагнуть без мети?',
    'У чому звинувачували проюсерів щодо посадження окремих учасників??':
        'Що підозрювали щодо окремих учасників конкурсу у зв’язку з діями продюсерів?',
    'Перебуваючи в Китаї, Каньє ким він був єдиним у його класі?':
        'Яким словом з уривка можна доповнити речення «У Китаї Каньє був єдиним … у своєму класі»?',
    'Який аспект зміни часу має зворотний напрям в південній півкулі стосовно до північною??':
        'Що в розкладі переходу на літній час у Південній півкулі є приблизно зворотним?',
    'Хто зазвичай був більшим противником літнього часу в Австралії - сільська чи міська територія':
        'Яка частина Австралії частіше виступала проти літнього часу — сільська чи міська?',
}


def _grammar(answer):
    # Restrict to dialogue contexts and suspension points directly after Ukrainian words.
    answer = answer.replace('і т. д..', 'і т. д.').replace('і т. ін..)', 'і т. ін.)')
    answer = re.sub(r'(?<=[а-яіїєґА-ЯІЇЄҐ]) \.{3,4}(?=$|\s|[»”"])', '…', answer)
    answer = re.sub(r'(?<=[а-яіїєґА-ЯІЇЄҐ])\.\.(?!\.)', '…', answer)
    if not answer.startswith(('- Модель ідеального', '- П’ять вад')):
        answer = re.sub(r'^- (?=[А-ЯІЇЄҐ])', '— ', answer)
    return re.sub(r'(?<=[а-яіїєґ]) - (?=[А-ЯІЇЄҐа-яіїєґ])', ' — ', answer)


def _fix(q):
    if not q:
        return q
    q = _QUESTIONS.get(q, q)
    if q[0] in 'абвгґдеєжзиіїйклмнопрстуфхцчшщьюя':
        q = q[0].upper() + q[1:]
    if '?' not in q:
        if q.startswith('Назвіть'):
            return q.rstrip('.') + '.'
        if q.endswith('.') and not q.endswith('пд. ш.'):
            q = q[:-1]
        return q + '?'
    return q.removesuffix('?') if q.endswith('??') else q


def _layout(parts):
    if len(parts) in (3, 4) and parts[2].startswith(('Питання: ', 'Запитання: ')):
        prefix, question = parts[2].split(': ', 1)
        return 2, prefix + ': ', question, ''
    if len(parts) == 3 and parts[-1].startswith('Відповідь бери з уривка'):
        return 1, '', parts[1], ''
    if len(parts) == 4 and parts[1].startswith('Ось уривок'):
        return 0, '', parts[0], ''
    if len(parts) == 2:
        if parts[1].startswith(_PREFIX) and parts[1].endswith(_SUFFIX):
            return 1, _PREFIX, parts[1][len(_PREFIX):-len(_SUFFIX)], _SUFFIX
        if parts[0].endswith(_BELOW):
            return 0, '', parts[0][:-len(_BELOW)], _BELOW


def repair(r):
    if (r.get('topic'), r.get('language'), r.get('split')) != ('ukrainian', 'uk', 'train'):
        return None
    author, source = r.get('author'), r.get('source')
    if not source:
        return None
    p, a = r['prompt'], r['response']
    if _GEC.get(author) == source:
        new = _grammar(a)
        return (p, new, 'uk-edit-punctuation') if new != a else None
    if _QA.get(author) != source or not r.get('source_id', '').startswith('qa-squad-'):
        return None
    parts = p.split('\n\n')
    layout = _layout(parts)
    if not layout:
        return None
    i, before, q, after = layout
    question = _fix(q)
    why = 'uk-question'
    if q == _SEASON and a == '13' and '13,3 мільйона' in p and 'Тринадцятий сезон' in p:
        a, why = 'Тринадцятий сезон', 'uk-season-span'
    elif before == _PREFIX:
        before = ''
        after = '\n\nВідповідь бери з уривка вище. Випиши лише кілька слів. Якщо відповіді немає, так і напиши.'
        why = 'uk-reading-instruction'
    elif (author == 'qwen' and i == 2 and a in _MISSING and before == 'Питання: '
          and (len(parts) == 3 or parts[0] == 'Уривок:')
          and int(sha256(r['source_id'].encode()).hexdigest(), 16) % 5 == 0):
        # The old two-word cap rejected every stock abstention. Restore both
        # outcomes under that instruction without changing the evidence.
        parts = [_SHORT, parts[1], parts[2]]
        a, why = 'Не зазначено.', 'uk-short-abstention'
    parts[i] = before + question + after
    new = '\n\n'.join(parts)
    return (new, a, why) if (new, a) != (p, r['response']) else None


def rows():
    """Swap two routes' status while leaving the dates and decimal distances fixed."""
    months = ('січня', 'лютого', 'березня', 'квітня', 'травня', 'червня',
              'липня', 'серпня', 'вересня', 'жовтня', 'листопада', 'грудня')
    for i in range(24):
        month = months[i % 12]
        day = 2 + i
        dates = (f'{day} {month}', f'{day+2} {month}')
        lengths = (f'{day},3 км', f'{day+2},7 км')
        names = ('Джерело', 'Клени') if i < 12 else ('Струмок', 'Озерце')
        for actual in (0, 1):
            lines = []
            for j in (0, 1):
                action = 'відкрили' if j == actual else 'планують відкрити'
                lines.append(f'Стежку «{names[j]}» завдовжки {lengths[j]} {action} {dates[j]}.')
            passage = ' '.join(lines[::-1] if i % 2 else lines)
            for j in (0, 1):
                questions = (
                    ('actual', f'Коли фактично відкрили стежку «{names[j]}»?',
                     dates[j] if j == actual else 'Не зазначено.'),
                    ('length', f'Яка довжина стежки «{names[j]}»?', lengths[j]),
                )
                for kind, q, a in questions:
                    yield dict(topic='ukrainian', family='trail-evidence', group=f'trails-{i:02d}',
                               variant=f'status-{actual}-trail-{j}-{kind}', lang='uk',
                               prompt=f'{_SHORT}\n\n{passage}\n\nПитання: {q}', response=a)

"""Reproducible Ukrainian candidate screen for the sealed pack-1210 input.

Exclusions are task-format checks and conservative sampling choices. Passing this
screen establishes neither grammatical correctness nor training admission.
No source text or training identity is altered.
"""
import re

NO_ERROR = {
    'Дане речення не містить помилок.', 'Це речення написано без помилок.',
    'Даний текст не містить помилок.', 'Цей текст написано без помилок.',
}
NO_ANSWER = {
    'Цього в уривку не знайдеш.', 'З уривка цього не дізнатися.',
    'Тут про це не йдеться.', 'Уривок про це не повідомляє.',
    'У наведеному тексті немає відповіді на це запитання.',
}
GEC = {'ua-gec-instruct', 'ua-gec'}
CONTACT = re.compile(r'https?://|www\.|[\w.-]+@[\w.-]+\.|\+380(?:[\s()-]*\d){9}', re.I)
DAMAGED = re.compile(r'\ufffd|[\x00-\x08\x0b\x0c\x0e-\x1f]|[ыэъёЫЭЪЁ]|[а-яіїєґ][a-z]|[a-z][а-яіїєґ]', re.I)
PUNCT = re.compile(r'\s[,!?]|[,.!?][А-ЯІЇЄҐа-яіїєґ]|\s{2,}|\([ ]|[ ]\)')
BODY = re.compile(r'\n\n|: ')
UK = re.compile(r'[а-яіїєґ]', re.I)


def passage(prompt):
    """Return only the passage of one of the nine known question layouts."""
    parts = prompt.split('\n\n')
    if len(parts) == 3 and parts[1].startswith('Текст: '):
        return parts[1][len('Текст: '):]
    if len(parts) == 4:
        if parts[0] == 'Уривок:':
            return parts[1]
        if parts[1].startswith('Ось уривок'):
            return parts[2]
    if len(parts) == 3:
        if parts[-1].startswith('Відповідь бери з уривка'):
            return parts[0]
        if parts[0].startswith(('Далі йдуть уривок', 'Твоя єдина опора', 'Потрібна коротка відповідь')):
            return parts[1]
    if len(parts) == 2:
        if parts[1].startswith('Усе, чим ти відповідаєш'):
            return parts[0]
        if 'відповіді шукай в уривку нижче' in parts[0]:
            return parts[1]
    return None


def unbalanced(text):
    return text.count('"') % 2 or any(text.count(a) != text.count(b) for a, b in ('«»', '()', '[]'))


def exclusion(row):
    """Return a single disposition (first applicable), or None to retain."""
    if row['topic'] != 'ukrainian':
        return None
    author, p, a = row['author'], row['prompt'], row['response'].strip()
    if not p.strip() or not a or row['split'] != 'train':
        return 'incomplete_or_nontrain'
    if author in GEC:
        if a in NO_ERROR:
            return 'rewrite_status' if p.startswith('Перепиши') else 'other_stock_status'
        if a.startswith('Звичайно. Ось текст з виправленими помилками'):
            return 'stock_preamble'
        parts = BODY.split(p, maxsplit=1)
        if len(parts) != 2 or not parts[1].strip():
            return 'missing_input'
        source = parts[1].strip()
        if len(a) > 280 or '\n' in a:
            return 'long_or_multiline_edit'
        if unbalanced(a) or PUNCT.search(a) or DAMAGED.search(a) or not UK.search(a):
            return 'edit_typography_or_language'
        if CONTACT.search(p) or CONTACT.search(a):
            return 'contact_or_link'
        if re.findall(r'\d+', a) != re.findall(r'\d+', source):
            return 'numerals_changed'
        if not (0.75 * len(source) <= len(a) <= 1.25 * len(source)):
            return 'edit_length_shift'
        if (a[0].islower() or a[0] in ',:;.»”/}=' or
                re.match(r'^[—–\-"«“ ]+[а-яіїґє]', a) or a[-1] not in '.!?…»"”)' or a.isupper()):
            return 'possible_fragment'
        if a.startswith(('—', '–', '-')) and not source.startswith(('—', '–', '-', '"', '«')):
            return 'invented_dialogue'
        # Retain a stable quarter of unchanged corrections to teach restraint.
        if a == source and row['id'][0] not in '0123':
            return 'identity_subsample'
        return None
    if author in {'qwen', 'ua-squad'}:
        if row['source_id'].startswith('cb-'):
            return 'closed_book_pending'
        if p.startswith('Далі йдуть уривок') and 'одним-двома словами' in p and len(a.split()) > 2:
            return 'explicit_word_limit'
        context = passage(p)
        if not context:
            return 'unrecognized_layout'
        if a in NO_ANSWER:
            # Keep missing-evidence behavior; this is distinct from refusing a rewrite.
            return None
        if a not in context:
            return 'not_in_passage'
        if author == 'qwen' and len(a.split()) > 6:
            return 'long_for_short_answer'
        if unbalanced(a) or DAMAGED.search(a) or CONTACT.search(p):
            return 'span_typography_or_link'
        # A substring within a longer word or numeral is not a stand-alone span.
        if not re.search(r'(?<!\w)' + re.escape(a) + r'(?!\w)', context):
            return 'partial_word_or_number'
        return None
    if author == 'ukrainian-stackexchange':
        if len(a) > 420 or len(p) > 420 or '\n\n' in a:
            return 'long_discussion'
        if unbalanced(a) or DAMAGED.search(a) or CONTACT.search(p) or CONTACT.search(a) or not UK.search(a):
            return 'discussion_review'
        return None
    return 'unknown_uk_source'


def keep(row):
    return exclusion(row) is None


if __name__ == '__main__':
    from collections import Counter
    import json
    import sys

    reasons = Counter()
    retained = Counter()
    with open(sys.argv[1], encoding='utf-8') as handle:
        for line in handle:
            row = json.loads(line)
            if row['topic'] == 'ukrainian':
                reason = exclusion(row)
                if reason:
                    reasons[reason] += 1
                else:
                    retained[row['author']] += 1
    print(json.dumps({'retained': retained, 'total': sum(retained.values()), 'excluded': reasons},
                     ensure_ascii=False, indent=2))

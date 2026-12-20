"""Unit checks without an external corpus. Run with unittest discovery."""
from collections import Counter, defaultdict
import re
import unittest

import ukrainian as u


def source(answer, **overrides):
    row = dict(split='train', language='uk', topic='ukrainian', author='ua-gec-instruct',
               source='data/ft/uk/instruction.jsonl', prompt='Перепиши текст без помилок.\n\nВхід.',
               response=answer)
    return dict(row, **overrides)


class Edits(unittest.TestCase):
    def test_dashes(self):
        for before, after in (
            ('一Так,一 сказав Олег, 一 зайду.', '— Так, — сказав Олег, — зайду.'),
            ('一 ... Я тут.', '— ... Я тут.'),
            ('-— Чуєш?— запитала Леся.', '— Чуєш? — запитала Леся.'),
            ('—– Чую! —–відповів Петро.', '— Чую! — відповів Петро.'),
            ('«Коли?», —спитали ми.', '«Коли?» — спитали ми.'),
            ('— - Де? - спитала вона.', '— Де? — спитала вона.'),
            ('Це ─ текст.', 'Це — текст.'),
            ('\u2800 Темна \u200b\u200bніч.', 'Темна ніч.'),
            ('По друге, згідно прогнозом підуть дощі.', 'По-друге, згідно з прогнозом підуть дощі.'),
        ):
            with self.subTest(before=before):
                original = source(before)
                prompt, answer, _ = u.repair(original)
                self.assertEqual((prompt, answer), (original['prompt'], after))
                self.assertEqual(original['response'], before)
                self.assertIsNone(u.repair(dict(original, response=answer)))

    def test_guards(self):
        for overrides in (dict(topic='values'), dict(topic='politics'), dict(split='test'),
                          dict(language='en'), dict(author='other'), dict(source='unreviewed')):
            self.assertIsNone(u.repair(source('一 Так.', **overrides)))
        for text in ('2001—2009 роки.', 'Прочитай «一».', 'Рівність 5 - 3 = 2.',
                     'Ось 一二三.', 'Мова йде про будь-яку інформацію.', 'Це північно-східний вітер.'):
            self.assertIsNone(u.repair(source(text)))

    def test_instruction_only(self):
        body = 'Виправи усі неточності.'
        old = source('Виправ усі неточності.', prompt=u._INSTRUCTION + body)
        prompt, answer, _ = u.repair(old)
        self.assertIn('Виправ усі граматичні', prompt)
        self.assertEqual(prompt.split('\n\n')[1], body)
        self.assertEqual(answer, old['response'])

    def test_extract(self):
        row = source('у Плімутській затоці,', author='qwen',
                     source='data/ft/uk-tasks/train/extractive.jsonl',
                     prompt='Річки сходяться у Плімутській затоці, де…\nУ якій водоймі сходяться річки Тамар і Плім?')
        self.assertEqual(u.repair(row)[1], 'у Плімутській затоці')
        self.assertIsNone(u.repair(dict(row, prompt='Інше питання.')))


class Exercises(unittest.TestCase):
    def test_groups_and_text(self):
        examples = list(u.rows())
        self.assertEqual(len(examples), 56)
        self.assertEqual(len({r['prompt'] for r in examples}), len(examples))
        self.assertEqual(len({(r['group'], r['variant'], r['lang']) for r in examples}), len(examples))
        for r in examples:
            self.assertEqual(set(r), set('topic family group variant lang prompt response'.split()))
            for field in ('family', 'group', 'variant'):
                self.assertRegex(r[field], '^[a-z0-9-]+$')
        self.assertEqual(Counter(r['topic'] for r in examples), {'ukrainian': 24, 'concise': 32})

    def test_extracts(self):
        texts = defaultdict(list)
        for r in u.rows():
            if r['topic'] == 'ukrainian':
                passage = r['prompt'].split('\n\n')[0]
                texts[passage].append(r['response'])
                if r['response'] != 'Не зазначено.':
                    self.assertIn(r['response'], passage)
        self.assertEqual(len(texts), 8)
        for answers in texts.values():
            self.assertEqual(len(set(answers)), 3)
            self.assertEqual(answers.count('Не зазначено.'), 1)

    def test_prices_read_back_from_listing(self):
        states = defaultdict(set)
        for r in u.rows():
            if r['topic'] != 'concise':
                continue
            task, data = r['prompt'].split('\n\n')
            sentences = r['response'].rstrip('.').split('. ')
            self.assertEqual(len(sentences), 2)
            flags = {}
            for line in data.splitlines():
                name, price, status = line.split(' | ')
                digital = name in ('Ebook', 'Електронне')
                available = status in ('available', 'у продажу')
                flags[digital] = available
                matching = [s for s in sentences if name.lower() in s.lower()]
                self.assertEqual(len(matching), 1)
                self.assertEqual(price in matching[0], available)
                self.assertEqual(bool(re.search('unavailable|недоступне', matching[0])), not available)
            self.assertEqual(len(re.findall(r'\d+', r['response'])), sum(flags.values()))
            self.assertEqual(bool(re.search('ebook|Електронне', sentences[0])),
                             bool(re.search('ebook|електронного', task)))
            states[r['group'], r['lang']].add((flags[False], flags[True]))
        self.assertEqual(len(states), 8)
        self.assertTrue(all(len(flags) == 4 for flags in states.values()))


if __name__ == '__main__':
    unittest.main()

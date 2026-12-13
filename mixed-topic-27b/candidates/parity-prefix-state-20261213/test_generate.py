#!/usr/bin/env python3
"""Read-only synthetic adversarial tests of derived public parity supervision."""
import copy
import json
import os
import unittest
from pathlib import Path
from generate import derive

SOURCE=Path(os.environ.get('LAB_TRAIN_PARITY_SOURCE', str(Path(__file__).resolve().parent.parent/'parity-counterfactual-20261213'/'train-candidates.jsonl')))
ROWS=[json.loads(s) for s in SOURCE.read_text().splitlines()]

class PrefixSourceTests(unittest.TestCase):
    def test_counts_exact_prefix_and_translation(self):
        x=derive(ROWS)
        self.assertEqual((len(x),len({r['bits'] for r in x}),len({r['source_group_id'] for r in x})),(384,384,96))
        self.assertTrue(all(r['prefix_parity'][-1]==(r['bits'].count('1')%2) for r in x))
        self.assertEqual({r['split'] for r in x},{'train'})
    def test_wrong_source_count(self):
        a=copy.deepcopy(ROWS);a[0]['count']+=1
        with self.assertRaises(ValueError): derive(a)
    def test_wrong_bilingual_label(self):
        a=copy.deepcopy(ROWS);a[1]['answer']='парна' if a[1]['answer']=='непарна' else 'непарна'
        with self.assertRaises(ValueError): derive(a)
    def test_duplicate_id(self):
        a=copy.deepcopy(ROWS);a[1]['id']=a[0]['id']
        with self.assertRaises(ValueError): derive(a)
    def test_missing_member(self):
        with self.assertRaises(ValueError): derive(ROWS[:-1])
    def test_nontrain(self):
        a=copy.deepcopy(ROWS);a[1]['split']='test'
        with self.assertRaises(ValueError): derive(a)
    def test_illegal_bit(self):
        a=copy.deepcopy(ROWS);a[0]['bits']='X'+a[0]['bits'][1:]
        with self.assertRaises(ValueError): derive(a)
    def test_mispaired_language(self):
        a=copy.deepcopy(ROWS);a[1]['bits']='0'*len(a[1]['bits']);a[1]['count']=0;a[1]['parity']='even';a[1]['answer']='парна'
        with self.assertRaises(ValueError): derive(a)

if __name__=='__main__':unittest.main()

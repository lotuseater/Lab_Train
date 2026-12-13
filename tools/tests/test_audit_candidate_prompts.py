#!/usr/bin/env python3
"""Offline negative controls for read-only public candidate census."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import audit_candidate_prompts as A

class CandidateCensusTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        (self.root/'candidates').mkdir()
        (self.root/'mixed-topic-27b/candidates').mkdir(parents=True)

    def file(self,rel,lines):
        p=self.root/rel;p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' if isinstance(x,dict) else x for x in lines))
        return p

    def test_empty_is_explicit_and_not_a_qualified_pack(self):
        x=A.audit(self.root)
        self.assertEqual((x['file_count'],x['rows'],x['semantic_equivalence'],x['candidate_admission']),
                         (0,0,'not_checked','not_granted'))

    def test_prompt_and_messages_and_utf8(self):
        self.file('candidates/a/x.jsonl',[{'id':'a','prompt':'Привіт A'}])
        self.file('mixed-topic-27b/candidates/b/y.jsonl',[{'id':'b','messages':[{'role':'user','content':'hello B'}, {'role':'assistant','content':'B'}]}])
        x=A.audit(self.root)
        self.assertEqual((x['rows'],x['file_count'],x['distinct_normalized_prompt_strings']), (2,2,2))
        self.assertEqual([f['path'] for f in x['files']],sorted(f['path'] for f in x['files']))

    def test_case_whitespace_and_unicode_normalized_collision(self):
        self.file('candidates/a/a.jsonl',[{'id':'row1','prompt':'Ａ  B\n C'}])
        self.file('candidates/b/b.jsonl',[{'id':'row2','prompt':'a b c'}])
        x=A.audit(self.root)
        self.assertEqual((x['rows'],x['distinct_normalized_prompt_strings'],x['exact_normalized_prompt_collisions']), (2,1,1))
        self.assertEqual(len(x['collision_examples']),1)
        self.assertNotIn('prompt',x['collision_examples'][0]['other'])
        self.assertEqual(A.main(['--root',str(self.root),'--fail-on-collision']),3)

    def test_same_id_different_prompt_remains_a_collision(self):
        self.file('candidates/a/x.jsonl',[{'id':'same','prompt':'first'}, {'id':'same','prompt':'second'}])
        x=A.audit(self.root)
        self.assertEqual(x['duplicate_row_ids'],1)
        self.assertEqual(x['exact_normalized_prompt_collisions'],0)

    def test_original_replacement_source_id_is_not_a_new_question_id(self):
        self.file('candidates/a/source.jsonl',[{'source_id':'L1-train-0','prompt':'A symbolic replacement'}])
        x=A.audit(self.root)
        self.assertEqual((x['rows'],x['identity_field_counts']['source_id'],x['distinct_row_id_strings']),(1,1,1))

    def test_duplicate_json_key_rejected(self):
        self.file('candidates/a/x.jsonl',['{"id":"a","id":"b","prompt":"x"}\n'])
        with self.assertRaisesRegex(A.AuditError,'DUPLICATE_JSON_KEY'):
            A.audit(self.root)

    def test_nonfinite_and_invalid_json_rejected(self):
        for row in ['{"id":"a","prompt":"x","n":NaN}\n', '{"id":"a","prompt":"x","n":1e999}\n', '{\n']:
            path=self.file('candidates/a/x.jsonl',[row])
            with self.assertRaises(A.AuditError):A.audit(self.root)
            path.unlink()

    def test_unpaired_surrogate_prompt_refused_without_traceback(self):
        self.file('candidates/a/x.jsonl',['{"id":"a","prompt":"\\ud800"}\n'])
        with self.assertRaisesRegex(A.AuditError,'INVALID_PROMPT_UTF8'): A.audit(self.root)

    def test_unpaired_surrogate_id_refused(self):
        self.file('candidates/a/x.jsonl',['{"id":"\\ud800","prompt":"ok"}\n'])
        with self.assertRaisesRegex(A.AuditError,'INVALID_ROW_ID'):A.audit(self.root)

    def test_oversize_line_and_file_rejected(self):
        self.file('candidates/a/x.jsonl',[{'id':'a','prompt':'x'*A.MAX_LINE}])
        with self.assertRaisesRegex(A.AuditError,'LINE_TOO_LARGE'):A.audit(self.root)
        with mock.patch.object(A,'MAX_FILE',1):
            with self.assertRaisesRegex(A.AuditError,'FILE_TOO_LARGE'):A.audit(self.root)

    def test_symlinked_jsonl_rejected(self):
        target=self.root/'other.jsonl';target.write_text('{"id":"a","prompt":"a"}\n')
        (self.root/'candidates/link.jsonl').symlink_to(target)
        with self.assertRaisesRegex(A.AuditError,'SYMLINK_REFUSED'):A.audit(self.root)

    def test_missing_user_prompt_and_final_newline_rejected(self):
        path=self.file('candidates/a/x.jsonl',[{'id':'a','messages':[{'role':'assistant','content':'A'}]}])
        with self.assertRaisesRegex(A.AuditError,'INVALID_PROMPT'):A.audit(self.root)
        path.write_text('{"id":"a","prompt":"ok"}')
        with self.assertRaisesRegex(A.AuditError,'MISSING_FINAL_NEWLINE'):A.audit(self.root)

    def test_invalid_id_and_root_refused(self):
        self.file('candidates/a/x.jsonl',[{'id':'oops\nnew','prompt':'x'}])
        with self.assertRaisesRegex(A.AuditError,'INVALID_ROW_ID'):A.audit(self.root)
        with self.assertRaisesRegex(A.AuditError,'ROOT_UNSAFE'):A.audit(self.root/'nonexistent')

if __name__=='__main__':unittest.main(verbosity=2)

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

    def scoped(self):
        chat='candidates/temporal-evidence-v2/train-endpoints.jsonl'
        side='candidates/temporal-evidence-v2/evidence-endpoints.jsonl'
        self.file(chat,[{'id':'te-000001-en','group_id':'te-000001',
                         'messages':[{'role':'user','content':'What is observed?'},
                                     {'role':'assistant','content':'unknown'}]}])
        derived=self.file(side,[{'group_id':'te-000001',
                                'source_ids':['te-000001-en'],'prefix':[{'worlds':2}]}])
        import hashlib
        sha=hashlib.sha256(derived.read_bytes()).hexdigest()
        return chat,side,sha

    def test_scoped_chat_and_hash_bound_nonchat_evidence(self):
        chat,side,sha=self.scoped()
        scope=A.explicit_scope('candidates/temporal-evidence-v2',
                              ['train-endpoints.jsonl'],['evidence-endpoints.jsonl='+sha])
        r=A.audit(self.root,scope)
        self.assertEqual((r['rows'],r['file_count'],r['derived_nonchat_rows'],
                          r['classified_file_count'],r['all_jsonl_classified']), (1,1,1,2,True))
        self.assertEqual(r['scope'],'complete_explicit_candidate_dir_inventory')
        self.assertEqual([x['path'] for x in r['files']],[chat])
        self.assertEqual([x['path'] for x in r['derived_nonchat_files']],[side])
        self.assertNotIn('unknown',str(r['derived_nonchat_files']))
        self.assertEqual(r['candidate_admission'],'not_granted')
        self.assertEqual(A.main(['--root',str(self.root),'--candidate-dir',
                                 'candidates/temporal-evidence-v2',
                                 '--chat-file','train-endpoints.jsonl',
                                 '--derived-file','evidence-endpoints.jsonl='+sha]),0)

    def test_scope_remains_complete_and_rejects_extra_unknown_jsonl(self):
        self.scoped()
        self.file('candidates/temporal-evidence-v2/extra.jsonl',
                  [{'id':'extra','prompt':'This cannot be silently skipped'}])
        import hashlib
        p=self.root/'candidates/temporal-evidence-v2/evidence-endpoints.jsonl'
        sha=hashlib.sha256(p.read_bytes()).hexdigest()
        scope=A.explicit_scope('candidates/temporal-evidence-v2',
                              ['train-endpoints.jsonl'],['evidence-endpoints.jsonl='+sha])
        with self.assertRaisesRegex(A.AuditError,'UNCLASSIFIED_JSONL'):
            A.audit(self.root,scope)

    def test_derived_pin_mismatch_and_malformed_selected_chat(self):
        self.scoped()
        scope=A.explicit_scope('candidates/temporal-evidence-v2',
                              ['train-endpoints.jsonl'],['evidence-endpoints.jsonl='+'0'*64])
        with self.assertRaisesRegex(A.AuditError,'DERIVED_SHA256_MISMATCH'):
            A.audit(self.root,scope)
        p=self.root/'candidates/temporal-evidence-v2/train-endpoints.jsonl'
        p.write_text('{"group_id":"te-000001","prefix":[]}\\n')
        import hashlib
        side=self.root/'candidates/temporal-evidence-v2/evidence-endpoints.jsonl'
        valid=A.explicit_scope('candidates/temporal-evidence-v2',
                              ['train-endpoints.jsonl'],
                              ['evidence-endpoints.jsonl='+hashlib.sha256(side.read_bytes()).hexdigest()])
        with self.assertRaisesRegex(A.AuditError,'INVALID_ROW_ID'):
            A.audit(self.root,valid)

    def test_derived_cannot_mask_a_chat_row_or_lack_group(self):
        chat,side,sha=self.scoped()
        p=self.root/side
        p.write_text('{"group_id":"te-000001","id":"chat-1","prompt":"hidden"}\\n')
        import hashlib
        valid=A.explicit_scope('candidates/temporal-evidence-v2',
                              ['train-endpoints.jsonl'],
                              ['evidence-endpoints.jsonl='+hashlib.sha256(p.read_bytes()).hexdigest()])
        with self.assertRaisesRegex(A.AuditError,'DERIVED_NOT_NONCHAT'):
            A.audit(self.root,valid)
        p.write_text('{"source_ids":["te-000001-en"],"prefix":[]}\\n')
        valid=A.explicit_scope('candidates/temporal-evidence-v2',
                              ['train-endpoints.jsonl'],
                              ['evidence-endpoints.jsonl='+hashlib.sha256(p.read_bytes()).hexdigest()])
        with self.assertRaisesRegex(A.AuditError,'DERIVED_NOT_NONCHAT'):
            A.audit(self.root,valid)

    def test_scope_invalid_paths_duplicates_and_missing(self):
        with self.assertRaisesRegex(A.AuditError,'INVALID_CANDIDATE_DIR'):
            A.explicit_scope('../outside',['train.jsonl'],[])
        for args in [(['train.jsonl','train.jsonl'],[]),
                     (['train.jsonl'],['train.jsonl='+'a'*64]),
                     (['../x.jsonl'],[])]:
            with self.assertRaises(A.AuditError):
                A.explicit_scope('candidates/x',args[0],args[1])
        with self.assertRaisesRegex(A.AuditError,'SCOPE_REQUIRES_CANDIDATE_DIR'):
            A.explicit_scope(None,['train.jsonl'],[])
        with self.assertRaisesRegex(A.AuditError,'INVALID_SCOPE_COUNT'):
            A.explicit_scope('candidates/x',[],[])
        with self.assertRaisesRegex(A.AuditError,'CANDIDATE_DIR_MISSING'):
            A.audit(self.root,A.explicit_scope('candidates/missing',['train.jsonl'],[]))
        self.scoped()
        with self.assertRaisesRegex(A.AuditError,'SELECTED_JSONL_MISSING'):
            A.audit(self.root,A.explicit_scope('candidates/temporal-evidence-v2',
                                              ['other.jsonl'],['evidence-endpoints.jsonl='+'0'*64]))

    def test_scoped_symlink_nested_and_row_bound_refusals(self):
        chat,side,sha=self.scoped()
        scope=A.explicit_scope('candidates/temporal-evidence-v2',
                              ['train-endpoints.jsonl'],['evidence-endpoints.jsonl='+sha])
        folder=self.root/'candidates/temporal-evidence-v2'
        (folder/'link.jsonl').symlink_to(folder/'train-endpoints.jsonl')
        with self.assertRaisesRegex(A.AuditError,'SYMLINK_REFUSED'):
            A.audit(self.root,scope)
        (folder/'link.jsonl').unlink()
        nested=folder/'nested';nested.mkdir()
        self.file('candidates/temporal-evidence-v2/nested/surprise.jsonl',
                  [{'id':'bad','prompt':'unexpected nested file'}])
        with self.assertRaisesRegex(A.AuditError,'NESTED_JSONL_UNCLASSIFIED'):
            A.audit(self.root,scope)
        (nested/'surprise.jsonl').unlink();nested.rmdir()
        with mock.patch.object(A,'MAX_ROWS',1):
            with self.assertRaisesRegex(A.AuditError,'ROW_LIMIT'):
                A.audit(self.root,scope)

    def test_scope_preserves_legacy_no_flag_refusal(self):
        self.scoped()
        # A bare full checkout still refuses evidence as a candidate.
        with self.assertRaisesRegex(A.AuditError,'INVALID_ROW_ID'):
            A.audit(self.root)
        x=A.explicit_scope(None,[],[])
        self.assertIsNone(x)

    def test_derived_bad_json_and_missing_final_newline_refuse(self):
        self.scoped()
        side=self.root/'candidates/temporal-evidence-v2/evidence-endpoints.jsonl'
        import hashlib
        for bad,reason in [('{"group_id":"ok","group_id":"other"}\\n','DUPLICATE_JSON_KEY'),
                           ('{"group_id":"ok"}','MISSING_FINAL_NEWLINE'),
                           ('{"group_id":"ok","n":NaN}\\n','NONFINITE_JSON')]:
            side.write_text(bad)
            pin=hashlib.sha256(side.read_bytes()).hexdigest()
            scope=A.explicit_scope('candidates/temporal-evidence-v2',
                                  ['train-endpoints.jsonl'],
                                  ['evidence-endpoints.jsonl='+pin])
            with self.assertRaisesRegex(A.AuditError,reason):
                A.audit(self.root,scope)

if __name__=='__main__':unittest.main(verbosity=2)

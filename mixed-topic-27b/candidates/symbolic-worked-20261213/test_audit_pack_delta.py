import copy
import hashlib
import json
import struct
import tempfile
import unittest
from pathlib import Path
import audit_pack_delta as a


def write_jsonl(path, rows):
    raw = b''.join((json.dumps(row, ensure_ascii=False)+'\n').encode() for row in rows)
    path.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def manifest(author, counts, target_tokens, tokens):
    allowed = ['program', 'other'] + ([a.AUTHOR] if author else [])
    return {'format':'ft-format-v1','seq_len':16,'seed':0,'pad_id':0,'template':'chat',
            'tokenizer':{'sha256':'t','config_sha256':'c','vocab_size':100},
            'authors':{'allowed':allowed,'field':'author','default':'other','counts':counts},
            'config':{'template':{'kind':'chat'},'splits':['train'],'authors':{'allowed':allowed}},
            'splits':{'train':{'authors':counts,'records_read':2,'records_packed':2,'dropped_empty':0,
                               'dropped_too_long':0,'boundary_tokens':0,'sequences':1,'tokens':tokens,
                               'target_tokens':target_tokens}}}


def pack(folder, worked):
    train=folder/'train'; train.mkdir(parents=True)
    ts = [7,8,9,10,11] if worked else [7,8,10,11]
    bits = [0,0,1,1,0] if worked else [0,0,1,0]
    ts += [20,21,22]; bits += [0,1,0]
    n=5 if worked else 4
    write_jsonl(train/'records.jsonl',[{'seq':0,'records':[{'id':'x','start':0,'len':n,'targets':2 if worked else 1},
                                                           {'id':'y','start':n,'len':3,'targets':1}]}])
    (train/'tokens.u32.bin').write_bytes(struct.pack('<16I',*(ts+[0]*(16-len(ts)))))
    (train/'targets.u8.bin').write_bytes(bytes(bits+[0]*(16-len(bits))))
    return manifest(worked,{a.AUTHOR if worked else 'program':1,'other':1},3 if worked else 2,len(ts))


class Audit(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); self.old=self.root/'old'; self.new=self.root/'new'
        self.m0=pack(self.old,False); self.m1=pack(self.new,True)
        self.ids={'x','y'}; self.changed={'x':('symbolic','en')}

    def compare(self):
        a.check_manifests(self.m0,self.m1,2,1)
        return a.compare(self.ids,self.changed,a.records(self.old,self.m0),a.records(self.new,self.m1),1)

    def test_pass(self):
        self.assertEqual(self.compare()['all'],{'records':1,'old_tokens':4,'new_tokens':5,'old_targets':1,'new_targets':2})

    def test_unrelated_token(self):
        p=self.new/'train/tokens.u32.bin'; raw=bytearray(p.read_bytes()); raw[4*6]=99; p.write_bytes(raw)
        with self.assertRaisesRegex(ValueError,'unrelated packed record'): self.compare()

    def test_prefix(self):
        p=self.new/'train/tokens.u32.bin'; raw=bytearray(p.read_bytes()); raw[0]=99; p.write_bytes(raw)
        with self.assertRaisesRegex(ValueError,'replacement context'): self.compare()

    def test_mask(self):
        p=self.new/'train/targets.u8.bin'; raw=bytearray(p.read_bytes()); raw[3]=0; p.write_bytes(raw)
        with self.assertRaisesRegex(ValueError,'target count mismatch'): self.compare()

    def test_padding_target(self):
        p=self.new/'train/targets.u8.bin'; raw=bytearray(p.read_bytes()); raw[15]=1; p.write_bytes(raw)
        with self.assertRaisesRegex(ValueError,'outside indexed'): self.compare()

    def test_allowlist(self):
        self.m1['authors']['allowed'].append('unrelated')
        with self.assertRaisesRegex(ValueError,'allowlist'): self.compare()

    def test_tokenizer(self):
        self.m1['tokenizer']['sha256']='different'
        with self.assertRaisesRegex(ValueError,'tokenizer changed'): self.compare()

    def test_missing_record(self):
        self.ids.add('missing')
        with self.assertRaisesRegex(ValueError,'record ID set'): self.compare()

    def test_original_mask_pin(self):
        with self.assertRaisesRegex(ValueError,'original candidate target census'):
            a.compare(self.ids,self.changed,a.records(self.old,self.m0),a.records(self.new,self.m1),9)

    def test_selected(self):
        c={'source':'s','source_id':'sid','prompt':'p','topic':'math','original_answer':'a','original_trace':'trace','worked_response':'worked','schema':'v','source_blob':'b','parameter_key':'k','family':'symbolic','lang':'en'}
        old={'id':'x','source':'s','source_id':'sid','author':'program','prompt':'p','topic':'math','response':'a'}
        new=dict(old,author=a.AUTHOR,response='worked',worked_target_provenance={'schema':'v','source_blob':'b','source_id':'sid','parameter_key':'k','original_author':'program','original_target_encoding':'old_bare_answer','original_response':'a'})
        other={'id':'y','response':'unrelated'}; p=self.root/'s0'; q=self.root/'s1'
        h0=write_jsonl(p,[old,other]); h1=write_jsonl(q,[new,other])
        self.assertEqual(a.selected_delta(p,q,{('s','sid'):c},h0,h1),(self.ids,self.changed))
        h1=write_jsonl(q,[new,dict(other,response='changed')])
        with self.assertRaisesRegex(ValueError,'unrelated selected'): a.selected_delta(p,q,{('s','sid'):c},h0,h1)


if __name__=='__main__': unittest.main()

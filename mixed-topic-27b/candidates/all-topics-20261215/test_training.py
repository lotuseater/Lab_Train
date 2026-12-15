"""Exercise the receipt comparator using temporary fixtures only. No job or publication."""
import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import verify_training as v


class ExposureChecks(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        plan=json.loads(v.RELEASE.read_bytes())['plan']
        self.plan=plan
        topics={k:dict(draws=n,distinct=n,supervised_tokens=plan['projected_assistant_tokens'][k])
                for k,n in plan['projected_draws'].items()}
        identity=dict(schema='direct27b-restart.v1',model=v.MODEL,mask=v.MASK,pack=v.PIN,seed=0,
                      optimizer='native-adamw',rate=2e-5,updates=3600,topics=plan['topic_weights'],
                      topic_list=plan['topics'].split(','))
        q,r=divmod(sum(plan['projected_assistant_tokens'].values()),3600)
        self.data=dict(identity=identity,completed_updates=3600,resumed_at_update=0,verdict='PASS',
                       export={'checkpoint':'fixture'},checkpoint={'files':{'manifest.json':{'sha256':'fixture'}}},
                       topics=topics,steps=[dict(step=i+1,targets=q+(i<r)) for i in range(3600)])

    def run_check(self,wrong_hash=False):
        raw=json.dumps(self.data).encode()
        (self.root/'training-manifest.json').write_bytes(raw)
        doc=dict(self.data,artifact=dict(root='execution',path='outputs/training-manifest.json'),
                 sha256='bad' if wrong_hash else v.digest(raw))
        (self.root/'training-receipt.json').write_text(json.dumps(doc))
        return v.verify(self.root)

    def test_nominal_and_restart(self):
        self.assertEqual(self.run_check()['supervised_tokens'],2522369)
        self.data.update(resumed_at_update=300,steps=self.data['steps'][300:])
        self.assertEqual(self.run_check()['resumed_at_update'],300)

    def test_hash(self):
        with self.assertRaisesRegex(ValueError,'hash mismatch'):
            self.run_check(True)

    def test_missing_politics(self):
        self.data['topics'].pop('politics')
        with self.assertRaisesRegex(ValueError,'missing or unexpected'):
            self.run_check()

    def test_same_total_but_wrong_mix(self):
        self.data['topics']['probability']['supervised_tokens']+=1
        self.data['topics']['logic']['supervised_tokens']-=1
        with self.assertRaisesRegex(ValueError,'supervised_tokens mismatch'):
            self.run_check()

    def test_duplicate(self):
        self.data['topics']['values']['distinct']-=1
        with self.assertRaisesRegex(ValueError,'distinct mismatch'):
            self.run_check()

    def test_pack_identity(self):
        self.data['identity']['pack']='previous'
        with self.assertRaisesRegex(ValueError,'pack'):
            self.run_check()

    def test_order(self):
        self.data['identity']['topic_list'].reverse()
        with self.assertRaisesRegex(ValueError,'topic_list'):
            self.run_check()

    def test_incomplete(self):
        self.data['completed_updates']=3599
        with self.assertRaisesRegex(ValueError,'incomplete'):
            self.run_check()

    def test_steps(self):
        self.data['steps'].pop()
        with self.assertRaisesRegex(ValueError,'update counters'):
            self.run_check()

    def test_target_reconciliation(self):
        self.data['steps'][2]['targets']-=1
        with self.assertRaisesRegex(ValueError,'target counts'):
            self.run_check()

    def test_export(self):
        self.data['export']['checkpoint']='wrong'
        with self.assertRaisesRegex(ValueError,'export'):
            self.run_check()


if __name__=='__main__':
    unittest.main()

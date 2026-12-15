"""Offline integration test against the actual 21-topic release. No Lab or network writes."""
from pathlib import Path
import hashlib, json, os, shutil, subprocess, sys, tempfile

HERE = Path(__file__).resolve().parent
REL = HERE / 'release'
NAME = 'edu27-multitopic-1215-s0'


def test_handoff(lab, via_cpu=False):
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        home = root / 'home'
        commands = home / '.local/bin'
        commands.mkdir(parents=True)
        store = home / 'store'
        store.mkdir()
        fake = root / 'lab'
        manifest = Path('results/mixed-topic-27b/pack-1215/manifest.json')
        reader = Path('tools/lab-jobs/blocks/kinds/direct27b/code/pack_input.py')
        plan = fake / 'tools/lab-coord/plan/PLAN.tsv'
        ledger = plan.with_name('SUBMITS.tsv')
        header = 'name\tfingerprint\towner\tids\tat\n'
        goals = fake / 'tools/lab-coord/lead-gather/goals.tsv'
        goals.parent.mkdir(parents=True)
        goals.write_text('# tools-first-proof-only\t27B training rows\n')
        helper = fake / 'tools/lab-helper/pod-run.sh'
        helper.parent.mkdir(parents=True)
        helper.write_text('''#!/bin/bash
set -euo pipefail
[[ "$1" == --name && "$2" == edu27-pack-read-1215 && "$3" == --pod && "$4" == lab-cpu ]]
while [[ "$1" != -- ]]; do shift; done
shift
HOME="$HOME/pod" "$@" | tail -12 | cut -c1-200
''')
        for file in [fake / manifest, fake / reader, plan]:
            file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(lab/reader,fake/reader)
        shutil.copyfile(REL/'manifest.json',fake/manifest)
        pin = hashlib.sha256((fake/manifest).read_bytes()).hexdigest()
        plan.write_text('id\tkind\targs\n')
        ledger.write_text(header)
        subprocess.run(['git','init','-q'],cwd=fake,check=True)
        subprocess.run(['git','add',str(manifest),str(plan),str(ledger)],cwd=fake,check=True)
        subprocess.run(['git','-c','user.name=Test','-c','user.email=test@example.invalid',
                        'commit','-qm','local test only'],cwd=fake,check=True)
        (commands/'mc').write_text('''#!/bin/bash
set -eu
f="$HOME/store/$(basename "${!#}")"
case "$1" in
stat) if [[ ! -e "$f" ]]; then echo '{"error":{"cause":{"message":"Object does not exist"}}}'; exit 1; fi ;;
cp) cp --no-clobber "$3" "$f";;
cat) cat "$f";;
*) exit 2;;
esac
''')
        (commands/'labctl').write_text('''#!/bin/bash
set -eu
if [[ "$1 $2" == "job result" ]]; then
  [[ "$*" == "job result edu27-multitopic-1215-s0 --format json" ]]
  cat "$HOME/observed"
  exit 2
fi
echo "$*" >> "$HOME/requests"
if [[ -f "$HOME/fail" ]]; then exit 7; fi
''')
        for tool in commands.iterdir():
            tool.chmod(0o700)
        env = dict(HOME=str(home), PATH=str(commands)+':/usr/bin:/bin')
        def run(folder,*argv,fail=None):
            proc = subprocess.run([sys.executable,'-IB',folder/'handoff.py','--lab',fake,
                                   '--sha256',pin,*argv],cwd=root,env=env,capture_output=True,text=True)
            if fail:
                assert proc.returncode and fail in proc.stderr, proc.stderr
            else:
                assert not proc.returncode,proc.stderr
        pc=root/'pc'
        (pc/'release').mkdir(parents=True)
        for f in ['seal.py','weights.json','handoff.py']:
            shutil.copyfile(HERE/f,pc/f)
        for f in REL.glob('*.json'):
            shutil.copyfile(f,pc/'release'/f.name)
        submit=['--submit-published','--owner','test']
        run(pc,*submit,fail='training goal absent')
        goals.write_text('27B training rows\t6\tresults/sample\n')
        run(pc,*submit,fail='missing or unreadable')
        assert not list(store.iterdir())
        run(HERE,'--publish-only')
        assert len(list(store.iterdir()))==5 and not (home/'requests').exists()
        if via_cpu:
            pod = home/'pod'
            (pod/'.local/bin').mkdir(parents=True)
            (pod/'store').symlink_to(store)
            (commands/'mc').rename(pod/'.local/bin/mc')
            submit.extend(['--store-reader','lab-cpu'])
            run(pc,'--store-reader','lab-cpu',fail='only for --submit-published')
            original=helper.read_text()
            helper.write_text('echo stale-readback')
            run(pc,*submit,fail='missing or mismatched')
            helper.write_text(original)
        plan.write_text('id\tkind\targs\n'+NAME+'\tdirect27b\t{}\n')
        run(pc,*submit,fail='same identity')
        plan.write_text('id\tkind\targs\n')
        (store/'manifest.json').write_text('invalid')
        run(pc,*submit,fail='missing or mismatched' if via_cpu else 'conflicting store')
        assert (store/'manifest.json').read_text()=='invalid'
        shutil.copyfile(REL/'manifest.json',store/'manifest.json')
        run(pc,*submit)
        run(pc,*submit,fail='prior submit attempt')
        run(HERE,'--submit','--owner','test',fail='prior submit attempt')
        requests=(home/'requests').read_text().splitlines()
        assert len(requests)==1 and 'job submit '+NAME+' --kind direct27b' in requests[0]
        assert pin in requests[0] and 'updates=3600' in requests[0]
        assert '--goal 27B training rows --owner test --cause results/mixed-topic-27b/pack-1215/manifest.json:34 ' in requests[0]
        # A separate isolated HOME with the precise #94 pre-admission refusal.
        home2 = root/'refused'
        state = home2/'.local/state/learning-lab'/NAME
        state.mkdir(parents=True)
        for relative in ['.local/bin','store'] + (['pod'] if via_cpu else []):
            path = home2/relative
            path.parent.mkdir(exist_ok=True)
            path.symlink_to(home/relative)
        env['HOME']=str(home2)
        attempt=state/'attempt.json'
        correction=state/'correction-BAD-GOAL.json'
        owner='astra-overseer-1212'
        fix=[*submit,'--correct-bad-goal','m-261215-051157-ddb7cb']
        fix[fix.index('test')]=owner
        command=json.loads((home/'.local/state/learning-lab'/NAME/'attempt.json').read_bytes())['command']
        command[command.index('--owner')+1]=owner
        old=command.copy()
        old[old.index('--goal')+1]='27B multitopic education rerun'
        old[old.index('--cause')+1]=('User-requested replacement mix for card:434, '
                                     'same model, mask and updates, explicit per-topic draws')
        raw=json.dumps(dict(job=NAME,manifest=pin,command=old)).encode()
        attempt.write_bytes(raw+b' ')
        run(pc,*fix,fail='unrecognized original attempt')
        attempt.write_bytes(raw)
        run(pc,*submit,fail='prior submit attempt')
        run(pc,*fix,'--owner','another',fail='only goal and cause')
        ledger.write_text(header + NAME+'\t'+'0'*64+'\ttest\t'+NAME+'\t2026-12-15\n')
        run(pc,*fix,fail='uncommitted admission ledger')
        def commit_ledger():
            subprocess.run(['git','-c','user.name=Test','-c','user.email=test@example.invalid',
                            'commit','-qam','test ledger'],cwd=fake,check=True)
        commit_ledger()
        run(pc,*fix,fail='existing or unreadable SUBMITS')
        ledger.write_text(header)
        commit_ledger()
        evidence=home2/'observed'
        result=dict(schema='lab.result.v1',name=NAME,ok=False,error=dict(code='NOT_FOUND'),
                    observation=dict(sources=dict(hub=dict(status='available'))),
                    execution=dict(rows=[],total=0,truncated=False))
        for change in [dict(ok=True),dict(name='other-job'),dict(error=dict(code='HUB_UNAVAILABLE')),
                       dict(execution=dict(rows=[dict(job=NAME)],total=1,truncated=False)),
                       dict(observation=dict(sources=dict(hub=dict(status='partial'))))]:
            evidence.write_text(json.dumps({**result,**change}))
            run(pc,*fix,fail='no conclusive native NOT_FOUND')
        assert not correction.exists() and not (home2/'requests').exists()
        evidence.write_text(json.dumps(result))
        if via_cpu:
            (home2/'fail').touch()
        run(pc,*fix,fail='exit status 7' if via_cpu else None)
        run(pc,*fix,fail='correction already recorded')
        run(pc,*submit,fail='correction already recorded')
        assert attempt.read_bytes()==raw
        assert json.loads(correction.read_bytes())==dict(
            job=NAME,manifest=pin,command=command,refusal=fix[-1],
            original_sha256=hashlib.sha256(raw).hexdigest(),
            not_found_sha256=hashlib.sha256(evidence.read_bytes()).hexdigest())
        assert (home2/'requests').read_text().splitlines()==[' '.join(command[1:])]
        print('PASS: split publication, readback, replay checks and one refusal-bound correction')


if __name__ == '__main__':
    test_handoff(Path(sys.argv[1]).resolve(), '--cpu-fixture' in sys.argv)

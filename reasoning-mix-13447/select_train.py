"""Materialize one fresh reader bank without exposing alternative fits as splits."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

source = Path(__file__).resolve().parent


def select(position, facts, rules):
    if position=='auto':
        position = 'original' if rules=='varied' else 'rotated'
    return f"m{int(position=='rotated')}{int(facts=='varied')}{int(rules=='varied')}"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('output',type=Path,help='new directory')
    cli.add_argument('--position',choices=['auto','original','rotated'],default='auto')
    cli.add_argument('--facts',choices=['plain','varied'],default='plain')
    cli.add_argument('--rules',choices=['plain','varied'],default='plain')
    opts = cli.parse_args()
    arm = select(opts.position,opts.facts,opts.rules)
    if opts.output.exists():
        cli.error('output already exists')
    pins = {p:h for h,p in (line.split() for line in (source/'SHA256SUMS').read_text().splitlines())}
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable,source/'build.py'],cwd=tmp,check=True)
        bank = {}
        hashes = {}
        for split in ('train','plain','cross','rotate','both','transfer'):
            name = (arm+'_fit' if split=='train' else split)+'.jsonl.gz'
            data = (Path(tmp)/name).read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            if pins[name]!=digest:
                raise ValueError(f'bank pin mismatch for {name}')
            hashes[split] = digest
            bank[split] = data
    opts.output.mkdir()
    for split,data in bank.items():
        (opts.output/(split+'.jsonl.gz')).write_bytes(data)
    (opts.output/'selection.json').write_text(json.dumps({'arm':arm,'sha256':hashes},indent=2)+'\n')
    print(arm)


if __name__=='__main__':
    main()

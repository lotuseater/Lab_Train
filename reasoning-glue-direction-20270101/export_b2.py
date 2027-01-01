"""Export the two train-only alternatives in the formal B2 input format."""
import gzip
import hashlib
import json
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parent
pins = {name: sha for sha, name in
        (line.split() for line in (root / 'SHA256SUMS').read_text().splitlines())}

for bank in ('train', 'varied'):
    source = root / (bank + '.jsonl.gz')
    if hashlib.sha256(source.read_bytes()).hexdigest() != pins[source.name]:
        raise ValueError(f'changed source {bank}')
    rows = []
    with gzip.open(source, 'rt', encoding='utf8') as f:
        for line in f:
            row = json.loads(line)
            world = 'direction429-' + row['world']
            row.update(id=f"{world}/{row['reverse']}/{row['view']}",
                       group_id=world, world_id=world, split='train', subject='logic',
                       question_end=len(row['prompt'].encode()),
                       answer='true' if row['entailed'] else 'unknown')
            row['prompt'] += {'en': '\nAnswer:', 'uk': '\nВідповідь:'}[row['language']]
            rows.append(json.dumps(row, ensure_ascii=False, sort_keys=True) + '\n')
    dest = root / 'b2' / bank
    dest.mkdir(parents=True, exist_ok=True)
    packed = subprocess.run(['gzip', '-n', '-9', '-c'], check=True,
                            input=''.join(rows).encode(), stdout=subprocess.PIPE)
    (dest / 'train.jsonl.gz').write_bytes(packed.stdout)

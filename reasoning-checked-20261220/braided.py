#!/usr/bin/env python3
"""Bilingual matched rule withdrawals. The public split adds redundant cycles."""
from hashlib import sha256
from itertools import product
import json


def ordered(seq, key):
    """A repeatable shuffle independent of the Python random implementation."""
    return sorted(seq, key=lambda x: sha256(f'{key}/{x}'.encode()).digest())


def groups():
    # Two paths of length n start at a common fixed switch. At depth j we
    # may exchange the two incoming wires without changing any switch value.
    # Keep distinct unordered prefixes and never reuse a signed path pair.
    seen = set()
    for loops, n, j in [(False, 4, 3), (False, 5, 3), (False, 5, 4), (True, 5, 3)]:
        bits = list(product((0, 1), repeat=n))
        for anchor, target in product((0, 1), repeat=2):
            key = f'braid-{int(loops)}-{n}-{j}-{anchor}-{target}'
            pairs = ((a, b) for a, b in product(bits, repeat=2)
                     if a[-1] == target and a[j-2] == b[j-2] and a[:j-1] < b[:j-1])
            count = 0
            for a, b in ordered(pairs, key):
                # Both straight and crossed forms have a distinguished target path.
                forms = {(loops, anchor, a, b),
                         (loops, anchor, b[:j-1]+a[j-1:], a[:j-1]+b[j-1:])}
                if forms & seen:
                    continue
                seen.update(forms)
                count += 1
                yield f'{key}-{count}', loops, n, j, (anchor,) + a + b
                if count == 12:
                    break
            if count != 12:
                raise ValueError(f'Insufficient distinct paths for {key}')


def render(uk, names, bits, edges, drop, path, alternatives):
    clauses = []
    for number, (u, v) in enumerate(edges, 1):
        same = bits[u] == bits[v]
        if uk:
            relation = 'однаковий стан' if same else 'протилежні стани'
            clauses.append(f'{number}. {names[u]} і {names[v]} мають {relation}.')
        else:
            relation = 'the same state' if same else 'opposite states'
            clauses.append(f'{number}. {names[u]} and {names[v]} have {relation}.')
    rules = ' '.join(clauses)
    anchor, target = names[0], names[path[-1]]
    state = bits[path[-1]]
    labels = ', '.join(sorted(names))
    chain = ' → '.join(f'{names[u]}={bits[u]}' for u in path)
    numbers = ', '.join(str(edges.index(edge)+1) for edge in zip(path, path[1:]))
    values = '0, 1' if alternatives else str(state)
    if uk:
        prompt = (f'Порядок перемикачів: {labels}. 0 означає «вимкнено», 1 означає «увімкнено». '
                  f'{anchor} = {bits[0]}. {rules} Перелічіть усі можливі стани {target} до та '
                  f'після вилучення лише правила {drop}. Обґрунтуйте обидві відповіді.')
        proof = f'За правилами {numbers} маємо {chain}. '
        if alternatives:
            proof += (f'Після вилучення правила {drop} цільова частина ланцюга від’єднана. '
                      f'Зміна всіх її станів на протилежні зберігає решту умов. '
                      f'Два допустимі набори у вказаному порядку: {alternatives}.')
        else:
            proof += f'Правило {drop} не входить у цей ланцюг, тому висновок зберігається.'
        answer = proof + f' Відповідь: до {{{state}}}, після {{{values}}}.'
    else:
        prompt = (f'Switch order: {labels}. 0 means off and 1 means on. '
                  f'{anchor} = {bits[0]}. {rules} Give all possible states of {target} before '
                  f'and after deleting only rule {drop}. Justify both.')
        proof = f'Rules {numbers} imply {chain}. '
        if alternatives:
            proof += (f'Deleting rule {drop} disconnects the target component. '
                      f'Flipping every switch in that component preserves the remaining rules. '
                      f'Two valid assignments in the stated order are {alternatives}.')
        else:
            proof += f'Rule {drop} is outside this chain, so the conclusion still holds.'
        answer = proof + f' Answer: before {{{state}}}, after {{{values}}}.'
    return prompt, answer


def rows():
    for group, loops, n, j, bits in groups():
        names = ordered('ABCDEFGHIJK'[:len(bits)], group)
        paths = [[0] + list(range(i+1, i+n+1)) for i in (0, n)]
        # Both deletion candidates are interior, strictly before the exchange.
        cut = ordered(range(2, j), group+'/cut')[0]
        positions = ordered(range(2*n + 2*loops), group+'/rules')
        for crossed in (0, 1):
            # Number by destination. Only two rules change when we exchange
            # the sources at depth j, and neither is a removable rule.
            edges = [(paths[i ^ crossed][k-1] if k == j else p[k-1], p[k])
                     for i, p in enumerate(paths) for k in range(1, n+1)]
            if loops:
                # One redundant triangle at the far end of each branch.
                edges.extend((p[-3], p[-1]) for p in paths)
            edges = [edges[k] for k in positions]
            path = paths[crossed][:j] + paths[0][j:]
            target = bits[path[-1]]
            for side in (0, 1):
                branch = paths[side]
                drop = edges.index((branch[cut-1], branch[cut])) + 1
                free = (side == crossed)
                variant = ('crossed' if crossed else 'straight') + ('-right' if side else '-left')
                for language in ('en', 'uk'):
                    alternatives = ''
                    if free:
                        detached = set(path[cut:])
                        states = [''.join(str(bits[u] ^ (flip & (u in detached)))
                                          for u in sorted(range(len(bits)), key=names.__getitem__))
                                  for flip in (0, 1)]
                        alternatives = (' і ' if language == 'uk' else ' and ').join(states)
                    prompt, answer = render(language == 'uk', names, bits, edges, drop, path, alternatives)
                    yield dict(id=f'{group}-{variant}-{language}', group_id=group,
                               problem=prompt, answer=answer, language=language, topic='logic',
                               family='braided-loops' if loops else 'braided-paths', variant=variant,
                               query='rule-withdrawal', order=0,
                               answer_exact={'before': [target], 'after': [0, 1] if free else [target]},
                               split='public_dev' if loops else 'train_candidate')


if __name__ == '__main__':
    for row in rows():
        print(json.dumps(row, ensure_ascii=False, sort_keys=True))

#!/usr/bin/env python3
"""Exact bilingual worked rule-withdrawal candidate; no external inputs."""
from itertools import islice, permutations, product
import json

RULE = {
    "implies": ("If {x} is on, {y} must be on.", "Якщо {x} увімкнено, то {y} теж має бути увімкнено."),
    "same": ("{x} and {y} have the same state.", "{x} і {y} мають однаковий стан."),
    "different": ("{x} and {y} have opposite states.", "{x} і {y} мають протилежні стани."),
}

def satisfied(rule, state):
    kind, x, y = rule
    a, b = state[x], state[y]
    if kind == "same":
        return a == b
    if kind == "different":
        return a != b
    if kind == "implies":
        return not a or b
    raise ValueError(kind)

def rows():
    train_families = ("implication", "equality", "anchored-leaf", "target-leaves", "forked-chain", "cross-link")
    dev_families = ("alternating", "branch-parity", "loop-parity")
    families = (*train_families[:2], dev_families[0], *train_families[2:], *dev_families[1:])
    for family, n, start in product(families, range(4, 8), (0, 1)):
        for cut in range(n-2):
            group = f"withdraw-{family}-{n}-{start}-{cut}"
            extras = []
            if family == "implication":
                edges = [("implies", i, i+1) if start else ("implies", i+1, i) for i in range(n-1)]
                planted = [start]*n
            elif family == "equality":
                edges = [("same", i, i+1) for i in range(n-1)]
                planted = [start]*n
            elif family == "alternating":
                edges = [("different", i, i+1) for i in range(n-1)]
                planted = [start ^ (i%2) for i in range(n)]
            else:
                planted = [start]
                for i in range(n-1):
                    if family in dev_families:
                        flip = (i%2 == 0) if family == "branch-parity" else ((i+cut)%4 != 0)
                    else:
                        flip = (i+n+cut)%3 == 0
                    planted.append(planted[-1] ^ int(flip))
                edges = [("different" if planted[i]!=planted[i+1] else "same", i, i+1) for i in range(n-1)]
                branches = {"anchored-leaf": [cut], "target-leaves": [n-1,n-2], "forked-chain": [cut,n], "cross-link": [0,n-1,n+1],
                            "branch-parity": [cut,cut+1], "loop-parity": [n-1,n,n+1]}[family]
                for j,parent in enumerate(branches,n):
                    flip = (j+n+cut)%2
                    planted.append(planted[parent] ^ flip)
                    extras.append(("different" if flip else "same", parent,j))
                if family in ("cross-link", "loop-parity"):
                    extras.append(("different" if planted[n-1]!=planted[n+2] else "same",n-1,n+2))
            target_index = n-1
            target = planted[target_index]
            n_variables = len(planted)
            for bridge, order, lang in product((False, True), (0, 1), ("en", "uk")):
                # Same rule count. The extra fact either bridges the cut or lies completely past it.
                x = 0 if bridge else n-2
                last = ("different" if planted[x] != target else "same", x, n-1)
                rules = edges+extras+[last]
                perm = list(range(len(rules)))
                if order:
                    perm.reverse()
                drop = perm.index(cut)+1
                models = [v for v in product((0,1), repeat=n_variables) if v[0] == start]
                before = [v for v in models if all(satisfied(r,v) for r in rules)]
                after = [v for v in models if all(k == cut or satisfied(r,v) for k,r in enumerate(rules))]
                assert len(before) == 1 and before[0][target_index] == target
                values = sorted({v[target_index] for v in after})
                assert values == ([target] if bridge else [0,1])
                for index, labels in enumerate(islice(permutations("ABCDEFGHIJK"[:n_variables]),8)):
                    l = 0 if lang == "en" else 1
                    clauses = []
                    for position, k in enumerate(perm, 1):
                        kind, u, v = rules[k]
                        clauses.append(f"{position}. " + RULE[kind][l].format(x=labels[u],y=labels[v]))
                    text = " ".join(clauses)
                    every = "".join(map(str,before[0]))
                    witnesses = [next("".join(map(str,v)) for v in after if v[target_index] == a) for a in values]
                    val = ", ".join(map(str,values))
                    if l == 0:
                        prompt = f"Switch order: {', '.join(labels)}. 0 means off and 1 means on. {labels[0]} = {start}. {text} Give all possible states of {labels[target_index]} before and after deleting only rule {drop}. Justify both."
                        proof = f"The original {'chain fixes' if not extras else 'rules fix'} the switches in order to {every}, so the target is {target}. "
                        proof += ((f"The remaining rule relating {labels[0]} and {labels[target_index]} still fixes the target at {target}.") if bridge else
                                  f"Both states are possible after deletion: {witnesses[0]} and {witnesses[1]} each obey every remaining rule in the stated switch order.")
                        answer = proof + f" Answer: before {{{target}}}; after {{{val}}}."
                    else:
                        prompt = f"Порядок перемикачів: {', '.join(labels)}. 0 означає «вимкнено», 1 означає «увімкнено». {labels[0]} = {start}. {text} Перелічіть усі можливі стани {labels[target_index]} до та після вилучення лише правила {drop}. Обґрунтуйте обидві відповіді."
                        proof = f"{'Початковий ланцюг задає' if not extras else 'Початкові правила задають'} стани {every} у вказаному порядку, тому стан {'останнього' if not extras else 'цільового'} перемикача дорівнює {target}. "
                        proof += ((f"Правило, яке пов’язує {labels[0]} і {labels[target_index]}, досі фіксує цей стан: {target}.") if bridge else
                                  f"Після вилучення обидва стани можливі: набори {witnesses[0]} і {witnesses[1]} задовольняють решту правил у вказаному порядку.")
                        answer = proof + f" Відповідь: до {{{target}}}; після {{{val}}}."
                    yield dict(id=f"{group}-{int(bridge)}-{order}-{lang}-{index}",group_id=group,problem=prompt,answer=answer,
                        language=lang,topic="logic",family=family,variant="bridge" if bridge else "local-control",
                        query="rule-withdrawal",answer_exact={"before":[target],"after":values},order=order,
                        split="public_dev" if family in dev_families else "train_candidate")

if __name__ == "__main__":
    for row in rows():
        print(json.dumps(row, ensure_ascii=False, sort_keys=True))

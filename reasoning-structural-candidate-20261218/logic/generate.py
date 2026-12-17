#!/usr/bin/env python3
"""Exact bilingual worked rule-withdrawal candidate; no external inputs."""
from itertools import permutations, product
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
    for family, n, start in product(("implication", "equality", "alternating"), range(4, 8), (0, 1)):
        for cut in range(n-2):
            group = f"withdraw-{family}-{n}-{start}-{cut}"
            if family == "implication":
                edges = [("implies", i, i+1) if start else ("implies", i+1, i) for i in range(n-1)]
            elif family == "equality":
                edges = [("same", i, i+1) for i in range(n-1)]
            else:
                edges = [("different", i, i+1) for i in range(n-1)]
            target = start ^ ((n-1) % 2) if family == "alternating" else start
            for bridge, order, lang in product((False, True), (0, 1), ("en", "uk")):
                # Same rule count. The extra fact either bridges the cut or lies completely past it.
                x = 0 if bridge else n-2
                last = ("different" if family == "alternating" and (n-1-x)%2 else "same", x, n-1)
                rules = edges+[last]
                perm = list(range(len(rules)))
                if order:
                    perm.reverse()
                drop = perm.index(cut)+1
                models = [v for v in product((0,1), repeat=n) if v[0] == start]
                before = [v for v in models if all(satisfied(r,v) for r in rules)]
                after = [v for v in models if all(k == cut or satisfied(r,v) for k,r in enumerate(rules))]
                assert len(before) == 1 and before[0][-1] == target
                values = sorted({v[-1] for v in after})
                assert values == ([target] if bridge else [0,1])
                for index, labels in enumerate(list(permutations("ABCDEFG"[:n]))[:8]):
                    l = 0 if lang == "en" else 1
                    clauses = []
                    for position, k in enumerate(perm, 1):
                        kind, u, v = rules[k]
                        clauses.append(f"{position}. " + RULE[kind][l].format(x=labels[u],y=labels[v]))
                    text = " ".join(clauses)
                    every = "".join(map(str,before[0]))
                    witnesses = [next("".join(map(str,v)) for v in after if v[-1] == a) for a in values]
                    val = ", ".join(map(str,values))
                    if l == 0:
                        prompt = f"Switch order: {', '.join(labels)}. 0 means off and 1 means on. {labels[0]} = {start}. {text} Give all possible states of {labels[-1]} before and after deleting only rule {drop}. Justify both."
                        proof = f"The original chain fixes the switches in order to {every}, so the target is {target}. "
                        proof += ((f"The remaining rule relating {labels[0]} and {labels[-1]} still fixes the target at {target}.") if bridge else
                                  f"Both states are possible after deletion: {witnesses[0]} and {witnesses[1]} each obey every remaining rule in the stated switch order.")
                        answer = proof + f" Answer: before {{{target}}}; after {{{val}}}."
                    else:
                        prompt = f"Порядок перемикачів: {', '.join(labels)}. 0 означає «вимкнено», 1 означає «увімкнено». {labels[0]} = {start}. {text} Перелічіть усі можливі стани {labels[-1]} до та після вилучення лише правила {drop}. Обґрунтуйте обидві відповіді."
                        proof = f"Початковий ланцюг задає стани {every} у вказаному порядку, тому стан останнього перемикача дорівнює {target}. "
                        proof += ((f"Правило, яке пов’язує {labels[0]} і {labels[-1]}, досі фіксує цей стан: {target}.") if bridge else
                                  f"Після вилучення обидва стани можливі: набори {witnesses[0]} і {witnesses[1]} задовольняють решту правил у вказаному порядку.")
                        answer = proof + f" Відповідь: до {{{target}}}; після {{{val}}}."
                    yield dict(id=f"{group}-{int(bridge)}-{order}-{lang}-{index}",group_id=group,problem=prompt,answer=answer,
                        language=lang,topic="logic",family=family,variant="bridge" if bridge else "local-control",
                        query="rule-withdrawal",answer_exact={"before":[target],"after":values},order=order,
                        split="public_dev" if family=="alternating" else "train_candidate")

if __name__ == "__main__":
    for row in rows():
        print(json.dumps(row, ensure_ascii=False, sort_keys=True))

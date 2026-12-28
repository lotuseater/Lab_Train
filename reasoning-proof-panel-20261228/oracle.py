"""Two independent verdict algorithms for consistent signed rules."""

from functools import lru_cache


def minimum_rounds(facts, rules):
    reached = {fact: (0, ()) for fact in facts}
    depth = 0
    while True:
        added = {head: (depth + 1, body) for body, head in rules
                 if head not in reached and all(value in reached for value in body)}
        if not added:
            return reached
        reached.update(added)
        depth += 1


def clausal_verdict(facts, rules):
    """Look for Boolean models under each query assignment using CNF/DPLL."""
    clauses = tuple((fact,) for fact in facts) + tuple(
        tuple(-value for value in body) + (head,) for body, head in rules
    )

    @lru_cache(maxsize=None)
    def satisfiable(pending):
        while pending:
            if () in pending:
                return False
            shortest = min(pending, key=len)
            literal = shortest[0]
            positive = tuple(tuple(x for x in clause if x != -literal)
                             for clause in pending if literal not in clause)
            if len(shortest) != 1:
                negative = tuple(tuple(x for x in clause if x != literal)
                                 for clause in pending if -literal not in clause)
                return satisfiable(positive) or satisfiable(negative)
            pending = positive
        return True

    can_have = satisfiable(((1,),) + clauses)
    can_lack = satisfiable(((-1,),) + clauses)
    satisfiable.cache_clear()
    if not (can_have or can_lack):
        raise ValueError("inconsistent world")
    return 2 if can_have and can_lack else 0 if can_have else 1


def audit(facts, rules, expected, depth):
    rounds = minimum_rounds(facts, rules)
    if any(-value in rounds for value in rounds):
        raise ValueError("inconsistent closure")
    answer = 0 if 1 in rounds else 1 if -1 in rounds else 2
    if answer != expected or answer != clausal_verdict(facts, rules):
        raise ValueError(f"oracle disagreement: {answer=} {expected=}")
    if answer != 2 and rounds[1 if answer == 0 else -1][0] != depth:
        raise ValueError(f"minimum proof depth differs from {depth}")
    return rounds, answer

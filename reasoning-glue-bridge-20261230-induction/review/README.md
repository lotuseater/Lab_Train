# Independent review checks (evaluation only)

Written by the review agent, sharing no code with generate.py. Keys and these checkers stay evaluation-only:
never import them into a learner or a training route.

**induction_oracle.py** reads each panel's prompt bindings (`X=v`), evaluates the key's prefix code with its own
semantics (difference first minus second, material implication, independent events with union 1-(1-a)(1-b) and
implication 1-a(1-b)) and, for every prefix-worded prompt, reads the tree from the English itself. It also checks
that prefix, mixed and tagged share code and answer in each world, that the swap keeps the letters and changes the
answer, and that each binding is used exactly once.

    cd reasoning-glue-bridge-20261230-induction
    python3 review/induction_oracle.py confirm cross long mixed
    # 30 Dec: agree 1728/1728, English tree = code 432/432, all world checks 432/432
    python3 review/induction_oracle.py --reverse confirm cross long mixed
    # negative control (difference and implication reversed in all three domains): must disagree; 30 Dec: 1,548 of 1,728

**overlap_check.py** (from the Lab_Train root, with mixed-topic-27b/replay-21topic-logic-bridge-20261230 and the three
glue-bridge folders checked out): the 1,790 bridge rows of #401 against every glue-bridge evaluation input.

    python3 reasoning-glue-bridge-20261230-induction/review/overlap_check.py
    # 30 Dec: induction, names and native dev panels 0/0/0; challenge shares only the Boolean preamble (13-word runs);
    # dev 27/432 share a training row's tree with renamed letters and values (README promises only disjoint names)

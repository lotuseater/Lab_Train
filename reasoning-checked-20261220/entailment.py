"""Original bilingual three-way entailment problems. Only a middle wiring changes per triplet."""
from random import Random

LABELS = ("__PROVED__", "__DISPROVED__", "__UNKNOWN__")


def group(number, dev):
    rng = Random(20261220 + number + 1000 * dev)
    depth = 3 if dev else 2
    letters = list("ABCDEFGHIJKLMNO"[:3 * (depth + 2)])
    rng.shuffle(letters)
    anchors, gates = letters[:3], letters[3:6]
    paths = [letters[j::3] for j in range(6, 9)]
    goal = number % 2
    target = paths[0][-1]
    observed = [rng.randrange(2) for _ in anchors]
    inactive = rng.randrange(3)
    trigger = [v ^ int(i == inactive) for i, v in enumerate(observed)]
    signs = [[rng.randrange(2) for _ in path] for path in paths]
    # Two live wires must disagree after the first link. The third is unconstrained.
    bits = [0, 1]
    rng.shuffle(bits)
    output = [rng.randrange(2) if i == inactive else bits.pop() ^ signs[i][0] for i in range(3)]
    order = list(range(len(letters)))
    rng.shuffle(order)
    shifts = [0, 1, 2]
    rng.shuffle(shifts)
    split = "public_dev" if dev else "train_candidate"
    group_id = f"entailment-{split}-{number:03d}"

    for variant, shift in enumerate(shifts):
        facts = [f"{x}={v}" for x, v in zip(anchors, observed)]
        rules = [f"{x}={v} ⇒ {y}={w}" for x, v, y, w in zip(anchors, trigger, gates, output)]
        links, models = [], [dict(zip(anchors, observed)) for _ in range(2)]
        for i, y in enumerate(gates):
            j = (i + shift) % 3
            for free, model in enumerate(models):
                model[y] = free if i == inactive else output[i]
            for step, z in enumerate(paths[j]):
                sign = signs[i][0] if step == 0 else signs[j][step]
                links.append(f"{y} ⊕ {z}={sign}")
                for model in models:
                    model[z] = model[y] ^ sign
                y = z
        wire = (-shift) % 3
        undecided = wire == inactive
        label = LABELS[2 if undecided else int(models[0][target] != goal)]
        serial = ", ".join("".join(str(m[x]) for x in sorted(letters)) for m in models[:2 if undecided else 1])
        witness = "".join(sorted(letters)) + " = " + serial
        statements = facts + rules + sorted(links)
        premises = ". ".join(statements[i] for i in order)
        route = " → ".join([gates[wire]] + paths[0])
        for language in ("en", "uk"):
            if language == "en":
                intro = "Variables are bits. ⇒ is one-way implication. ⊕ is XOR."
                ask = ("Explain and end with __PROVED__ if true in every model, __DISPROVED__ if false "
                       "in every model, or __UNKNOWN__ if both are possible.")
                reason = (f"{facts[wire]} leaves {rules[wire]} inactive. Both values propagate along {route}. "
                          f"Two models: {witness}." if undecided else
                          f"{facts[wire]} activates {rules[wire]}. Along {route} this forces "
                          f"{target}={models[0][target]}. One model: {witness}.")
            else:
                intro = "Змінні мають значення 0 або 1. ⇒ означає односторонню імплікацію, ⊕ — виключне АБО."
                ask = ("Поясни й наприкінці вкажи __PROVED__, якщо гіпотеза істинна в усіх моделях, "
                       "__DISPROVED__, якщо хибна в усіх, або __UNKNOWN__, якщо можливі обидва варіанти.")
                reason = (f"За {facts[wire]} умова правила {rules[wire]} не виконується. Обидва значення "
                          f"можуть поширюватися вздовж {route}. Дві моделі: {witness}." if undecided else
                          f"За {facts[wire]} спрацьовує правило {rules[wire]}. Уздовж {route} одержуємо "
                          f"{target}={models[0][target]}. Одна модель: {witness}.")
            hypothesis = "Hypothesis" if language == "en" else "Гіпотеза"
            yield dict(id=f"{group_id}-{variant}-{language}", group_id=group_id, language=language,
                       split=split, topic="logic", family="conditional-entailment",
                       problem=f"{intro}\n{premises}.\n{hypothesis}: {target}={goal}. {ask}",
                       answer=f"{reason} {label}", answer_exact={"verdict": label})


def rows():
    for dev, count in ((False, 96), (True, 24)):
        for i in range(count):
            yield from group(i, dev)

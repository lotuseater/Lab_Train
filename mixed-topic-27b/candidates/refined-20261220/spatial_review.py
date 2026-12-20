"""Explicit angles and matched virtual park and display transformations."""
from random import Random

SOURCES = {
    "results/coordinator-20261114/takeover-20261121/programming-next/"
    "multitopic-books-inclusion/spatial-pack-r1/spatial.rows.jsonl",
    "results/coordinator-20261114/mixed-rerun-r1/eval-sets-r2/train/spatial-train.items.jsonl",
}

# Keep the two writers' phrasing variants distinct after making the angles explicit.
TURNS = {
    "Turn all the way around.": "Turn through half a circle (180°).",
    "Turn to the right.": "Turn 90° to the right.",
    "Turn to the left.": "Turn 90° to the left.",
    "Turn leftwards.": "Turn left by 90°.",
    "Turn rightwards.": "Turn right by 90°.",
    "Make a left turn.": "Make a 90° left turn.",
    "Make a right turn.": "Make a 90° right turn.",
    "Оберніться вправо.": "Оберніться на 90° праворуч.",
    "Оберніться вліво.": "Оберніться на 90° ліворуч.",
    "Поверніть праворуч.": "Поверніть праворуч на 90°.",
    "Поверніть ліворуч.": "Поверніть ліворуч на 90°.",
    "Зробіть поворот праворуч.": "Зробіть поворот на 90° праворуч.",
    "Зробіть поворот ліворуч.": "Зробіть поворот на 90° ліворуч.",
    "Поверніться у протилежний напрямок.": "Поверніться на 180°.",
}
LANGUAGE = {
    "У який напрямок компасу від вас він лежить?": "У якому напрямку від вас розташований маяк?",
    "У якому напрямку компасу від вас він знаходиться?": "У якому напрямку від вас він розташований?",
    "Який компасний напрямок від вас веде до нього?": "У якому напрямку від вас цей маяк?",
    "Йдіть вперед і пройдіть ": "Пройдіть уперед ",
}


def repair(r):
    if (r.get("topic") != "spatial" or r.get("split") != "train" or r.get("source") not in SOURCES
            or not r.get("source_id", "").startswith(("sp-train-orientation-", "sp-train-navigation-2-"))):
        return None
    text = r["prompt"]
    for edits in (TURNS, LANGUAGE):
        for old, new in edits.items():
            text = text.replace(old, new)
    if text != r["prompt"]:
        reason = "explicit-half-turn" if "all the way around" in r["prompt"] else "explicit-map-directions"
        return text, r["response"], reason


def _row(topic, family, k, variant, lang, prompt, response):
    return dict(topic=topic, family=family, group=f"{family}-{k:02d}", variant=variant,
                lang=lang, prompt=prompt, response=response)


def _routes():
    # All four variants share the same first two legs and total path length.
    rng = Random(48124)
    directions = {
        (1,0): ("east", "на схід"), (-1,0): ("west", "на захід"),
        (0,1): ("north", "на північ"), (0,-1): ("south", "на південь"),
    }
    for k, (a,b) in enumerate(rng.sample([(i,j) for i in range(3,20) for j in range(i+1,24)], 36)):
        first = rng.choice(tuple(directions))
        second = rng.choice([(first[1],first[0]), (-first[1],-first[0])])
        for turns, last in enumerate(directions):
            legs = [(a,first), (b,second), (a,last)]
            vectors = [(d*x, d*y) for d,(x,y) in legs]
            dx, dy = map(sum, zip(*vectors))
            for j, lang in enumerate(("en","uk")):
                uk = j == 1
                unit = "м" if uk else "m"
                route = ", ".join(f"{d} {unit} {directions[v][j]}" for d,v in legs)
                prompt = (f"У грі дрон летить над парком на сталій висоті. Маршрут має три ділянки — {route}. "
                          "Знайди довжину шляху та вектор переміщення в метрах. Додатні осі x та y спрямовано "
                          "відповідно на схід і на північ. Покажи суму векторів." if uk else
                          f"In a game, a drone flies three legs over a park at constant height. Its route is {route}. "
                          "Find the path length and displacement vector in metres. Positive x points east and "
                          "positive y points north. Show the vector sum.")
                work = " + ".join(map(str, vectors))
                result = f"L = {a} + {b} + {a} = {2*a+b} {unit}. Δ = {work} = ({dx}, {dy}) {unit}."
                yield _row("drone-navigation", "park-route-sum", k, f"leg-{turns}", lang, prompt, result)


def _displays():
    # One nonzero signed offset, one distinct nonzero pivot, all four turns.
    rng = Random(36584)
    for k, (a,b) in enumerate(rng.sample([(i,j) for i in range(1,11) for j in range(i+1,15)], 36)):
        x, y = rng.choice([(a,b), (b,a)])
        x *= rng.choice((-1,1))
        y *= rng.choice((-1,1))
        cx, cy = rng.choice(range(1,9)), rng.choice(range(-9,0))
        for angle, (u,v) in ((90,(-y,x)), (180,(-x,-y)), (270,(y,-x)), (360,(x,y))):
            start = f"C = ({cx}, {cy}), P = ({cx+x}, {cy+y})"
            result = (f"P − C = ({x}, {y}). R({x}, {y}) = ({u}, {v}). "
                      f"P′ = C + ({u}, {v}) = ({cx+u}, {cy+v}).")
            for lang in ("uk","en"):
                prompt = (f"На екрані симулятора польоту вісь x спрямована праворуч, а вісь y — угору. {start}. "
                          f"Поверни позначку P навколо точки C на {angle}° проти годинникової стрілки. "
                          "Запиши вектор від центра до позначки до й після повороту та нові координати P′."
                          if lang == "uk" else
                          f"On a flight simulator display, x points right and y points up. {start}. "
                          f"Rotate marker P about point C by {angle}° counterclockwise. "
                          "Give the vector from the centre to the marker before and after rotation and the new coordinates P′.")
                yield _row("flight-simulation", "pivot-turns", k, f"turn-{angle}", lang, prompt, result)


def rows():
    yield from _routes()
    yield from _displays()

"""Bilingual text exercises on connected components after clipping."""
from hashlib import sha256


def components(mask, diagonal):
    left = set(mask)
    sizes = []
    while left:
        todo = [left.pop()]
        n = 0
        while todo:
            x, y = todo.pop()
            n += 1
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx and dy and not diagonal:
                        continue
                    point = (x+dx, y+dy)
                    if point in left:
                        left.remove(point)
                        todo.append(point)
        sizes.append(n)
    return sorted(sizes, reverse=True)


def puzzles():
    # Force equal visible area in both directions. The puzzle cannot be
    # solved from the number of visible marks alone.
    width, height = 6, 5
    cells = [(x, y) for x in range(width) for y in range(height)]
    for i in range(5000):
        bits = int.from_bytes(sha256(f"clipped-grid-{i}".encode()).digest(), "big")
        mask = {p for j,p in enumerate(cells) if bits >> j & 1}
        dx, dy = ((1,0), (0,1), (1,-1), (1,1), (2,0), (0,2))[i%6]
        cases = []
        for sign in (1, -1):
            a, b = sign*dx, sign*dy
            visible = {(x+a, y+b) for x,y in mask if 0 <= x+a < width and 0 <= y+b < height}
            cases.append((a, b, visible, components(visible, False), components(visible, True)))
        first, second = cases
        if not (7 <= len(first[2]) == len(second[2]) < len(mask)):
            continue
        if any(edge == corner for _,_,_,edge,corner in cases):
            continue
        if first[3] == second[3] or first[4] == second[4]:
            continue
        board = "/".join("".join("#" if (x,y) in mask else "." for x in range(width))
                         for y in range(height))
        yield board, cases


def rows():
    for i, (board, cases) in zip(range(30), puzzles()):
        for j, (dx, dy, visible, edge, corner) in enumerate(cases):
            for mode, sizes, en, uk in (
                    ("sides", edge, "a side", "спільну сторону"),
                    ("corners", corner, "a side or a corner", "спільну сторону або вершину")):
                key = dict(topic="spatial", family="clipped-components",
                           group=f"clip-{i:02}", variant=f"move-{j}-{mode}")
                yield dict(**key, lang="en",
                    prompt=f"Grid {board} (rows from top to bottom). Shift all # cells by (dx, dy) = ({dx}, {dy}), "
                           "with positive x right and positive y down. Discard cells outside the original grid. "
                           f"Marks are neighbours if they share {en}. List the connected component sizes, largest first.",
                    response=f"{sizes}. Group the {len(visible)} surviving marks by chains of neighbours.")
                yield dict(**key, lang="uk",
                    prompt=f"Сітка {board} (рядки згори вниз). Зсунь усі клітинки з # на (dx, dy) = ({dx}, {dy}). "
                           "Додатний напрямок x — праворуч, y — униз. Відкинь клітинки, що вийшли за межі початкової сітки. "
                           f"Позначені клітинки сусідні, якщо мають {uk}. Запиши розміри зв’язних компонент від найбільшої до найменшої.",
                    response=f"{sizes}. Кількість видимих позначок — {len(visible)}. Об’єднуємо їх за ланцюжками сусідніх клітинок.")

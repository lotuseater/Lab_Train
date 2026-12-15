"""Original exercises, mapped to public chapter topics. No page text, exam or private bank data.

BM: Beard and McLain, Small Unmanned Aircraft, chapters 2, 3, 7, 8, 13.
SLJ: Stevens, Lewis and Johnson, Aircraft Control and Simulation, 3e, chapters 1–3.
The two labels refer to subject coverage. Nothing here claims to quote the books.
"""
from fractions import Fraction
import random


def examples():
    rng = random.Random(12152026)
    def pair(book, family, key, en, uk, ans_en, ans_uk):
        name = 'flight-' + family + '-' + key
        for lang, q, a in [('en',en,ans_en),('uk',uk,ans_uk)]:
            yield book, lang, q, a, name
    # The obstacle in each question is the convention, unit or assumption, not a large number.
    bm, slj = 'drone-navigation', 'flight-simulation'
    for x,y in rng.sample([(x,y) for x in range(3,29) for y in range(2,23) if x!=y],96):
        k=f'{x}-{y}'
        yield from pair(bm,'frames',k,
            f'A camera drone log uses north, east, down. A garden marker is at ({x}, −{y}, −2) m. Report east, north, up.',
            f'У журналі дрона з камерою координати позначки в саду дорівнюють ({x}, −{y}, −2) м у порядку «північ, схід, униз». Запиши їх у порядку «схід, північ, угору».',
            f'(−{y}, {x}, 2) m. Swap the horizontal components and reverse the vertical sign.',
            f'(−{y}, {x}, 2) м. Міняємо місцями горизонтальні складові й змінюємо знак вертикальної.')
        yield from pair(bm,'photogrammetry',k,
            f'In a rectified drone survey photo, {x*10} pixels span {y} m. What width does a 30-pixel flower bed represent at this scale?',
            f'На виправленому аерофотознімку з дрона відрізку завдовжки {y} м відповідають {x*10} пікселів. Яка ширина клумби, якщо на знімку вона займає 30 пікселів?',
            f'30 × {y}/{x*10} = {Fraction(3*y,x)} m, assuming uniform scale.',
            f'За сталого масштабу маємо 30 × {y}/{x*10} = {Fraction(3*y,x)} м.')
        yield from pair(bm,'sensors',k,
            f'On a stationary camera drone, a height logger reads {x} m on a reference at {y} m. If the bias is constant, what is the corrected value of a {x+7} m reading?',
            f'На нерухомому дроні з камерою висотомір показує {x} м на позначці {y} м. Яке значення відповідає показу {x+7} м за сталого зміщення?',
            f'The bias is {x-y} m. Subtract it from {x+7} m to get {y+7} m.',
            f'Зміщення дорівнює {x-y} м. Віднімаємо його від {x+7} м і отримуємо {y+7} м.')
        yield from pair(bm,'ground-track',k,
            f'A virtual drone moves east at {x} m/s through air moving north at {y} m/s. Give its ground velocity in (east, north) and its speed.',
            f'У симуляції дрон рухається відносно повітря на схід зі швидкістю {x} м/с. Повітря рухається на північ зі швидкістю {y} м/с. Які складові швидкості відносно землі в порядку «схід, північ» і який її модуль?',
            f'({x}, {y}) m/s. The components are perpendicular, so the speed is √{x*x+y*y} m/s.',
            f'({x}, {y}) м/с. Складові взаємно перпендикулярні, тож модуль швидкості дорівнює √{x*x+y*y} м/с.')
        yield from pair(bm,'map',k,
            f'A park survey drone flew {x} m north, {y} m east, then {x} m south. Distinguish route length from displacement.',
            f'Під час знімання парку дрон пролетів {x} м на північ, {y} м на схід і {x} м на південь. Які довжина маршруту й переміщення?',
            f'Path length {2*x+y} m. Displacement {y} m east because the north and south legs cancel.',
            f'Довжина маршруту — {2*x+y} м. Переміщення — {y} м на схід, бо рух на північ і на південь взаємно компенсується.')
        yield from pair(bm,'uncertainty',k,
            f'Two unbiased, independent drone map estimates of the same coordinate are {x} m and {y} m, with equal variance V. Give the average and its variance.',
            f'Дві незалежні незміщені оцінки однієї координати на карті з дрона становлять {x} м та {y} м. Дисперсія кожної дорівнює V. Знайди середнє та його дисперсію.',
            f'The mean is {Fraction(x+y,2)} m. Independence gives (V + V)/4 = V/2.',
            f'Середнє дорівнює {Fraction(x+y,2)} м. Через незалежність оцінок дисперсія середнього становить (V + V)/4 = V/2.')
        yield from pair(slj,'integration',k,
            f'In a flight simulator v(0) = {x} m/s and constant acceleration is 2 m/s². Over {y} s, by how much does one forward Euler position step underestimate displacement?',
            f'У симуляторі польоту v(0) = {x} м/с, стале прискорення дорівнює 2 м/с². На скільки один крок явного методу Ейлера за {y} с занижує переміщення?',
            f'Euler gives {x*y} m. The missing term is at²/2 = {y*y} m. Exact displacement is {x*y+y*y} m.',
            f'Метод Ейлера дає {x*y} м. Бракує доданка at²/2 = {y*y} м. Точне переміщення — {x*y+y*y} м.')
        yield from pair(slj,'perturbation',k,
            f'A simulator stores the deviation from a reference speed of {x} m/s. The simulated airspeed is {y} m/s. Is a negative deviation reverse motion? Give the deviation.',
            f'Симулятор зберігає відхилення швидкості від опорної величини {x} м/с. Модельована повітряна швидкість становить {y} м/с. Чи означає від’ємне відхилення рух назад? Обчисли відхилення.',
            f'No. The deviation is {y-x} m/s. Its sign tells us which side of the reference the speed lies on.',
            f'Ні. Відхилення становить {y-x} м/с. Знак показує, більша швидкість за опорну чи менша.')
        yield from pair(slj,'rotation',k,
            f'In a flight model, rotate the vector ({x}, {y}) by 90° counterclockwise in a fixed Cartesian plane. Does its length change?',
            f'У моделі польоту поверни вектор ({x}, {y}) на 90° проти годинникової стрілки в нерухомій декартовій площині. Чи зміниться довжина?',
            f'(−{y}, {x}). No, the squared length stays {x*x+y*y}.',
            f'(−{y}, {x}). Ні, квадрат довжини й далі дорівнює {x*x+y*y}.')
        yield from pair(slj,'linearization',k,
            f'An aircraft simulation uses the toy term f(v) = v². Linearize at v = {x} and give the exact residual at v = {y}.',
            f'У спрощеній моделі літака є доданок f(v) = v². Лінеаризуй його в точці v = {x} і знайди різницю між точним і наближеним значеннями при v = {y}.',
            f'L(v) = {x*x} + {2*x}(v − {x}). The residual f({y}) − L({y}) = ({y} − {x})² = {(x-y)**2}.',
            f'L(v) = {x*x} + {2*x}(v − {x}). Різниця f({y}) − L({y}) = ({y} − {x})² = {(x-y)**2}.')
        yield from pair(slj,'units',k,
            f'A simulated aircraft climbs uniformly from {x*100} m to {x*100+60*y} m in 2 minutes. Give the rate in m/s and explain the conversion.',
            f'У симуляції літак рівномірно набирає висоту від {x*100} м до {x*100+60*y} м за 2 хвилини. Обчисли швидкість набору висоти в м/с і поясни перетворення одиниць.',
            f'Altitude gain is {60*y} m over 120 s, hence {Fraction(y,2)} m/s.',
            f'Приріст висоти — {60*y} м за 120 с, отже, швидкість набору висоти становить {Fraction(y,2)} м/с.')
        yield from pair(slj,'sampling',k,
            f'An aircraft simulation writes {x} samples per second from t = 0 through t = {y} s, including both endpoints. A plot reports {x*y} samples. What went wrong?',
            f'Симулятор польоту записує дані з частотою {x} Гц від t = 0 до t = {y} с включно. На графіку вказано {x*y} відліків. У чому розбіжність?',
            f'{x*y} counts intervals. Both endpoints require {x*y+1} samples. The count alone cannot tell which sample was omitted.',
            f'{x*y} — це кількість інтервалів. З обома кінцями потрібно {x*y+1} відліків. За самою кількістю не визначити, якого саме відліку бракує.')
        yield from pair('spatial','diagram',k,
            f'In a map sketch, A = (0, 0), B = ({x}, 0), C = ({x}, {y}). Reflect C across line AB. Give the new point and the area of the reflected triangle.',
            f'На плані позначено A = (0, 0), B = ({x}, 0), C = ({x}, {y}). Відобрази C симетрично відносно прямої AB. Знайди координати нової точки та площу відображеного трикутника.',
            f'C′ = ({x}, −{y}). Reflection preserves area, so the result is {x} × {y}/2 = {Fraction(x*y,2)} square units.',
            f'C′ = ({x}, −{y}). Відображення зберігає площу, тому вона дорівнює {x} × {y}/2 = {Fraction(x*y,2)} кв. од.')

"""Original paired English/Ukrainian exercises. No files, network or model dependencies.

Each named family has N distinct problem statements per language. Keep both
translations in one split. Use independent challenge sets for generalization:
the samples within a family share a mathematical construction.
"""
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from math import comb, gcd
from random import Random
import re

N = 40


def uk_count(n, one, few, many):
    """Ukrainian nominative or inanimate accusative after an integer."""
    if 11 <= n % 100 <= 14:
        return many
    return one if n%10 == 1 else few if 2 <= n%10 <= 4 else many


def trim_repetition(answer):
    return re.sub(r'(?<![\d/×])(\d+/\d+) = \1(?![\d/])', r'\1', answer)


def ml(a,b,c,d):
    if min(a,b,c,d)<2:
        return
    inputs = uk_count(a,'вхід','входи','входів')
    hidden = uk_count(b,'прихований нейрон','приховані нейрони','прихованих нейронів')
    outputs = uk_count(c,'вихід','виходи','виходів')
    speakers = uk_count(a+b,'мовець','мовці','мовців')
    clips = uk_count(c,'запис','записи','записів')
    # The four counts are TP, FP, FN, TN, respectively.
    counts = f'TP={a}, FP={b}, FN={c}, TN={d}'
    if d%2:
        f1 = F(2*a,2*a+b+c)
        assert f1 == 2/(1/F(a,a+b)+1/F(a,a+c))
        yield ('metrics-f1',f'The confusion matrix gives {counts}. What is the positive-class F1 score?',
               f'F1 = 2TP/(2TP + FP + FN) = {2*a}/{2*a+b+c} = {f1}. The true negatives do not enter the score.',
               f'Матриця помилок дає {counts}. Яке значення F1 для позитивного класу?',
               f'F1 = 2TP/(2TP + FP + FN) = {2*a}/{2*a+b+c} = {f1}. Правильно визначені негативні приклади у формулу не входять.')
    else:
        yield ('metrics-precision-recall',f'For {counts}, what fraction of positive predictions are correct, and what fraction of actual positives are found?',
               f'Precision counts predicted positives in the denominator, {a}/{a+b} = {F(a,a+b)}. Recall uses actual positives, {a}/{a+c} = {F(a,a+c)}.',
               f'Маємо {counts}. Яка частка позитивних прогнозів правильна і яку частку всіх позитивних прикладів знайдено?',
               f'Для точності беремо всі позитивні прогнози, {a}/{a+b} = {F(a,a+b)}. Для повноти беремо всі фактично позитивні приклади, {a}/{a+c} = {F(a,a+c)}.')
    p = F(a,a+b)
    score = (c*(1-p)**2+d*p*p)/(c+d)
    assert score == F(c,c+d)*(1-F(c,c+d))+(p-F(c,c+d))**2
    yield ('brier-score',f'A forecaster assigns probability {p} to each event. There are {c} occurrences and {d} nonoccurrences. Find the mean squared error of these binary probabilities.',
           f'The squared errors are {(1-p)**2} for an occurrence and {p*p} otherwise. Their weighted mean is ({c} × {((1-p)**2)} + {d} × {p*p})/{c+d} = {score}.',
           f'Для кожної події прогнозують імовірність {p}. Подія відбулася у {c} випадках і не відбулася у {d}. Знайди середню квадратичну помилку прогнозів.',
           f'Квадрат помилки дорівнює {(1-p)**2}, якщо подія відбулася, і {p*p} в іншому разі. Зважене середнє дорівнює ({c} × {(1-p)**2} + {d} × {p*p})/{c+d} = {score}.')
    n,m=a+b,c+d
    u,v=abs(F(a,n)-F(1,4)),abs(F(c,m)-F(3,4))
    error=(n*u+m*v)/(n+m)
    assert error==F(abs(4*a-n)+abs(4*c-3*m),4*(n+m))
    yield ('calibration-ece',f'Two bins have mean predictions 1/4 and 3/4. Observed positives are {a} of {n} and {c} of {m}, respectively. Compute the sample-weighted expected calibration error using absolute gaps.',
           f'The two gaps are |1/4 − {a}/{n}| = {u} and |3/4 − {c}/{m}| = {v}. Weight by bin size to get ({n} × {u} + {m} × {v})/{n+m} = {error}.',
           f'У двох групах середні прогнозовані ймовірності дорівнюють 1/4 і 3/4. Позитивних прикладів відповідно {a} з {n} та {c} з {m}. Обчисли ECE як зважене за розмірами груп середнє абсолютних похибок калібрування.',
           f'Абсолютні похибки дорівнюють |1/4 − {a}/{n}| = {u} і |3/4 − {c}/{m}| = {v}. З урахуванням розмірів груп ECE = ({n} × {u} + {m} × {v})/{n+m} = {error}.')
    pos,neg=(1-p)*c,p*d
    i = (pos>neg)-(pos<neg)
    en,uk=[('Either choice has the same cost.','Обидва рішення рівноцінні.'),('Choose the negative class.','Вибери негативний клас.'),('Choose the positive class.','Вибери позитивний клас.')][i]
    yield ('cost-sensitive-decision',f'The posterior probability of a positive label is {p}. A false positive costs {c}, a false negative {d}, and correct decisions cost zero. Minimize expected cost.',
           f'Predicting positive costs (1 − {p}) × {c} = {pos} in expectation. Predicting negative costs {p} × {d} = {neg}. {en}',
           f'Апостеріорна ймовірність позитивного класу дорівнює {p}. Хибнопозитивний прогноз коштує {c}, хибнонегативний {d}, правильний нічого. Яке рішення мінімізує очікувані втрати?',
           f'Для позитивного прогнозу очікувані втрати становлять (1 − {p}) × {c} = {pos}, для негативного {p} × {d} = {neg}. {uk}')
    yield ('beta-bernoulli',f'A Bernoulli model has a Beta({a}, {b}) prior. After {c} successes and {d} failures, what probability should it give the next success?',
           f'The posterior is Beta({a+c}, {b+d}). Its mean, {a+c}/{a+b+c+d} = {F(a+c,a+b+c+d)}, is the posterior predictive probability.',
           f'Апріорний розподіл параметра Бернуллі — Beta({a}, {b}). Яка прогнозована ймовірність успіху в наступному випробуванні після {c} успіхів і {d} невдач?',
           f'Апостеріорний розподіл — Beta({a+c}, {b+d}). Його середнє {a+c}/{a+b+c+d} = {F(a+c,a+b+c+d)} і є прогнозованою ймовірністю.')
    x=a-b
    step=F(1,c+d)
    grad=c*(x-b)
    new=x-step*grad
    assert abs(new-b)<=abs(x-b)
    yield ('gradient-descent',f'For L(w) = {c}(w − {b})²/2, start at w = {x} and use learning rate {step}. Compute one gradient descent step.',
           f"The slope is L′(w) = {c}(w − {b}), so the gradient here is {grad}. The next weight is {x} − {step} × ({grad}) = {new}.",
           f'Для L(w) = {c}(w − {b})²/2 почни з w = {x}. Зроби один крок градієнтного спуску зі швидкістю навчання {step}.',
           f'Похідна L′(w) = {c}(w − {b}), тому градієнт у цій точці дорівнює {grad}. Нова вага дорівнює {x} − {step} × ({grad}) = {new}.')
    w=F(a*b,a*a+c)
    assert a*(a*w-b)+c*w==0
    yield ('ridge-regression',f'Minimize ({a}w − {b})² + {c}w² over real w. How does the penalty affect the solution?',
           f'Set the derivative to zero to get ({a*a} + {c})w = {a*b}. The positive quadratic coefficient makes w = {w} the unique minimum point, closer to zero than {F(b,a)} without the penalty.',
           f'Мінімізуй ({a}w − {b})² + {c}w² за дійсним w. Як впливає штраф на розв’язок?',
           f'Прирівнявши похідну до нуля, дістанемо ({a*a} + {c})w = {a*b}. Коефіцієнт при w² додатний, тому єдина точка мінімуму w = {w}. Вона ближча до нуля, ніж {F(b,a)} без штрафу.')
    g,h=a-b,c-d
    vel=F(g,2)+h
    yield ('optimizer-momentum',f'Use v_new = v/2 + gradient and w_new = w − v_new/4. For w = {a}, v = {g} and gradient {h}, give both new values.',
           f'First update the velocity, v_new = ({g})/2 + ({h}) = {vel}. Then w_new = {a} − ({vel})/4 = {a-vel/4}.',
           f'Нехай v_new = v/2 + градієнт, а w_new = w − v_new/4. Обчисли обидва нові значення для w = {a}, v = {g} і градієнта {h}.',
           f'Спочатку оновлюємо швидкість, v_new = ({g})/2 + ({h}) = {vel}. Тоді w_new = {a} − ({vel})/4 = {a-vel/4}.')
    r=F(min(3*b,5*a),5*a)
    assert (3*a*r)**2+(4*a*r)**2==min(3*b,5*a)**2
    yield ('gradient-clipping',f'Clip the vector ({3*a}, −{4*a}) to an L² norm of at most {3*b}, preserving its direction.',
           f'The original norm is {5*a}. Multiply by min(1, {3*b}/{5*a}) = {r} to get ({3*a*r}, {-4*a*r}).',
           f'Обмеж норму L² вектора ({3*a}, −{4*a}) значенням {3*b}, зберігши напрямок.',
           f'Початкова норма дорівнює {5*a}. Множимо вектор на min(1, {3*b}/{5*a}) = {r} й отримуємо ({3*a*r}, {-4*a*r}).')
    mean=F(a*c+b*d,a+b)
    yield ('batch-loss',f'Two batches contain {a} and {b} observations. Their mean losses are {c} and {d}. What is the mean loss per observation over both batches?',
           f'Combine the loss sums and divide by the total count. The result is ({a} × {c} + {b} × {d})/{a+b} = {mean}.',
           f'Розміри двох пакетів — {a} і {b}. Середні втрати в них дорівнюють {c} і {d} відповідно. Які середні втрати на один приклад в обох пакетах разом?',
           f'Суму втрат ділимо на загальну кількість прикладів. Маємо ({a} × {c} + {b} × {d})/{a+b} = {mean}.')
    yield ('attention',f'One attention head has scores ln({a}) and ln({b}) and scalar values {g} and {h}. What is the softmax-weighted output?',
           f'Exponentiation gives weights proportional to {a} and {b}. The normalized output is ({a} × ({g}) + {b} × ({h}))/{a+b} = {F(a*g+b*h,a+b)}.',
           f'Для однієї голови уваги оцінки дорівнюють ln({a}) і ln({b}), а скалярні значення — {g} і {h}. Обчисли вихід після зважування через softmax.',
           f'Після піднесення e до цих степенів ваги пропорційні {a} і {b}. Нормований результат дорівнює ({a} × ({g}) + {b} × ({h}))/{a+b} = {F(a*g+b*h,a+b)}.')
    yield ('dense-parameters',f'A fully connected network maps {a} inputs to {b} hidden units, then to {c} outputs. Count the trainable weights and biases for both layers. Each unit has one bias.',
           f'The first layer uses ({a} + 1) × {b} = {(a+1)*b} parameters. The second uses ({b} + 1) × {c} = {(b+1)*c}. The total is {(a+1)*b+(b+1)*c}.',
           f'Повнозв’язна мережа має {a} {inputs}, {b} {hidden} і {c} {outputs}. Порахуй усі ваги й зміщення двох шарів. Кожен нейрон має одне зміщення.',
           f'Кількість параметрів першого шару дорівнює ({a} + 1) × {b} = {(a+1)*b}, другого — ({b} + 1) × {c} = {(b+1)*c}. Разом {(a+1)*b+(b+1)*c}.')
    yield ('dropout',f'An activation of {c} survives dropout with probability {p}. Under inverted dropout, what are its nonzero training value and its expectation?',
           f'Scale by the reciprocal of the keep probability. The retained value is {c/p}, so the mean including zeros is {p} × {c/p} = {c}.',
           f'Активація зі значенням {c} зберігається після dropout з імовірністю {p}. Чому дорівнюють її ненульове значення та математичне сподівання за інвертованого dropout?',
           f'Ділимо на ймовірність збереження. Ненульове значення дорівнює {c/p}. З урахуванням нулів сподівання становить {p} × {c/p} = {c}.')
    yield ('perplexity',f'A language model assigns probabilities 1/{a+1} and 1/{(a+1)*b*b} to two successive observed tokens. Compute perplexity per token.',
           f'Take the reciprocal geometric mean of the probabilities. It equals √({a+1} × {(a+1)*b*b}) = {(a+1)*b}.',
           f'Мовна модель надає двом послідовним спостереженим токенам імовірності 1/{a+1} і 1/{(a+1)*b*b}. Обчисли перплексію на токен.',
           f'Беремо обернене значення середнього геометричного ймовірностей. Маємо √({a+1} × {(a+1)*b*b}) = {(a+1)*b}.')
    yield ('split-leakage',f'A dataset has {a+b} speakers and {c} clips per speaker. A test of unseen speakers must contain exactly {b} speakers. How many clips belong in each split, and how should they be assigned?',
           f'Assign entire speakers to a single split. Test has {b} × {c} = {b*c} clips and training has {a} × {c} = {a*c}. Randomly splitting clips could expose test voices during training.',
           f'У наборі даних {a+b} {speakers}, по {c} {clips} від кожного. Для тесту відклади записи рівно {b} нових мовців. Як поділити записи й скільки буде в кожній частині?',
           f'Усі записи одного мовця залишаємо в одній частині. Кількість записів у тесті дорівнює {b} × {c} = {b*c}, а в навчальній частині — {a} × {c} = {a*c}. За випадкового поділу записів модель могла б уже знати голоси з тесту.')
    y=int(d%2)
    yield ('logistic-gradient',f'For binary cross-entropy with a sigmoid output, the positive probability is {p}, the target is {y} and the input feature is {g}. The logit is wx + bias. Find the derivative with respect to w.',
           f'The derivative with respect to the logit is p − y. Multiplying by the feature gives ({p} − {y}) × ({g}) = {(p-y)*g}.',
           f'Для бінарної перехресної ентропії із сигмоїдою ймовірність позитивного класу дорівнює {p}, мітка — {y}, ознака x — {g}. Логіт дорівнює wx + b. Знайди похідну за w.',
           f'Похідна за логітом дорівнює p − y. Множимо на ознаку й отримуємо ({p} − {y}) × ({g}) = {(p-y)*g}.')


def twin(tag,en,uk,why_en,why_uk,formula):
    return tag,en,why_en+' '+formula,uk,why_uk+' '+formula


def math_exercises(a,b,c,d):
    g,h=a-b,c-d
    p,q=F(a,b),F(c,d)
    common=b*d//gcd(b,d)
    yield twin('arithmetic-fractions',f'Calculate {a}/{b} − {c}/{d} exactly and reduce your answer.',f'Обчисли точно {a}/{b} − {c}/{d} і скороти результат.',
               f'Use the common denominator {common}.',f'Зведемо дроби до спільного знаменника {common}.',f'({a*common//b} − {c*common//d})/{common} = {p-q}.')
    cost,up,down=a*100,2*b,3*c
    value=cost*F(100+up,100)*F(100-down,100)
    yield twin('arithmetic-percent',f'A price of {cost} increases by {up}% and then drops by {down}%. Find the resulting price.',f'Ціна {cost} зросла на {up}%, а потім знизилася на {down}%. Яка кінцева ціна?',
               'Apply the second change to the new price.', 'Другий відсоток обчислюємо від нової ціни.',f'{cost} × ({100+up}/100) × ({100-down}/100) = {value}.')
    yield twin('geometry-triangle',f'Determine the area of the triangle with vertices ({g}, {h}), ({g+a}, {h}) and ({g-c}, {h+b}).',
               f'Визнач площу трикутника з вершинами ({g}, {h}), ({g+a}, {h}) і ({g-c}, {h+b}).',
               f'The horizontal base has length {a}, and the perpendicular height is {b}.',f'Довжина горизонтальної основи дорівнює {a}, а висота до неї — {b}.',f'S = {a} × {b}/2 = {F(a*b,2)}.')
    yield twin('geometry-circle',f'A circle has radius {a+b}. A chord is at distance {a} from its center. Give the squared length of this chord.',
               f'Коло має радіус {a+b}. Відстань від центра до хорди дорівнює {a}. Знайди квадрат довжини хорди.',
               'The perpendicular from the center bisects the chord. Apply the Pythagorean theorem to one half.',
               'Перпендикуляр із центра ділить хорду навпіл. До однієї половини застосуємо теорему Піфагора.',f'L² = 4({a+b}² − {a}²) = {4*((a+b)**2-a*a)}.')
    n=2+d%4
    val=a*g+b
    yield twin('calculus-chain-rule',f'Find the slope of y = ({a}x + {b})^{n} at x = {g}.',f'Знайди кутовий коефіцієнт дотичної до y = ({a}x + {b})^{n} у точці x = {g}.',
               'Differentiate the outer power and multiply by the inner derivative.', 'За правилом ланцюга множимо похідну зовнішньої функції на похідну внутрішньої.',
               f'y′({g}) = {n} × {a} × ({val})^{n-1} = {n*a*val**(n-1)}.')
    lo,hi=a,a+b
    result=F(c*(hi**3-lo**3),3)+d*b
    yield twin('calculus-integral',f'Integrate {c}x² + {d} over [{lo}, {hi}].',f'Обчисли визначений інтеграл від {c}x² + {d} на [{lo}, {hi}].',
               f'An antiderivative is {c}x³/3 + {d}x. Subtract the values at the endpoints.',
               f'Первісна дорівнює {c}x³/3 + {d}x. Від значення на правому кінці віднімаємо значення на лівому.',
               f'{c}({hi}³ − {lo}³)/3 + {d}({hi} − {lo}) = {result}.')
    yield twin('calculus-limit',f'Evaluate lim(x→0) sin({a}x)/({b}x) in radians.',f'Знайди lim(x→0) sin({a}x)/({b}x). Аргумент виміряно в радіанах.',
               'Factor out the constant to use the limit sin(u)/u → 1.', 'Винесемо сталий множник і скористаємося границею sin(u)/u → 1.',
               f'({a}/{b}) × 1 = {p}.')
    yield twin('differential-equations-initial-value',f'Solve y′ = {a}x + {b} with y(0) = {c}.',f'Розв’яжи задачу Коші y′ = {a}x + {b}, y(0) = {c}.',
               'Integrate each term. The initial value fixes the integration constant.', 'Інтегруємо почленно. Початкова умова визначає сталу інтегрування.',
               f'y(x) = ({a}/2)x² + {b}x + {c}.')
    y0=a+b
    yield twin('differential-equations-relaxation',f'Solve y′ = −{c}(y − {a}), y(0) = {y0}, for t ≥ 0. Find the limiting value.',
               f'Розв’яжи y′ = −{c}(y − {a}), y(0) = {y0} для t ≥ 0. Знайди граничне значення.',
               f'The deviation from {a} starts at {b} and decays exponentially.',f'Початкове відхилення від {a} дорівнює {b} і спадає експоненційно.',
               f'y(t) = {a} + {b} exp(−{c}t), lim(t→∞) y(t) = {a}.')
    yield twin('differential-equations-oscillator',f'Solve y″ + {a*a}y = 0 given y(0) = {b} and y′(0) = {a*c}.',
               f'Знайди розв’язок рівняння y″ + {a*a}y = 0 за умов y(0) = {b} та y′(0) = {a*c}.',
               f'The angular frequency is {a}. The cosine coefficient is {b}, and the sine coefficient is {a*c}/{a}.',
               f'Кутова частота дорівнює {a}. Коефіцієнт при косинусі дорівнює {b}, а при синусі — {a*c}/{a}.',
               f'y(t) = {b} cos({a}t) + {c} sin({a}t).')
    yield twin('differential-geometry-curvature',f'What is the curvature of the graph y = {a}(x − {b})² + {c} at x = {b}?',
               f'Знайди кривину графіка y = {a}(x − {b})² + {c} у точці x = {b}.',
               'At the vertex the first derivative vanishes.', 'У вершині перша похідна дорівнює нулю.',
               f'κ = |y″|/(1 + (y′)²)^(3/2) = {2*a}/1 = {2*a}.')
    r,s=a,b
    yield twin('differential-geometry-helix',f'Find the length of the helix ({r} cos t, {r} sin t, {s}t) for 0 ≤ t ≤ {c}.',
               f'Знайди довжину гвинтової лінії ({r} cos t, {r} sin t, {s}t) для 0 ≤ t ≤ {c}.',
               f'The tangent vector has constant norm √({r}² + {s}²). Integrate it over the parameter interval.',
               f'Норма дотичного вектора стала й дорівнює √({r}² + {s}²). Інтегруємо її за параметром.',
               f'L = {c}√({r*r+s*s}).')
    yield twin('differential-geometry-metric',f'At polar coordinates (r, θ) = ({a}, 0), compute the squared Euclidean norm of a tangent vector with components (dr, dθ) = ({b}, {c}) in the coordinate basis.',
               f'У полярних координатах (r, θ) = ({a}, 0) знайди квадрат евклідової норми дотичного вектора з компонентами (dr, dθ) = ({b}, {c}) у координатному базисі.',
               'The angular basis vector has length r and is orthogonal to the radial one.',
               'Кутовий базисний вектор має довжину r і перпендикулярний до радіального.',
               f'‖v‖² = dr² + r² dθ² = {b}² + {a}² × {c}² = {b*b+a*a*c*c}.')
    yield twin('functional-analysis-l2',f'For f(x) = {a}x^{b} on [0,1] with Lebesgue measure, find the square of its L² norm.',
               f'Для f(x) = {a}x^{b} на [0,1] з мірою Лебега знайди квадрат норми в L².',
               'Integrate the squared absolute value of f.', 'Інтегруємо квадрат модуля f.',
               f'‖f‖² = ∫₀¹ {a*a}x^{2*b} dx = {F(a*a,2*b+1)}.')
    yield twin('functional-analysis-supremum',f'On C[0,1] with the supremum norm, T(f) = {a}f(0) − {b}f(1). Compute the operator norm.',
               f'На просторі C[0,1] із рівномірною нормою задано T(f) = {a}f(0) − {b}f(1). Знайди норму функціонала.',
               f'The triangle inequality bounds |T(f)| by {a+b} on the unit ball. The function f(x) = 1 − 2x attains that bound.',
               f'За нерівністю трикутника на одиничній кулі |T(f)| ≤ {a+b}. Функція f(x) = 1 − 2x досягає цієї межі.',
               f'‖T‖ = {a} + {b} = {a+b}.')
    index=(a,b,c).index(max(a,b,c))+1
    yield twin('functional-analysis-operator',f'On ℓ² let T(x) = ({a}x₁, −{b}x₂, {c}x₃, 0, …). Give its norm and a unit vector attaining it.',
               f'У просторі ℓ² задано T(x) = ({a}x₁, −{b}x₂, {c}x₃, 0, …). Знайди норму оператора та одиничний вектор, на якому вона досягається.',
               f'The largest absolute multiplier bounds the norm ratio. The standard basis vector e_{index} attains equality.',
               f'Найбільший модуль множника обмежує відношення норм згори. На стандартному базисному векторі e_{index} маємо рівність.',
               f'‖T‖ = max({a}, {b}, {c}) = {max(a,b,c)}.')
    yield twin('functional-analysis-projection',f'In real L²[0,1] with Lebesgue measure, find the orthogonal projection of f(x) = {a}x + {b} onto the constants.',
               f'У дійсному L²[0,1] з мірою Лебега знайди ортогональну проєкцію f(x) = {a}x + {b} на підпростір сталих функцій.',
               'The residual must have integral zero. The required constant is therefore the mean.',
               'Інтеграл залишку має дорівнювати нулю. Тому шукана стала є середнім значенням.',
               f'Pf = ∫₀¹ ({a}x + {b}) dx = {F(a,2)+b}.')
    if a>=2 and b>=2:
        ways=comb(a,2)+comb(b,2)
        total=comb(a+b,2)
        assert F(ways,total)==1-F(a*b,total)
        yield twin('probability-combinations',f'A bag contains {a} red and {b} blue tiles. Choose two uniformly without replacement. What is the probability they match in color?',
                   f'У мішку є плитки двох кольорів. Червоних плиток {a}, синіх — {b}. Навмання вибираємо дві без повернення. Яка ймовірність однакового кольору?',
                   'Count pairs of each color and divide by the total number of unordered pairs.',
                   'Додаємо кількості пар кожного кольору й ділимо на загальну кількість невпорядкованих пар.',
                   f'P = (C({a},2) + C({b},2))/C({a+b},2) = {F(ways,total)}.')


def physics(a,b,c,d):
    x,y=a-b,c-d
    if a+b <= 2*c:
        yield ('speed-vs-velocity',f'A walker travels {a} m east and {b} m west in {c} s total. Find the average speed and signed average velocity, taking east as positive.',
           f'The path length is {a+b} m, so average speed is {F(a+b,c)} m/s. Displacement is {x} m, so average velocity is {F(x,c)} m/s.',
           f'Пішохід пройшов {a} м на схід і {b} м на захід за {c} с загалом. Знайди середню шляхову швидкість та проєкцію середньої швидкості на вісь, спрямовану на схід.',
           f'Шлях становить {a+b} м, тому середня шляхова швидкість дорівнює {F(a+b,c)} м/с. Проєкція переміщення становить {x} м, тому проєкція середньої швидкості дорівнює {F(x,c)} м/с.')
    yield twin('speed-equal-distance',f'A cyclist covers two equal distances at {a} km/h and {b} km/h with no stops. Find the mean speed for the whole ride.',
               f'Велосипедист подолав дві однакові за довжиною ділянки зі швидкостями {a} км/год і {b} км/год без зупинок. Яка середня шляхова швидкість?',
               'Divide twice the leg length by the sum of the travel times.',
               'Ділимо подвоєну довжину ділянки на сумарний час.',f'v = 2/(1/{a} + 1/{b}) = {F(2*a*b,a+b)} km/h.')
    yield twin('average-acceleration',f'The signed velocity of a cart changes from {x} m/s to {y} m/s in {a} s. Find the average acceleration.',
               f'Проєкція швидкості візка змінилася з {x} м/с до {y} м/с за {a} с. Знайди проєкцію середнього прискорення.',
               'Use the signed change in velocity.', 'Враховуємо знаки проєкцій швидкості.',
               f'a = Δv/Δt = ({y} − ({x}))/{a} = {F(y-x,a)} m/s².')
    yield twin('relative-velocity',f'Two trains move on parallel tracks at signed velocities {x} m/s and {y} m/s in the ground frame. Find the first train’s velocity relative to the second.',
               f'Два поїзди рухаються паралельними коліями. Проєкції їхніх швидкостей відносно землі дорівнюють {x} м/с та {y} м/с. Знайди проєкцію швидкості першого поїзда відносно другого.',
               'In classical mechanics, subtract the velocity of the moving frame.', 'У класичній механіці віднімаємо швидкість рухомої системи відліку.',
               f'v₁₂ = {x} − ({y}) = {x-y} m/s.')
    yield twin('constant-acceleration',f'A cart starts with velocity {a} m/s and has constant acceleration {b} m/s² for {c} s. Find its displacement.',
               f'Візок має початкову швидкість {a} м/с і стале прискорення {b} м/с² протягом {c} с у напрямку руху. Знайди переміщення.',
               'Integrate the linear velocity over time.', 'Інтегруємо лінійну залежність швидкості від часу.',
               f'Δx = v₀t + at²/2 = {a} × {c} + {b} × {c}²/2 = {a*c+F(b*c*c,2)} m.')
    yield twin('net-force',f'A {c} kg cart experiences horizontal forces of {a} N to the right and {b} N to the left only. Find the signed horizontal acceleration. Right is positive.',
               f'На візок масою {c} кг діють лише дві горизонтальні сили, {a} Н праворуч і {b} Н ліворуч. Знайди проєкцію прискорення на вісь, спрямовану праворуч.',
               f'The net horizontal force is {x} N.',f'Рівнодійна вздовж осі становить {x} Н.',
               f'a = F/m = ({a} − {b})/{c} = {F(x,c)} m/s².')
    yield twin('coordinate-origin',f'A marker is at ({x}, {y}) m. Move the coordinate origin to ({a}, −{d}) m, keeping the axes parallel and equally oriented. What are the new coordinates?',
               f'Точка має координати ({x}, {y}) м. Початок координат перенесли у ({a}, −{d}) м без зміни напрямків осей. Які нові координати точки?',
               'Subtract the new origin from the original position.', 'Від початкового радіус-вектора віднімаємо вектор нового початку.',
               f'r′ = ({x} − {a}, {y} + {d}) = ({x-a}, {y+d}) m.')
    if x or y:
        yield twin('rotation-active',f'Rotate the vector ({x}, {y}) through 90° counterclockwise, holding the axes fixed. Give its new components.',
                   f'Поверни вектор ({x}, {y}) на 90° проти годинникової стрілки, залишаючи осі нерухомими. Які нові компоненти?',
                   'Use the positive quarter-turn map.', 'Застосуємо правило додатного повороту на чверть оберту.',
                   f'(x, y) ↦ (−y, x) = ({-y}, {x}).')
        yield twin('rotation-passive',f'A fixed vector has components ({x}, {y}). Rotate the coordinate axes 90° counterclockwise. What are the components in the new basis?',
                   f'Нерухомий вектор має компоненти ({x}, {y}). Координатні осі повернули на 90° проти годинникової стрілки. Які компоненти в новому базисі?',
                   'The new basis vectors are (0,1) and (−1,0). Project onto them.', 'Вектори нового базису — (0,1) і (−1,0). Знайдемо проєкції на них.',
                   f'(x′, y′) = (y, −x) = ({y}, {-x}).')
    turns = uk_count(a,'оберт','оберти','обертів')
    if a > 1:
        yield twin('angular-speed',f'A turntable completes {a} revolutions in {b} s at constant speed. Find its angular speed in rad/s, in terms of π.',
               f'За {b} с рівномірного обертання поворотний стіл здійснив {a} {turns}. Знайди кутову швидкість у рад/с, залишивши π у відповіді.',
               'Each full turn covers 2π radians.', 'Повний оберт становить 2π радіанів.',
               f'ω = 2π × {a}/{b} = ({F(2*a,b)})π rad/s.')
    yield twin('circular-acceleration',f'A bead moves uniformly around a circle of radius {a} m with angular speed {b} rad/s. Give the acceleration magnitude and direction.',
               f'Намистина рівномірно рухається по колу радіуса {a} м із кутовою швидкістю {b} рад/с. Знайди модуль і напрямок прискорення.',
               'The acceleration points toward the center.', 'Прискорення спрямоване до центра кола.',
               f'a = ω²r = {b}² × {a} = {a*b*b} m/s².')
    if b != c:
        yield twin('work-energy',f'A cart of mass {a} kg changes speed from {b} to {c} m/s. Compute the net work done on the cart, treating it as a point mass.',
               f'Швидкість візка масою {a} кг змінилася з {b} до {c} м/с. Вважаючи візок матеріальною точкою, знайди сумарну роботу сил.',
               'Net work equals the change in kinetic energy.', 'Сумарна робота дорівнює зміні кінетичної енергії.',
               f'W = ΔK = {a}({c}² − {b}²)/2 = {F(a*(c*c-b*b),2)} J.')
    yield twin('linear-momentum',f'Two carts of masses {a} kg and {b} kg move with velocities {x} m/s and {y} m/s on the same axis. They couple together. Neglect external impulse. What is their final velocity?',
               f'Візки масами {a} кг і {b} кг рухаються вздовж однієї осі з проєкціями швидкості {x} м/с та {y} м/с. Після зіткнення вони зчіплюються. Зовнішнім імпульсом знехтуй. Яка кінцева проєкція швидкості?',
               'Divide the conserved total momentum by the combined mass.', 'Ділимо збережений сумарний імпульс на загальну масу.',
               f'v = ({a} × ({x}) + {b} × ({y}))/{a+b} = {F(a*x+b*y,a+b)} m/s.')
    yield twin('thermal-equilibrium',f'Mix {a} kg of water at {b} °C with {c} kg of water at {d+30} °C. Assume constant specific heat, an insulated system and negligible container heat capacity. Find the equilibrium temperature.',
               f'Змішали {a} кг води за температури {b} °C і {c} кг води за температури {d+30} °C. Питома теплоємність стала, тепловтрат немає, теплоємністю посудини нехтуємо. Знайди кінцеву температуру.',
               'Heat lost equals heat gained. The common specific heat cancels.', 'Віддана теплота дорівнює отриманій. Однакова питома теплоємність скорочується.',
               f'T = ({a} × {b} + {c} × {d+30})/{a+c} = {F(a*b+c*(d+30),a+c)} °C.')
    yield twin('waves',f'A sound wave travels at {a*10+220} m/s with frequency {b*50} Hz. Find its wavelength.',
               f'Звукова хвиля поширюється зі швидкістю {a*10+220} м/с за частоти {b*50} Гц. Знайди довжину хвилі.',
               'The wave travels one wavelength in one period.', 'За один період хвиля проходить відстань, що дорівнює довжині хвилі.',
               f'λ = v/f = {a*10+220}/{b*50} = {F(a*10+220,b*50)} m.')
    yield twin('parallel-resistance',f'What is the equivalent resistance of ideal {a} Ω and {b} Ω resistors connected in parallel?',
               f'Чому дорівнює еквівалентний опір ідеальних резисторів з опорами {a} Ом та {b} Ом, з’єднаних паралельно?',
               'Parallel conductances add. Invert their sum.', 'За паралельного з’єднання додаємо провідності й беремо обернене значення.',
               f'R = 1/(1/{a} + 1/{b}) = {F(a*b,a+b)} Ω.')


def examples():
    for topic, factory, family_count in (('machine-learning',ml,17), ('mathematics',math_exercises,18), ('physics',physics,16)):
        rng = Random('science-pairs-v1/'+topic)
        counts = Counter()
        prompts = set()
        for _ in range(400):
            a,b,c,d=[rng.randint(1,19) for _ in range(4)]
            for family,en,ans_en,uk,ans_uk in factory(a,b,c,d):
                if counts[family] >= N or en in prompts or uk in prompts:
                    continue
                counts[family] += 1
                prompts.update((en,uk))
                gid = topic+'/'+family+'/'+sha256(en.encode()).hexdigest()[:16]
                yield topic,'en',en,trim_repetition(ans_en) if factory is ml else ans_en,gid
                yield topic,'uk',uk,trim_repetition(ans_uk) if factory is ml else ans_uk,gid
            if sum(counts.values())==N*family_count:
                break
        if len(counts)!=family_count or min(counts.values())!=N:
            raise ValueError((topic, counts))


if __name__ == '__main__':
    pairs=list(examples())
    assert list(examples())==pairs
    assert len({p.casefold() for _,_,p,_,_ in pairs})==len(pairs)
    assert len({g for *_,g in pairs})*2==len(pairs)
    assert all(a[4]==b[4] and (a[1],b[1])==('en','uk') for a,b in zip(pairs[::2],pairs[1::2]))
    assert all(rep and ('\n' not in p) and (lang!='uk' or re.search('[а-яіїєґ]',p)) for _,lang,p,rep,_ in pairs)
    print(Counter(topic for topic,*_ in pairs))

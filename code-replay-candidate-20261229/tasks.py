"""Original C++/Python tasks and structurally separate reference oracles."""

from dataclasses import dataclass
from itertools import combinations
from collections import Counter


@dataclass(frozen=True)
class Task:
    name: str
    kind: str
    en: str
    uk: str
    python: str
    cpp: str
    oracle: object


def bracket_scan(s):
    levels = [0]
    for x in s:
        levels.append(levels[-1] + (1 if x == "(" else -1))
    return levels


def grid_sum(v, x, y, w, h):
    return sum(value for row in v[x:x+w] for value in row[y:y+h])


def covered(v, low, high):
    return {p for a, b in v for p in range(max(a, low), min(b, high))}


def gap_oracle(v, k, j):
    points = covered(v, 0, k+j+8)
    return sum(all(i+x not in points for x in range(j))
               and (i == 0 or i-1 in points) and i+j <= k+j+8
               for i in range(k+j+8))


def lease_oracle(v, k, j):
    options = [(a, b) for a, b in v if a >= k]
    def compatible(sequence):
        return all(end+j <= next_start for (_, end), (next_start, _) in zip(sequence, sequence[1:]))
    return next(n for n in range(len(options), -1, -1)
                if any(compatible(sorted(rows)) for rows in combinations(options, n)))


def quorum_oracle(v, k, j):
    return sum(len({s for key, s, time in v if key == x and time <= j}) >= k
               for x in {key for key, _, _ in v})


def cache_oracle(v, k, j):
    result = 0
    for i, (key, day, _) in enumerate(v):
        previous = [(t, a) for p, t, a in v[:i] if p == key]
        if previous:
            last, ttl = previous[-1]
            result += 0 <= day - last < min(k, ttl) and ttl >= j
    return result


def budget_oracle(v, k, j):
    failed = 0
    for member in {r[0] for r in v}:
        balance = k
        for item in (a for x, a, day in v if x == member and day <= j):
            if balance + item < 0:
                failed += 1
            else:
                balance += item
    return failed


TASKS = (
    Task("letter_bridge", "text",
         "Count length-three windows whose first letter is alphabet letter K and last letter is alphabet letter J. Number letters from a = 1. Count overlapping windows.",
         "Порахуйте фрагменти довжини три, де перша літера має номер K в англійській абетці, а остання — J. Літера a має номер 1. Перетини дозволено.",
         "first, last = chr(96 + K), chr(96 + J)\ncount = 0\nfor i in range(2, len(text)):\n    count += text[i-2] == first and text[i] == last\nreturn count",
         "const char first = 'a' + K - 1, last = 'a' + J - 1;\nint count = 0;\nfor (std::size_t i = 2; i < text.size(); ++i) {\n    if (text[i-2] == first && text[i] == last) ++count;\n}\nreturn count;",
         lambda s, k, j: sum(a == chr(96+k) and c == chr(96+j) for a, _, c in zip(s, s[1:], s[2:]))),
    Task("pipe_field_lengths", "text",
         "Split the record at every vertical bar, keeping empty fields. Count fields whose length is at least K and at most K plus J.",
         "Поділіть запис за кожною вертикальною рискою, зберігаючи порожні поля. Порахуйте поля довжиною від K до K плюс J включно.",
         "return sum(K <= len(field) <= K + J for field in text.split('|'))",
         "int count = 0, length = 0;\nfor (char c : text) {\n    if (c == '|') {\n        if (K <= length && length <= K + J) ++count;\n        length = 0;\n    } else {\n        ++length;\n    }\n}\nreturn count + (K <= length && length <= K + J);",
         lambda s, k, j: sum(k <= b-a-1 <= k+j for a,b in zip([-1]+[i for i,c in enumerate(s) if c=='|'], [i for i,c in enumerate(s) if c=='|']+[len(s)]))),
    Task("bracket_depth_windows", "parens",
         "Count substrings of length twice K plus twice J that are balanced parentheses and have maximum nesting depth at least K. Overlapping substrings count.",
         "Порахуйте підрядки довжиною два K плюс два J, у яких дужки збалансовані й глибина вкладення не менша за K. Підрядки можуть перетинатися.",
         "width = 2 * (K + J)\ncount = 0\nfor start in range(len(text) - width + 1):\n    level = peak = 0\n    for c in text[start:start+width]:\n        level += 1 if c == '(' else -1\n        if level < 0:\n            break\n        peak = max(peak, level)\n    else:\n        count += level == 0 and peak >= K\nreturn count",
         "constexpr int width = 2 * (K + J);\nint count = 0;\nfor (int i = 0; i + width <= static_cast<int>(text.size()); ++i) {\n    int level = 0, peak = 0;\n    for (int j = i; j < i + width; ++j) {\n        level += text[j] == '(' ? 1 : -1;\n        if (level < 0) break;\n        peak = std::max(peak, level);\n    }\n    if (level == 0 && peak >= K) ++count;\n}\nreturn count;",
         lambda s, k, j: sum(p[-1] == 0 and min(p) == 0 and max(p) >= k for i in range(len(s)-2*(k+j)+1)
                            for p in [bracket_scan(s[i:i+2*(k+j)])])),
    Task("circular_alignment", "text",
         "Compare the record to each cyclic left rotation by K through K plus J positions. Return the fewest differing positions, or zero for an empty record.",
         "Порівняйте запис із кожним циклічним зсувом ліворуч від K до K плюс J позицій. Поверніть найменшу кількість розбіжних позицій або нуль для порожнього запису.",
         "if not text:\n    return 0\nbest = len(text)\nfor shift in range(K, K + J + 1):\n    mismatches = sum(c != text[(i + shift) % len(text)] for i, c in enumerate(text))\n    best = min(best, mismatches)\nreturn best",
         "const int size = static_cast<int>(text.size());\nif (size == 0) return 0;\nint best = size;\nfor (int shift = K; shift <= K + J; ++shift) {\n    int differences = 0;\n    for (int i = 0; i < size; ++i) differences += text[i] != text[(i + shift) % size];\n    best = std::min(best, differences);\n}\nreturn best;",
         lambda s, k, j: min((sum(a!=b for a,b in zip(s, s[n%len(s):]+s[:n%len(s)]))
                              for n in range(k,k+j+1)), default=0) if s else 0),
    Task("mirrored_letter_pairs", "text",
         "Count mirrored position pairs with alphabet letter K in the left position and letter J in the right position, numbering a as 1. A middle character has no partner.",
         "Порахуйте дзеркальні пари позицій, у яких ліва літера має номер K в англійській абетці, а права — J. Літера a має номер 1. Центральна літера не має пари.",
         "a, b = chr(96 + K), chr(96 + J)\nreturn sum(text[i] == a and text[-1-i] == b for i in range(len(text)//2))",
         "const char a = 'a' + K - 1, b = 'a' + J - 1;\nint count = 0;\nfor (std::size_t i = 0; i < text.size() / 2; ++i) {\n    char left = text[i], right = text[text.size()-1-i];\n    if (left == a && right == b) ++count;\n}\nreturn count;",
         lambda s, k, j: sum((ord(s[i])-96, ord(s[-1-i])-96) == (k,j) for i in range(len(s)//2))),
    Task("grid_diagonal_marker", "grid",
         "Count occupied cells that have another occupied cell exactly K rows below and J columns to the right. Occupied means a cell equals one.",
         "Порахуйте клітинки з одиницею, для яких рівно на K рядків униз і J стовпців праворуч теж є одиниця.",
         "if not rows:\n    return 0\ncount = 0\nfor x in range(len(rows)-K):\n    for y in range(len(rows[0])-J):\n        count += rows[x][y] * rows[x+K][y+J]\nreturn count",
         "if (rows.empty()) return 0;\nint count = 0;\nconst int h = static_cast<int>(rows.size()), w = static_cast<int>(rows[0].size());\nfor (int x = 0; x + K < h; ++x) {\n    for (int y = 0; y + J < w; ++y) count += rows[x][y] * rows[x+K][y+J];\n}\nreturn count;",
         lambda v, k, j: sum((x+k,y+j) in p for x,y in p)
         if (p := {(x,y) for x,row in enumerate(v) for y,a in enumerate(row) if a}) else 0),
    Task("grid_empty_rectangle", "grid",
         "Count placements of an entirely empty rectangle with height K and width J. A cell is empty when zero. Count each upper-left corner once.",
         "Порахуйте розміщення повністю порожнього прямокутника висотою K і шириною J. Нуль означає порожню клітинку. Кожен лівий верхній кут рахуйте один раз.",
         "if not rows:\n    return 0\nheight, width = len(rows), len(rows[0])\ncount = 0\nfor x in range(height-K+1):\n    for y in range(width-J+1):\n        count += not any(rows[i][j] for i in range(x,x+K) for j in range(y,y+J))\nreturn count",
         "if (rows.empty()) return 0;\nint count = 0;\nconst int h = static_cast<int>(rows.size()), w = static_cast<int>(rows[0].size());\nfor (int x = 0; x + K <= h; ++x) {\n    for (int y = 0; y + J <= w; ++y) {\n        bool empty = true;\n        for (int i = x; i < x + K && empty; ++i) {\n            for (int j = y; j < y + J; ++j) if (rows[i][j]) { empty = false; break; }\n        }\n        count += empty;\n    }\n}\nreturn count;",
         lambda v, k, j: sum(grid_sum(v,x,y,k,j)==0 for x in range(len(v)-k+1)
                            for y in range(len(v[0])-j+1)) if v else 0),
    Task("grid_block_parity", "grid",
         "Tile the rectangular grid from its upper-left corner with height-K, width-J blocks. Count complete blocks containing an odd number of ones. Discard partial blocks.",
         "Розбийте сітку від лівого верхнього кута на блоки висоти K та ширини J. Порахуйте повні блоки з непарною кількістю одиниць. Неповні блоки пропустіть.",
         "if not rows:\n    return 0\ncount = 0\nfor x in range(0,len(rows)-K+1,K):\n    for y in range(0,len(rows[0])-J+1,J):\n        count += sum(sum(row[y:y+J]) for row in rows[x:x+K]) % 2\nreturn count",
         "if (rows.empty()) return 0;\nint count = 0;\nconst int h = static_cast<int>(rows.size()), w = static_cast<int>(rows[0].size());\nfor (int x = 0; x + K <= h; x += K) {\n    for (int y = 0; y + J <= w; y += J) {\n        int parity = 0;\n        for (int i = x; i < x + K; ++i) for (int j = y; j < y + J; ++j) parity ^= rows[i][j];\n        count += parity;\n    }\n}\nreturn count;",
         lambda v,k,j: sum(grid_sum(v,k*x,j*y,k,j)%2 for x in range(len(v)//k) for y in range(len(v[0])//j)) if v else 0),
    Task("grid_frame_exposure", "grid",
         "At the upper-left corner take the K by J frame. Return the number of ones on its perimeter, counting each corner once. Return zero if the frame does not fit.",
         "Візьміть рамку K на J від лівого верхнього кута. Порахуйте одиниці на її периметрі, кожен кут один раз. Якщо рамка не вміщується, поверніть нуль.",
         "if len(rows) < K or len(rows[0]) < J:\n    return 0\nreturn sum(rows[x][y] for x in range(K) for y in range(J) if x in (0,K-1) or y in (0,J-1))",
         "if (rows.size() < K || rows[0].size() < J) return 0;\nint perimeter = 0;\nfor (int col = 0; col < J; ++col) {\n    perimeter += rows.front()[col];\n    if (K > 1) perimeter += rows[K - 1][col];\n}\nfor (int row = 1; row + 1 < K; ++row) {\n    perimeter += rows[row].front();\n    if (J > 1) perimeter += rows[row][J - 1];\n}\nreturn perimeter;",
         lambda v,k,j: grid_sum(v,0,0,k,j) - (grid_sum(v,1,1,k-2,j-2) if k>2 and j>2 else 0)
         if len(v)>=k and len(v[0])>=j else 0),
    Task("grid_toroidal_disagreements", "grid",
         "Shift the grid cyclically by K rows down and J columns right. Count cells where the shifted value differs from the original. An empty grid or a zero-width grid gives zero.",
         "Циклічно зсуньте сітку на K рядків униз і J стовпців праворуч. Порахуйте розбіжності з вихідною сіткою. Для порожньої сітки або нульової ширини поверніть нуль.",
         "if not rows or not rows[0]:\n    return 0\nh, w = len(rows), len(rows[0])\nreturn sum(v != rows[(x-K)%h][(y-J)%w] for x,row in enumerate(rows) for y,v in enumerate(row))",
         "if (rows.empty() || rows[0].empty()) return 0;\nconst int h = static_cast<int>(rows.size()), w = static_cast<int>(rows[0].size());\nint count = 0;\nfor (int x = 0; x < h; ++x) for (int y = 0; y < w; ++y) count += rows[x][y] != rows[(x+h-K%h)%h][(y+w-J%w)%w];\nreturn count;",
         lambda v,k,j: len({(i,j) for i,r in enumerate(v) for j,x in enumerate(r) if x} ^
                           {((i+k)%len(v),(y+j)%len(v[0])) for i,r in enumerate(v) for y,x in enumerate(r) if x})
         if v and v[0] else 0),
    Task("interval_crossing_count", "interval",
         "Count unordered pairs of intervals with proper crossing a < c < b < d or c < a < d < b. Count only overlaps whose length is at least K and no more than K plus J.",
         "Порахуйте невпорядковані пари інтервалів із перетином a < c < b < d або c < a < d < b. Довжина перетину має бути від K до K плюс J включно.",
         "count = 0\nfor i,(a,b) in enumerate(rows):\n    for c,d in rows[i+1:]:\n        if a<c<b<d or c<a<d<b:\n            count += K <= min(b,d)-max(a,c) <= K+J\nreturn count",
         "int count = 0;\nfor (std::size_t i = 0; i < rows.size(); ++i) {\n    int a=rows[i][0], b=rows[i][1];\n    for (std::size_t j = i+1; j < rows.size(); ++j) {\n        int c=rows[j][0], d=rows[j][1];\n        const int overlap=std::min(b,d)-std::max(a,c);\n        if (((a<c && c<b && b<d)||(c<a && a<d && d<b)) && K<=overlap && overlap<=K+J) ++count;\n    }\n}\nreturn count;",
         lambda v,k,j: sum(a<c<b<d and k<=b-c<=k+j for (a,b),(c,d) in combinations(sorted(v),2))),
    Task("interval_peak_room_use", "interval",
         "Return the greatest number of simultaneously active intervals at any integer position from K through K plus J inclusive. Intervals include their start and exclude their end.",
         "Поверніть найбільшу кількість одночасно чинних інтервалів на цілих позиціях від K до K плюс J включно. Початок входить, кінець виключено.",
         "return max(sum(a <= t < b for a,b in rows) for t in range(K,K+J+1))",
         "int best = 0;\nfor (int t = K; t <= K+J; ++t) {\n    int open = 0;\n    for (const auto& r : rows) open += r[0] <= t && t < r[1];\n    best = std::max(best, open);\n}\nreturn best;",
         lambda v,k,j: max(Counter(z for a,b in v for z in range(max(a,k),min(b,k+j+1))).values(), default=0)),
    Task("interval_gaps", "interval",
         "In [0, K plus J plus 8), return the number of maximal uncovered runs of integer positions of length at least J. Each interval starts inclusive and ends exclusive.",
         "На відрізку від 0 включно до K плюс J плюс 8 виключно порахуйте максимальні непокриті серії цілих позицій довжини не менше J. Початок кожного інтервалу входить, кінець виключено.",
         "limit = K+J+8\nrun = count = 0\nfor t in range(limit):\n    if any(a<=t<b for a,b in rows):\n        count += run >= J\n        run = 0\n    else:\n        run += 1\nreturn count + (run >= J)",
         "int run = 0, count = 0;\nfor (int t=0; t<K+J+8; ++t) {\n    bool used = false;\n    for (const auto& r : rows) used = used || (r[0] <= t && t < r[1]);\n    if (used) { count += run >= J; run = 0; } else { ++run; }\n}\nreturn count + (run >= J);",
         gap_oracle),
    Task("interval_shadowed_slots", "interval",
         "Count intervals of length at least J whose start is at least K and that lie strictly inside another interval at both endpoints.",
         "Порахуйте інтервали довжини не менше J, що починаються не раніше K і лежать строго всередині іншого інтервалу обома кінцями.",
         "return sum(a>=K and b-a>=J and any(c<a and b<d for c,d in rows) for a,b in rows)",
         "int count = 0;\nfor (const auto& inner : rows) {\n    if (inner[0] < K || inner[1]-inner[0] < J) continue;\n    for (const auto& outer : rows) {\n        if (outer[0] < inner[0] && inner[1] < outer[1]) { ++count; break; }\n    }\n}\nreturn count;",
         lambda v,k,j: sum(a>=k and b-a>=j and b<max((d for c,d in v if c<a),default=b) for a,b in v)),
    Task("interval_cooldown_schedule", "interval",
         "Choose as many intervals as possible with starts at least K. Consecutive chosen intervals must be separated by at least J positions from the earlier end to the later start. Return the maximum count.",
         "Виберіть якнайбільше інтервалів, що починаються не раніше K. Між кінцем попереднього й початком наступного вибраного інтервалу має бути щонайменше J позицій. Поверніть максимум.",
         "ready = K\ncount = 0\nfor a,b in sorted(rows,key=lambda r:r[1]):\n    if a>=ready:\n        ready=b+J\n        count+=1\nreturn count",
         "auto order = rows;\nstd::sort(order.begin(), order.end(), [](const auto& a,const auto& b){return a[1]<b[1];});\nint ready=K, count=0;\nfor (const auto& r : order) {\n    if (r[0]>=ready) { ready=r[1]+J; ++count; }\n}\nreturn count;",
         lease_oracle),
    Task("attestation_quorum", "triple",
         "Rows are key, source, day. Count keys with at least K distinct sources recorded on or before day J. Repeat reports from one source count once per key.",
         "У рядках задано ключ, джерело й день. Порахуйте ключі з принаймні K різними джерелами, зареєстрованими не пізніше дня J. Повтори від одного джерела рахуйте один раз для ключа.",
         "sources = {}\nfor key,source,day in rows:\n    if day <= J:\n        sources.setdefault(key,set()).add(source)\nreturn sum(len(s)>=K for s in sources.values())",
         "std::map<int,std::set<int>> entries;\nfor (const auto& r : rows) if (r[2] <= J) entries[r[0]].insert(r[1]);\nint count=0;\nfor (const auto& entry : entries) count += entry.second.size() >= K;\nreturn count;",
         quorum_oracle),
    Task("bounded_cache_hits", "cache",
         "Rows are key, day, lifetime, in nondecreasing day order. Before replacing a previous entry for the same key, count a hit if its lifetime is at least J and its age is strictly less than both its lifetime and K.",
         "Рядки задають ключ, день і строк дії за неспадним днем. Перед заміною попереднього запису того самого ключа зарахуйте влучання, якщо його строк не менший за J, а вік строго менший і за строк, і за K.",
         "last = {}\nhits = 0\nfor key,day,lifetime in rows:\n    if key in last:\n        previous, limit = last[key]\n        hits += limit >= J and day - previous < min(limit,K)\n    last[key] = day,lifetime\nreturn hits",
         "std::map<int,std::pair<int,int>> last;\nint hits=0;\nfor (const auto& r : rows) {\n    auto it=last.find(r[0]);\n    if (it!=last.end()) hits += it->second.second >= J && r[1]-it->second.first < std::min(it->second.second,K);\n    last[r[0]]={r[1],r[2]};\n}\nreturn hits;",
         cache_oracle),
    Task("workshop_budget_denials", "triple",
         "Rows are participant, signed change, day in processing order. Each participant starts with K credits. Apply entries through day J. Count rejected entries that would make the participant's balance negative. Skip each rejected entry.",
         "Рядки задають учасника, зміну зі знаком і день у порядку обробки. Кожен починає з K балів. Обробіть записи до дня J включно й порахуйте ті, що зробили б баланс від’ємним. Такі записи пропускайте.",
         "balances = {}\nrejected = 0\nfor person,change,day in rows:\n    if day <= J:\n        updated = balances.get(person,K)+change\n        if updated < 0:\n            rejected += 1\n        else:\n            balances[person] = updated\nreturn rejected",
         "std::map<int,int> balance;\nint rejected=0;\nfor (const auto& r : rows) {\n    if (r[2]>J) continue;\n    auto it=balance.try_emplace(r[0],K).first;\n    if (it->second+r[1]<0) ++rejected;\n    else it->second+=r[1];\n}\nreturn rejected;",
         budget_oracle),
    Task("publication_due_total", "triple",
         "Rows are key, value, day in processing order. Discard entries after day J. Keep the last remaining entry per key and sum those retained values that are at least K.",
         "Рядки задають ключ, значення й день у порядку обробки. Відкиньте записи після дня J. Для кожного ключа залиште останній запис і підсумуйте збережені значення не менші за K.",
         "latest = {key:value for key,value,day in rows if day<=J}\nreturn sum(value for value in latest.values() if value>=K)",
         "std::map<int,int> latest;\nfor (const auto& r : rows) if (r[2]<=J) latest[r[0]]=r[1];\nint total=0;\nfor (const auto& entry : latest) if (entry.second>=K) total+=entry.second;\nreturn total;",
         lambda v,k,j: sum(next(a for x,a,t in v[::-1] if x==key and t<=j)
                           for key in {x for x,_,t in v if t<=j}
                           if next(a for x,a,t in v[::-1] if x==key and t<=j)>=k)),
    Task("package_cohort_intersection", "triple",
         "Rows give package, location, day. Count distinct packages observed at both location K and location J on the same day. When both locations are the same a single observation suffices.",
         "Рядки містять пакунок, місце й день. Порахуйте різні пакунки, які спостерігали в місцях K та J одного дня. Якщо місця однакові, достатньо одного запису.",
         "at_k = {(p,d) for p,x,d in rows if x==K}\nat_j = {(p,d) for p,x,d in rows if x==J}\nreturn len({p for p,d in at_k & at_j})",
         "std::set<std::pair<int,int>> a,b;\nfor (const auto& r : rows) {\n    if (r[1]==K) a.emplace(r[0],r[2]);\n    if (r[1]==J) b.emplace(r[0],r[2]);\n}\nstd::set<int> packages;\nfor (const auto& item : a) if (b.contains(item)) packages.insert(item.first);\nreturn static_cast<int>(packages.size());",
         lambda v,k,j: sum(any({k,j}<={loc for x,loc,t in v if x==p and t==d}
                                 for d in {t for x,_,t in v if x==p}) for p in {x for x,_,_ in v})),
)

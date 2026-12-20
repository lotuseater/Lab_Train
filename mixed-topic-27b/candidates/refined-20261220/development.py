"""Narrow source repairs and original bilingual programming exercises.

Generation never evaluates input corpus text. The companion tests run only
examples written here. Paired languages and variations share a group.
"""

from hashlib import sha256
from random import Random


# Pin the old prompt and answer together. A subsequent edit needs fresh review.
_DIGESTS = {
    "bounded-resources-18": "39b1c43dd7c484c8c93a4724f3c89ca2bc04b48dd02ee0a85c675d9710869d44",
    "bounded-resources-6": "75ce62989446c8a17b9cbd65e6dc28afcacb66598dce1e9b58146f94224b38a7",
    "bounded-resources-9": "619f1b74b2f73d6f3ae074300a5f95a368046be874912bfa5be0ae668f04d637",
    "const-correctness-10": "402eaad20667fac951cdef824d650403e1023e79169d205254f702c5a4a4bcf7",
    "const-correctness-11": "2f510da018e04d5a31d2768c09313a86f556e53ed6135880a87c4cdd059153ce",
    "const-correctness-12": "395af899117dfc16e3880984a4534fcfa5bf051fd513881dbeb491c3a9e31fc7",
    "const-correctness-5": "e513ea0ebf49be45b26082de4c127a41568bc9f0d602df315be37abeb03f4c81",
    "error-handling-19": "8d3a9c59fe9ac4f141c20693469f6998343fe8d3f92488ea2fd0a1b90afd4b2f",
    "rule-of-zero-10": "2e0464104bf6ef7009ee354fbec697fd60b34f6912589390c38a7b9cc9864cfa",
    "rule-of-zero-11": "1f241deef5c42e77d9c4ede3c2ebb188d1cd817f17bb91981f2f9ad02eb8ed60",
    "rule-of-zero-16": "08df5b63d7015dbaf481a4a08b86068592bbe23d72fea0eb7653fc6b64ade6fe",
    "rule-of-zero-19": "6bbb41c2f758571e46c5204aeddb31a46564f7a9f74419de2020a6fa4c39c5c5",
    "rule-of-zero-7": "84273a49f16eb67578977bafd37f7caa8b30e5b2b0724da415fde2e71d3263aa",
    "rule-of-zero-8": "2b3426e2bce00d615739697f6d33a6d718ce4e2afd05d6e04f936eb6a109f371",
    "rule-of-zero-9": "f133ab8b078aaa67f4775ea1bb67a3bc129fdc0d835a3b14d4dd2b22dbf24ab5",
    "shared-weak-ptr-8": "2d5dd44acfb4b8769930897278e66845dc79b92eebdae1bec78b26ce2960565e",
    "unique-ptr-14": "dca6c19fc88fc1367783d6d6fd04504c8daf72654f4a008c64d9f66e54b00bd1",
}

# Each snippet is an independent C++20 translation unit (no main required).
_FIXES = {
    "bounded-resources-18": (
        "future-timeout-is-not-cancellation",
        "Keep the future in the caller and pass it by reference. For a valid future from "
        "`std::async(std::launch::async, ...)`, `wait_for` bounds the requested wait, subject "
        "to scheduling delays. A timeout leaves the task running. Destroying the last future "
        "for that async task can block until completion, so returning from a wrapper with a "
        "local future can still take the full task duration. On readiness, use `get()` to "
        "observe success or rethrow the task's exception. A deferred task needs separate handling.",
        """#include <chrono>
#include <future>

std::future_status poll(std::future<void>& job) {
    return job.wait_for(std::chrono::milliseconds{50});
}"""),
    "bounded-resources-9": (
        "enforce-deadline-at-operation",
        "Use an I/O API that supports a deadline or cancellation for every blocking stage. "
        "Set one deadline with a monotonic clock and use the remaining budget for each step, "
        "including retries. Otherwise separate timeouts can add up. A timer can request "
        "cancellation, but the operation's buffers must survive until completion is confirmed. "
        "`std::future::wait_for` alone only limits a wait. The operation can continue, and "
        "destroying the last future from `std::async` may itself block. Ordinary scheduling "
        "also precludes promising a hard real-time return.",
        """#include <chrono>

using Clock = std::chrono::steady_clock;
Clock::duration remaining(Clock::time_point deadline) {
    auto now = Clock::now();
    return now < deadline ? deadline - now : Clock::duration::zero();
}"""),
    "bounded-resources-6": (
        "execute-retry-under-permit",
        "Acquire a permit for each attempt and create the guard only after acquisition succeeds. "
        "Here the timeout applies to acquiring the permit. If acquisition fails, there is "
        "nothing to release. The synchronous attempt keeps its permit until it finishes or "
        "throws. For asynchronous work, tie the guard to actual completion, since the caller "
        "can time out while the attempt is still running.",
        """#include <chrono>
#include <semaphore>

class Limiter {
    std::counting_semaphore<4> slots{4};
public:
    bool try_once(auto attempt) {
        if (!slots.try_acquire_for(std::chrono::milliseconds{20})) return false;
        struct Guard {
            std::counting_semaphore<4>& slot;
            ~Guard() { slot.release(); }
        } permit{slots};
        attempt();
        return true;
    }
};"""),
    "const-correctness-5": (
        "const-member-scope",
        "Put `const` after the parameter list. Through `this`, the function cannot assign "
        "to ordinary data members or call a non-const method on the same object. The compiler "
        "still allows changes to `mutable` members and writes through pointers to other, "
        "non-const objects. Preserving the object's logical state is a design obligation.",
        """struct Score {
    int points = 0;
    int read() const { return points; }
};
int read_score(const Score& s) { return s.read(); }"""),
    "const-correctness-10": (
        "const-implicit-object",
        "A non-const member function needs a non-const object even if the function body "
        "reads only. Calling it on a const object would discard a qualifier when binding "
        "the implicit object argument. Add a const overload for read access. Here the "
        "const object selects the overload that returns a read-only reference.",
        """struct Box {
    int n = 0;
    int& value() { return n; }
    const int& value() const { return n; }
};
int read(const Box& b) { return b.value(); }"""),
    "const-correctness-11": (
        "mutable-object-vs-type",
        "An object or an access path can be const. A class definition itself is not "
        "declared const. Use `mutable` for a non-static data member that must change "
        "through a const object while preserving its logical value. This single-threaded "
        "example counts reads. Concurrent increments would require synchronization.",
        """struct Sample {
    int value;
    mutable unsigned reads = 0;
    int read() const { ++reads; return value; }
};
unsigned count_reads() {
    const Sample s{7};
    s.read();
    return s.reads;
}"""),
    "const-correctness-12": (
        "top-level-qualification",
        "Top-level `const` qualifies the declared object itself, including a plain integer. "
        "In `int* const p`, the pointer cannot be reassigned, but the integer can change. "
        "In `const int* q`, the nested qualifier prevents writing the integer through `q`, "
        "while the pointer can be reassigned. Forming a function type drops top-level "
        "qualification on by-value parameters and preserves nested qualification.",
        """#include <type_traits>

static_assert(std::is_same_v<void(int* const), void(int*)>);
static_assert(!std::is_same_v<void(const int*), void(int*)>);"""),
    "error-handling-19": (
        "throw-vs-escape",
        "An exception that escapes a `noexcept` function calls `std::terminate`. A throw "
        "that is caught inside the function is allowed. Destructors are usually nonthrowing "
        "by default. Even a `noexcept(false)` destructor causes termination if an exception "
        "escapes when the destructor runs as part of stack unwinding. During ordinary "
        "destruction it could propagate to a handler. Prefer an explicit operation that "
        "reports errors and a nonthrowing destructor for fallback cleanup.",
        """int checked_value(int x) noexcept {
    try {
        if (x < 0) throw x;
        return x;
    } catch (int) {
        return 0;
    }
}"""),
    "rule-of-zero-10": (
        "aggregate-independent-of-rule-of-zero",
        "Yes. Use the compiler-generated copy, move and destruction behavior whenever "
        "memberwise operations have the intended meaning. This also works for a class "
        "with private data and a user-declared ordinary constructor. Following the Rule "
        "of Zero does not imply that a class is an aggregate.",
        """#include <type_traits>

class Label {
    int code;
public:
    explicit Label(int value) : code(value) {}
    int read() const { return code; }
};
static_assert(!std::is_aggregate_v<Label>);
static_assert(std::is_copy_constructible_v<Label>);"""),
    "rule-of-zero-11": (
        "memberwise-copy-invariant",
        "Review the special members when default operations would break an invariant or "
        "give the wrong ownership semantics. For example, a pointer into a vector member "
        "would still point into the original vector after a memberwise copy. Storing an "
        "index instead makes the position meaningful in either copy. A dedicated resource "
        "owner may need custom cleanup and explicit transfer rules. Decide which operations "
        "to define, default or delete together.",
        """#include <cstddef>
#include <vector>

struct Selection {
    std::vector<int> values;
    std::size_t index;
    int selected() const { return values.at(index); }
};"""),
    "rule-of-zero-16": (
        "raw-owner-special-members",
        "If a raw pointer owns an allocation, implicit copying duplicates the address. "
        "Adding only a deleting destructor can leave two objects that both try to delete "
        "the allocation. There is no requirement to implement five operations by hand. "
        "For exclusive ownership, use a member that already handles cleanup and transfer, "
        "and let it disable copying of the enclosing class.",
        """#include <memory>
#include <type_traits>

struct Image { std::unique_ptr<int[]> pixels; };
static_assert(!std::is_copy_assignable_v<Image>);
static_assert(std::is_move_assignable_v<Image>);"""),
    "rule-of-zero-19": (
        "observer-vs-owner-destruction",
        "The question is who owns the pointee. An implicit destructor leaves a raw "
        "pointee alone. This is correct for an observer whose referent outlives all uses. "
        "For an owning allocation it can leak. Adding a deleting destructor and retaining "
        "shallow copies risks double deletion. A smart pointer can encode the ownership "
        "policy while the enclosing class uses generated operations.",
        """#include <memory>

struct Reading { const int* observed; };
struct StoredValue { std::unique_ptr<int> owned; };"""),
    "rule-of-zero-7": (
        "observer-can-follow-rule-of-zero",
        "A raw pointer member is copied as an address. If two views should refer to the "
        "same external object, generated operations can be exactly right. The caller must "
        "keep that object alive. If the class owns the resource, give ownership to an "
        "appropriate member such as a container or `std::unique_ptr`.",
        """struct View { const int* value; };
int example() {
    int value = 4;
    View first{&value};
    auto second = first;
    ++value;
    return *second.value;
}"""),
    "rule-of-zero-8": (
        "stream-is-move-only",
        "Yes. Each resource can be managed by its own RAII member. The resulting class "
        "need not be trivial or copyable. A file stream supports moving and forbids "
        "copying, so a class containing a stream and a vector can move both together "
        "but cannot be copied implicitly.",
        """#include <fstream>
#include <type_traits>
#include <vector>

struct Reader {
    std::ifstream file;
    std::vector<char> buffer;
};
static_assert(std::is_move_constructible_v<Reader>);
static_assert(!std::is_copy_constructible_v<Reader>);
static_assert(!std::is_trivially_destructible_v<Reader>);"""),
    "rule-of-zero-9": (
        "generated-derived-operations",
        "The compiler generates operations for the derived class that act on the base "
        "subobject and the derived members. These operations may be deleted, for example "
        "when a base cannot be copied. A derived class does not simply inherit the base's "
        "copy constructor. Separately, ordinary deletion through a base pointer requires "
        "a suitable virtual destructor for polymorphic use.",
        """#include <memory>
#include <type_traits>

struct Record { std::unique_ptr<int> value; };
struct Tagged : Record { int tag; };
static_assert(!std::is_copy_constructible_v<Tagged>);
static_assert(std::is_move_constructible_v<Tagged>);"""),
    "shared-weak-ptr-8": (
        "lock-checks-strong-ownership",
        "`lock()` atomically attempts to acquire shared ownership. Success depends on a "
        "remaining strong owner. A weak reference can still exist after the strong count "
        "reaches zero, at which point promotion returns an empty `shared_ptr`. Access "
        "through an existing owner avoids the cost of acquiring and releasing a temporary "
        "owner. For several reads, lock once and keep the result in scope.",
        """#include <memory>

struct Point { int x, y; };
bool on_diagonal(const std::weak_ptr<Point>& ref) {
    if (auto point = ref.lock()) return point->x == point->y;
    return false;
}"""),
    "unique-ptr-14": (
        "conditional-transfer",
        "Pass the original owner by reference and move from it only on the accepting "
        "branch. The move constructor transfers ownership and empties the source. "
        "Declining the transfer leaves the source unchanged. No call to `release()` is "
        "needed. Merely evaluating `std::move` does not transfer anything by itself.",
        """#include <memory>
#include <utility>

std::unique_ptr<int> take_if(std::unique_ptr<int>& owner, bool accept) {
    if (accept) return std::move(owner);
    return {};
}"""),
}


def repair(r):
    if (r.get("topic"), r.get("source"), r.get("split"), r.get("language")) != (
            "cpp", "data/ft/code-v2/train/concepts.jsonl", "train", "en"):
        return None
    source_id = r.get("source_id", "")
    key = source_id.removeprefix("con-c-")
    if key not in _FIXES or source_id != "con-c-" + key:
        return None
    digest = sha256((r["prompt"] + "\n" + r["response"]).encode("utf8")).hexdigest()
    if digest != _DIGESTS[key]:
        return None
    reason, text, code = _FIXES[key]
    return r["prompt"], f"{text}\n\n```cpp\n{code}\n```", reason


def _pair(topic, family, index, variant, code, questions, patch, output, explanations):
    fence = "cpp" if topic == "cpp" else "sql"
    for lang, q, why in zip(("en", "uk"), questions, explanations, strict=True):
        prompt = f"{q}\n\n```{fence}\n{code}\n```"
        response = f"```{fence}\n{patch}\n```\n`{output}` {why}"
        yield dict(topic=topic, family=family, group=f"{family}-{index}",
                   variant=variant, lang=lang, prompt=prompt, response=response)


def _bounds():
    """Repeat a key, reverse the order, then seek a nearby absent key."""
    rng = Random(120126)
    shapes = [(left, copies, right) for left in range(4) for copies in (1, 2, 3)
              for right in range(left, 5) if left != right]
    rng.shuffle(shapes)
    for i, (left, copies, right) in enumerate(shapes[:24] + [(0, 0, 0)]):
        base = rng.randrange(-12, 10)
        below = sorted(rng.sample(range(base-14, base-1), left))
        above = sorted(rng.sample(range(base+2, base+15), right))
        ascending = below + [base]*copies + above
        start = 1 + i % 3
        for desc in (False, True):
            span = ascending[::-1] if desc else ascending
            end = start + len(span)
            order = "greater" if desc else "less"
            before, past = (">", "<") if desc else ("<", ">")
            for j, target in enumerate((base, base + (1 if i % 2 else -1))):
                # Matching sentinels outside [first,last) must be ignored.
                values = [target]*start + span + [target]
                lo = start + sum(x > target if desc else x < target for x in span)
                hi = lo + span.count(target)
                args = f"first, last, key, std::{order}<int>{{}}"
                code = f"""#include <algorithm>
#include <functional>
#include <iostream>
#include <vector>
int main() {{
    std::vector<int> v{{{', '.join(map(str, values))}}};
    int key = {target};
    auto first = v.begin() + {start}, last = v.begin() + {end};
    auto lo = std::lower_bound({args});
    auto hi = MISSING;
    std::cout << (lo - v.begin()) << ' ' << (hi - v.begin()) << ' ' << (hi - lo);
}}"""
                questions = (
                    "Replace MISSING with a call to std::upper_bound using the same range and "
                    "ordering as lo. What does this C++20 program print? Explain both offsets.",
                    "Заміни MISSING викликом std::upper_bound для того самого діапазону й порядку, "
                    "що й у виразі для lo. Що виведе програма мовою C++20? Поясни обидва зміщення.")
                explanations = (
                    f"In [{start}, {end}), lo skips the initial values with x {before} {target}. "
                    f"hi skips those and all matches, stopping at the first x {past} {target} "
                    f"or at last. The indices include the prefix of length {start}. "
                    f"The match count is {hi} − {lo} = {hi-lo}.",
                    f"У діапазоні [{start}, {end}) ітератор lo пропускає початкові значення, "
                    f"для яких x {before} {target}. Ітератор hi пропускає ще й усі збіги та вказує "
                    f"на перше x {past} {target} або дорівнює last. Індекси враховують початковий "
                    f"відрізок довжини {start}. Кількість збігів дорівнює {hi} − {lo} = {hi-lo}.")
                yield from _pair("cpp", "subrange-bounds", i, f"{order}-{j}", code,
                                 questions, f"std::upper_bound({args})", f"{lo} {hi} {hi-lo}",
                                 explanations)


def _groups():
    """Distinguish row filtering from thresholds on the min, max or sum."""
    rng = Random(201226)
    for i in range(24):
        threshold = rng.randrange(9, 40)
        mid = rng.randrange(1, threshold)
        # All rows pass / mixed / only their sum passes / no rows pass.
        buckets = [[threshold, threshold + rng.randint(1, 7)],
                   [rng.randint(1, threshold-1), threshold + i % 3],
                   [mid, threshold - mid], [rng.randint(1, threshold-1)]]
        if i % 2:
            buckets[0].append(threshold)
        if i % 3:
            buckets[1].append(1)
        if i % 4:
            buckets[2].append(2)
        rng.shuffle(buckets)
        amounts = dict(zip("ABCD", buckets, strict=True))
        records = [(key, n) for key, amounts_for_key in amounts.items() for n in amounts_for_key]
        rng.shuffle(records)
        code = ("WITH sale(shop, qty) AS (VALUES\n    " + ", ".join(map(str, records)) +
                "\n)\nSELECT shop, COUNT(*), SUM(qty) FROM sale\nMISSING\nORDER BY shop;")
        for kind, func, en, uk in (
            ("where", None, f"Count and sum only sales with qty ≥ {threshold} in each shop. "
             "Omit shops with no qualifying sale.",
             f"Для кожної крамниці врахуй лише продажі з qty ≥ {threshold}. "
             "Пропусти крамниці без таких продажів."),
            ("min", min, f"Include all sales of a shop only if every sale has qty ≥ {threshold}.",
             f"Врахуй усі продажі лише тих крамниць, де для кожного продажу qty ≥ {threshold}."),
            ("max", max, f"Include all sales of a shop if at least one sale has qty ≥ {threshold}. "
             "Exclude all other shops.",
             f"Врахуй усі продажі лише тих крамниць, де хоча б для одного продажу qty ≥ {threshold}."),
            ("sum", sum, f"Include all sales of a shop only if its total quantity is at least {threshold}.",
             f"Врахуй усі продажі лише тих крамниць, де загальна кількість проданих одиниць "
             f"становить щонайменше {threshold}."),
        ):
            questions = (
                f"{en} Replace MISSING with SQL clauses for SQLite. Give the ordered result "
                "as (shop, count, total) tuples and explain which rows contribute.",
                f"{uk} Заміни MISSING відповідними частинами запиту SQLite. Подай результат у "
                "заданому порядку як трійки (крамниця, кількість продажів, сума qty). "
                "Поясни, які рядки враховано.")
            if func is None:
                patch = f"WHERE qty >= {threshold}\nGROUP BY shop"
                keep = {k: [x for x in xs if x >= threshold] for k, xs in amounts.items()}
                labels = ", ".join(f"{k}={xs}" for k, xs in keep.items())
                why = (f"WHERE filters before grouping. Surviving quantities by shop are {labels}.",
                       f"WHERE відбирає рядки до групування. Для крамниць залишаються такі значення qty — {labels}.")
            else:
                agg = kind.upper()
                patch = f"GROUP BY shop\nHAVING {agg}(qty) >= {threshold}"
                stats = {k: func(xs) for k, xs in amounts.items()}
                keep = {k: xs for k, xs in amounts.items() if stats[k] >= threshold}
                labels = ", ".join(f"{k}={n}" for k, n in stats.items())
                why = (f"{agg}(qty) gives {labels}. HAVING keeps entire groups at or above {threshold}, "
                       "so every sale in each retained group counts.",
                       f"{agg}(qty) дає {labels}. HAVING залишає цілі групи зі значенням від "
                       f"{threshold} включно, тому в кожній з них враховано всі продажі.")
            output = ", ".join(f"({k}, {len(xs)}, {sum(xs)})" for k, xs in keep.items() if xs)
            yield from _pair("software-engineering", "sql-having", i, kind, code, questions,
                             patch, output, why)


def rows():
    yield from _bounds()
    yield from _groups()

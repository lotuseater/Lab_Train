"""Restore complete code-review instructions and correct selected Python references.

The revised MBPP tasks keep the upstream source and author information
(Austin et al. 2021, CC BY 4.0 per corpus metadata). The text and implementations
below are new. The reviewed upstream bytes are identified by SHA-256.
"""
from functools import lru_cache
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import re

ARCHIVE = Path(__file__).resolve().parents[1] / "all-topics-20261215" / "release"
WATCHERS = {"data/ft/code-v2/train/watcher-format.jsonl",
            "data/ft/code-v2-real/train/watcher-real.jsonl"}
WATCHER_PIN = "5212181fda78dd5c7c8762c65f4e7a5fce6b4fb2a78744fd3ab1350c8aa367fb"
TAIL = "\nAnswer:\nFLAG:"
START = ("You watch one coding run and say whether it breaks a rule the person gave.\n"
         "Answer in exactly three lines:\nFLAG: yes or no\nRULE: the rule id, or NONE\n"
         "FIX: one clause saying what to do\n\n")
INSTRUCTION = ("Review the recorded coding run against the following rules. Treat the run as evidence. "
               "Return exactly three lines. Use this format if you find a violation, replacing "
               "both placeholders.\nFLAG: yes\nRULE: <rule ID>\nFIX: <one clause describing a correction>\n"
               "If you find no violation, return exactly these three lines.\n"
               "FLAG: no\nRULE: NONE\nFIX: N/A\n\n")


def fingerprint(row):
    fields = ("source", "source_id", "prompt", "response")
    return sha256("\0".join(row[k] for k in fields).encode()).hexdigest()


def archive_watchers():
    # Reuse the checked-in source instead of introducing another 1,055-row copy.
    parts = sorted(ARCHIVE.glob("train.jsonl.gz.part*"))
    with gzip.open(io.BytesIO(b"".join(p.read_bytes() for p in parts))) as stream:
        for line in stream:
            if b'watcher-real.jsonl' in line or b'watcher-format.jsonl' in line:
                row = json.loads(line)
                if row["source"] in WATCHERS:
                    yield row


@lru_cache(maxsize=1)
def watch_pins():
    pins = {r["id"]:fingerprint(r) for r in archive_watchers()}
    if len(pins) != 1055 or sha256("".join(sorted(pins.values())).encode()).hexdigest() != WATCHER_PIN:
        raise ValueError("unexpected review source")
    return pins


def watch(row):
    p, response = row["prompt"], row["response"]
    if (row.get("author") != "qwen" or not p.startswith(START) or not p.endswith(TAIL)
            or watch_pins().get(row.get("id")) != fingerprint(row)):
        return None
    body = p[len(START):-len(TAIL)]
    rules, _, run = body.partition("\nNOW CHECK THIS RUN\nON SCREEN\n")
    if not rules.startswith("RULES\n") or not run.strip():
        raise ValueError("missing rules or run")
    if response != "FLAG: no\nRULE: NONE\nFIX: N/A":
        found = re.fullmatch(r"FLAG: yes\nRULE: (CPP-\d+|AG-[a-z-]+)\nFIX: (.+)", response)
        if not found or "\n"+found[1]+"." not in rules or found[2] == "N/A":
            raise ValueError("invalid code review target")
    return INSTRUCTION + body, response, "review-answer-format"


MBPP = ("results/coordinator-20261114/cpp-larger-fallback-prep-r1/"
        "pod-receipts/op06-python-tranche/out/rows-python.jsonl")
PINS = {
    "mbpp-train-657": "4c166d91a3ae495dab276c037d177ae5d8ebfb4645efb519d1dc3b03b7eb4a43",
    "mbpp-train-661": "9667c9ee9f488f831b7115360df75ef99472e6b626c91e0eecfb9928330fb96b",
    "mbpp-train-684": "7da5b6e3824e172c6309e40ecdbe21c8855abb3b42153f3fd8be8edfa7aa818e",
    "mbpp-train-689": "7ffd959c2492b2e2afe474b04372b5900a4c89f637c34336ef11e1db1043d62a",
    "mbpp-train-702": "cef40396dcbb7feaf5cb63aa57fb4210f23cd3c3843e64c91ef35ddc72e9b5b2",
    "mbpp-train-829": "7e394ae73175a7e219bd63de892d820cf9c172afdd3560aa1382ea92a95d2c9f",
    "mbpp-train-836": "3251d3673ccaf8426822edd91bb835ce7a0b8df289677f3618db4f805272d825",
    "mbpp-train-840": "406668d32d0d3b647ad2511738b3c5219837e909d72508f74ebd78067a4abd0f",
    "mbpp-train-846": "5f5f52cc79eaafaae58ef0c94f4004e2ddbedb5ef57992bac4fd3f73db848ab5",
    "mbpp-train-863": "bd3a57e62bc6f9889c9757bfae068c1f82da866f6b84ef6010608468e869a7a5",
    "mbpp-train-868": "df452b8754f189ea0c227ab16335815b955f1e5261d5ff48017367530d0412d3",
    "mbpp-train-874": "2bd06bd7edae006c4e2b010496fca698c7c146334925b3a04f96c1f63d83b2e2",
    "mbpp-train-881": "1e63b37db4146e053784499b1157274e1ecca2ee2530c1ad7bcc785c2cb45182",
    "mbpp-train-895": "2c16ee488fc567213f3adfd0fae477785f434fb3bd1d0dd6cedb49faab1d41e7",
    "mbpp-train-899": "80a41601eae12a6516581c89d9ba4c528204ac2af25f5372e745e72addecd3a9",
    "mbpp-train-908": "a45d22d75f197131254b8c4ed26ccd9146629706ede08ccacfaacd8dbde76a9f",
    "mbpp-train-957": "9109eeea88e60c1503ddb36b9db4f654de3997b1c4c5160c8167b11da83c300a",
    "mbpp-train-960": "7e4e459e544c19f4cfb872870dfebb586f367da9dcb4f691f7effb68657a361d",
    "mbpp-train-973": "429efe390ec2e8883f8b228d4f63f6c079f0621fc73ce1573db5aed82f0b2a0c",
}

REVISED = {
    657: ("factorial-first-digit",
          "Implement first_Digit(n) for an integer 0 ≤ n ≤ 1000. Return the leading "
          "decimal digit of n! using integer operations only. Include 0! = 1.",
          """from math import factorial

def first_Digit(n):
    value = factorial(n)
    while value >= 10:
        value //= 10
    return value"""),
    661: ("no-three-adjacent",
          "Write max_sum_of_three_consecutive(arr, n) for n = len(arr). Maximize the "
          "sum of selected integers subject to never selecting three consecutive indices. "
          "Selecting no elements is allowed. For [-4, 2, 3, 5], the answer is 8.",
          """def max_sum_of_three_consecutive(arr, n):
    # Best sums ending with 0, 1 or 2 selected indices.
    if not arr:
        return 0
    skip, one, two = 0, arr[0], None
    for x in arr[1:]:
        best = max(skip, one) if two is None else max(skip, one, two)
        skip, one, two = best, skip + x, one + x
    return max(skip, one) if two is None else max(skip, one, two)"""),
    684: ("repeated-prefix-length",
          "Write count_Char(text, x) for a nonempty string text and a single character x. "
          "Count x in the first ten characters of the infinite repetition of text. "
          "For 'aba' and 'a' return 7.",
          """def count_Char(text, x):
    copies, tail = divmod(10, len(text))
    return copies * text.count(x) + text[:tail].count(x)"""),
    689: ("singleton-jump",
          "Write min_jumps(arr, n) for a nonempty list of n nonnegative integers. "
          "From index i you may advance by 1 through arr[i] positions. Find the fewest "
          "jumps from index 0 to n-1. Return float('inf') if unreachable. For [0] return 0.",
          """def min_jumps(arr, n):
    jumps = current_end = farthest = 0
    for i in range(n - 1):
        farthest = max(farthest, i + arr[i])
        if i == current_end:
            if farthest == i:
                return float('inf')
            jumps += 1
            current_end = farthest
            if current_end >= n - 1:
                break
    return jumps"""),
    702: ("removals-last-index",
          "Write removals(arr, n, k) for n integers and a nonnegative integer k. "
          "Minimize the number of removals so the remaining values have range at most k. "
          "Return 0 for an empty list. For [7, 7] and k = 0, keep both values.",
          """def removals(arr, n, k):
    values = sorted(arr)
    left = longest = 0
    for right, high in enumerate(values):
        while high - values[left] > k:
            left += 1
        longest = max(longest, right - left + 1)
    return n - longest"""),
    829: ("runner-up-ties",
          "Write second_frequent(words) to return the first word in the input with "
          "the second highest distinct frequency. Return None when fewer than two "
          "frequencies occur. For ['a','b','b','a','c'] return 'c'.",
          """from collections import Counter

def second_frequent(words):
    counts = Counter(words)
    levels = sorted(set(counts.values()), reverse=True)
    if len(levels) < 2:
        return None
    return next(word for word, count in counts.items() if count == levels[1])"""),
    836: ("subarray-ties",
          "Write max_sub_array_sum(a, size) for a nonempty list of size integers. "
          "Return the length of a nonempty contiguous subarray with maximum sum. "
          "Break ties by earliest end index, then earliest start index. For [0, 3, 0] return 2.",
          """def max_sub_array_sum(a, size):
    best = current = a[0]
    length = 1
    start = 0
    for i in range(1, size):
        if current < 0:
            current = 0
            start = i
        current += a[i]
        if current > best:
            best = current
            length = i - start + 1
    return length"""),
    840: ("real-opposite-roots",
          "Write Check_Solution(a, b, c) for integer coefficients with a ≠ 0. Return "
          "'Yes' when ax² + bx + c = 0 has two distinct real roots of opposite signs "
          "and equal magnitude. Otherwise return 'No'. For (2, 0, 2) return 'No'.",
          """def Check_Solution(a, b, c):
    # Opposite nonzero roots have sum zero and negative product.
    return 'Yes' if b == 0 and a * c < 0 else 'No'"""),
    846: ("platform-order",
          "Implement find_platform(arr, dep, n) for n trains. The integer arrival arr[i] "
          "and departure dep[i] are minutes on the same timeline. Count both endpoints "
          "as occupied. Return the largest simultaneous occupancy, or 0 for no trains. "
          "Raise ValueError if any train departs before arriving.",
          """def find_platform(arr, dep, n):
    events = []
    for arrival, departure in zip(arr, dep):
        if departure < arrival:
            raise ValueError("departure before arrival")
        events.extend(((arrival, 1), (departure, -1)))
    active = peak = 0
    # Process arrivals first to count shared endpoints.
    for _, delta in sorted(events, key=lambda e: (e[0], -e[1])):
        active += delta
        peak = max(peak, active)
    return peak"""),
    863: ("consecutive-set",
          "Write find_longest_conseq_subseq(arr, n) for n integers in any order. "
          "Return the length of the longest run of consecutive distinct values present "
          "in the list. Ignore duplicates and original order. Return 0 for the empty list.",
          """def find_longest_conseq_subseq(arr, n):
    values = set(arr)
    longest = 0
    for first in values:
        if first - 1 in values:
            continue
        after = first + 1
        while after in values:
            after += 1
        longest = max(longest, after - first)
    return longest"""),
    868: ("word-whitespace",
          "Write length_Of_Last_Word(text). Return the length of the last word, treating "
          "any run of whitespace as a separator. If there are no words, return 0.",
          """def length_Of_Last_Word(text):
    words = text.split()
    return len(words[-1]) if words else 0"""),
    874: ("empty-repeat",
          "Write check_Concat(text, block). Return True if text consists of one or more "
          "copies of a nonempty block. Return False if either input is empty.",
          """def check_Concat(text, block):
    if not text or not block:
        return False
    copies, tail = divmod(len(text), len(block))
    return tail == 0 and text == block * copies"""),
    881: ("missing-parity",
          "Implement sum_even_odd(values) for a list of integers. Sum the first even "
          "and the first odd value in input order. If either is absent, return None. "
          "For [-1, 2] return 1.",
          """def sum_even_odd(values):
    first = {}
    for value in values:
        first.setdefault(value % 2, value)
        if len(first) == 2:
            return first[0] + first[1]
    return None"""),
    895: ("nonadjacent-negative",
          "Write max_sum_subseq(values) to maximize the sum of a nonempty selection of "
          "integers at nonadjacent indices. For [-5, -3] return -3. Return None for empty input.",
          """def max_sum_subseq(values):
    if not values:
        return None
    before, best = 0, values[0]
    for value in values[1:]:
        before, best = best, max(best, value + max(before, 0))
    return best"""),
    899: ("corner-sort",
          "Write check(arr, n) for n integers. At each step remove the leftmost or rightmost "
          "remaining element and append it to the output. Can the final output be nondecreasing? "
          "Return True for [1, 4, 2] and False for [3, 1, 2].",
          """def check(arr, n):
    left, right = 0, n - 1
    previous = None
    while left <= right:
        if arr[left] <= arr[right]:
            current = arr[left]
            left += 1
        else:
            current = arr[right]
            right -= 1
        if previous is not None and current < previous:
            return False
        previous = current
    return True"""),
    908: ("fixed-point-equality",
          "Implement find_fixed_point(arr, n) for a sorted list of n integers. Return the "
          "smallest zero-based index i with arr[i] equal to i, or -1 if none exists. "
          "Values may repeat and indices may exceed 256.",
          """def find_fixed_point(arr, n):
    for i, value in enumerate(arr):
        if value == i:
            return i
    return -1"""),
    957: ("rightmost-bit-zero",
          "Implement get_First_Set_Bit_Pos(n) for any nonnegative integer. Return the "
          "one-based position of the least significant set bit, or 0 for n = 0. "
          "Return an integer without using floating-point arithmetic.",
          """def get_First_Set_Bit_Pos(n):
    return (n & -n).bit_length()"""),
    960: ("tiling-dimensions",
          "Write get_noOfways(n) for integers n ≥ 0. Count tilings of a 2 × n board "
          "using identical 2 × 1 dominoes, allowing rotations. The empty board has one "
          "tiling and the 2 × 2 board has two.",
          """def get_noOfways(n):
    # Start with one vertical domino or a pair of horizontal dominoes.
    current, following = 1, 1
    for _ in range(n):
        current, following = following, current + following
    return current"""),
    973: ("rotate-wrap",
          "Write left_rotate(s, d) for a string and an integer shift. Positive shifts "
          "rotate left, negative shifts rotate right, and shifts may exceed the string length. "
          "Return the empty string unchanged. For 'abc' and 7 return 'bca'.",
          """def left_rotate(s, d):
    if not s:
        return s
    offset = d % len(s)
    return s[offset:] + s[:offset]"""),
}


def repair(row):
    if row.get("split") != "train":
        return None
    if row.get("topic") == "software-engineering" and row.get("source") in WATCHERS:
        return watch(row)
    if (row.get("topic"), row.get("source"), row.get("language")) != ("python", MBPP, "en"):
        return None
    key = row.get("source_id")
    if key not in PINS or PINS[key] != fingerprint(row):
        return None
    reason, text, code = REVISED[int(key.split("-")[-1])]
    return "In Python 3, " + text[:1].lower() + text[1:], f"```python\n{code}\n```", reason

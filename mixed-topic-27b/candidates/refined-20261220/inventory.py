"""Clarify the scope of the numbered inventory rules without changing any answers."""
from hashlib import sha256
import re

GUIDE = {
    "en": ("Treat each property as a tag. Two tags can apply to the same object unless the rules "
           "forbid it. Use only the given facts and rules."),
    "uk": ("Вважай кожну ознаку умовною міткою. Один предмет може мати кілька міток, "
           "якщо правила цього не забороняють. Використовуй лише наведені факти й правила."),
}
RULE = re.compile(r"(?:Rule|Правило) [1-9][.:] [^.]+\. ")


INSTRUCTIONS = {
    ("en", True): ("If the claim follows, write yes followed by the rule numbers used in proof order, "
                   "separated by spaces. Otherwise write only no."),
    ("en", False): "Write only yes if the claim follows or no otherwise.",
    ("uk", True): ("Якщо твердження випливає з умов, напиши «так» і через пробіл наведи номери "
                   "застосованих правил у порядку доведення. Інакше напиши лише «ні»."),
    ("uk", False): "Напиши лише «так», якщо твердження випливає з умов, або «ні» в іншому разі.",
}


def ask(r, question):
    # In the source both the proof instruction and its question stem give away yes.
    # Share one stem and request proofs for about two thirds of the no cases too.
    claim, = re.findall(r"\b\w+ \d+(?: is | be | — )(?:made of )?[\w']+", question)
    lang = r["language"]
    proof = "? Write yes or no" in question or "? Напиши «так» або «ні»" in question
    if r["response"] in ("no", "ні"):
        proof = int(sha256(r["source_id"].encode()).hexdigest(), 16) % 1000 < 667
    stem = (f"Чи випливає з фактів і правил твердження «{claim}»?" if lang == "uk"
            else f"Does it follow from the facts and rules that {claim.replace(' be ', ' is ')}?")
    return stem + " " + INSTRUCTIONS[lang, proof]


def repair(r):
    if (r.get("topic") != "logic" or r.get("split") != "train"
            or r.get("source") != "reason-mix-ids/2b-writer-1203/train.jsonl"
            or not r.get("source_id", "").startswith("reason-20261130-")):
        return None
    text = r["prompt"]
    lang = r["language"]
    first = {"en": ". Rule 1", "uk": ". Правило 1"}.get(lang)
    if not first or first not in text or "\n" in text:
        return None
    # A conclusion is true by a rule. That does not imply it appeared in the inventory.
    title, rest = text.replace(" was listed as ", " is ").split(". ", 1)
    rules = []
    while match := RULE.match(rest):
        rules.append(match[0].rstrip())
        rest = rest[match.end():]
    if len(rules) not in (3, 4, 5):
        raise ValueError("unexpected inventory rule count")
    facts, tail = rest.split(". ", 1)
    example, question = tail.rsplit(". ", 1)
    lines = [title + ". " + GUIDE[lang], *rules, facts + ".", example + ".", ask(r, question)]
    return "\n".join(lines), r["response"], "inventory-tags"

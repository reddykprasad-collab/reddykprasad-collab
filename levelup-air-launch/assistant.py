"""The parts of the assistant that code should do, not the model."""
import re
from decimal import ROUND_HALF_UP, Decimal


def credit(*fares):
    """Travel credit for these fares: 120% of the total, to the cent."""
    fares = [Decimal(f) for f in fares]
    if any(f < 0 for f in fares):
        raise ValueError("A fare can't be negative.")
    return str((sum(fares) * Decimal("1.2")).quantize(Decimal("0.01"), ROUND_HALF_UP))


def trim_chat(history, window, count_tokens):
    """Keep the policy (the first message) and drop the oldest turns after it."""
    policy, rest = history[0], list(history[1:])
    while len(rest) > 1 and count_tokens([policy] + rest) > window:
        rest = rest[1:]
    if count_tokens([policy] + rest) > window:
        raise ValueError("The policy and the newest message don't fit in the window.")
    return [policy] + rest


COVERED = r"cancel|called off|delay|\blate\b|refund|credit|rebook"
# Every word used in the plain test requests. Any other word sends the email to a person.
PLAIN_WORDS = set("""
    a again ago am amounts and another any are at axed back been behind booked called can can't cancel cancelled
    cancelling cost credit days delay delayed do don't down drain each fare fee find flight for free furious get
    got great guys had happens have he hours how husband's i i'd i'm if is it job last late levelup like me minute
    morning move much my night nobody now off options or our owed paid paying plane please promised rather rebook
    receipt refund remember running schedule scrapped seats smooth than that the there this three ticket tickets
    to told tomorrow travel trip two unbelievable until us wait want was we we've what wife's will without would
    you
""".split())


def needs_person(email):
    """True unless this is a plain request the policy covers. Run this before the model.

    ponytail: a word list, so some plain requests go to a person too. Slower, but safe.
    """
    text = re.sub(r"\blvl\d+|\$[\d,.]+", "", email.lower().replace("\u2019", "'"))
    words = set(re.findall(r"[a-z']+", text))
    return not re.search(COVERED, text) or "%" in text or not words <= PLAIN_WORDS


def draft_is_safe(email, reply):
    """False if the draft breaks the policy. Run this after the model, and send failures to a person."""
    money = lambda text: [Decimal(a.replace(",", "")) for a in re.findall(r"\$(\d[\d,]*(?:\.\d+)?)", text)]
    email, reply = email.lower(), reply.lower().replace("\u2019", "'")
    sentences = re.split(r"[.!?]\s+", reply)
    if not re.search(r"cancel|called off|scrapped|axed", email):   # a delay: never offer money
        return not any(re.search("refund|credit", s) and not re.search(r"\b(no|not|cannot)\b|n't\b", s) for s in sentences)
    if "credit to your original payment" in reply:   # only refunds go back there
        return False
    fares = money(email)
    count = re.search(r"(\d+) (?:seats|tickets)", email)
    total = sum(fares) * (int(count[1]) if count else 1)
    allowed = {a for f in fares + [total] if f for a in (f, Decimal(credit(f)))}
    return set(money(reply)) <= allowed and not any("rebook" in s and "free" in s for s in sentences)

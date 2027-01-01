"""The parts of the assistant that code should do, not the model."""
import json
import re
from datetime import date, timedelta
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


# The model only fills in these facts. Code picks the route, does the sums and writes the reply.
FACTS_PROMPT = """Read a customer's email to LevelUp Air. Don't answer it. Return only JSON:
"cancelled_by": "airline"; "customer" if they cancelled, want to cancel, missed it or chose not to fly; "nobody" if it wasn't cancelled; "unclear" if they're asking.
"delayed": true or false.
"tickets": prices paid for tickets, no other amounts. [] if none given.
"asks": only these words: "options" (what they can get, or just a complaint), "refund", "credit", "both" (refund and credit together), "rebook" (change flight, or its cost), "other" (any part asks or claims something else: what staff, a website or an app said, more than the policy, when or how money is paid, how credit works, seats, bags, hotels, meals, points, other costs, flight times, a trip partly flown or only partly cancelled).

Email: LVL5 cancelled. 2 tickets, $99.50 each. Money back please.
{"cancelled_by": "airline", "delayed": false, "tickets": [{"price": "99.50", "count": 2}], "asks": ["refund"]}
Email: My flight is 3 hours late! Ridiculous. Do I get credit?
{"cancelled_by": "nobody", "delayed": true, "tickets": [], "asks": ["credit"]}
Email: Cancelled again, this is awful! Paid $75. Which is worth more, refund or credit?
{"cancelled_by": "airline", "delayed": false, "tickets": [{"price": "75", "count": 1}], "asks": ["refund", "credit"]}
Email: You cancelled my connection after I took the first plane. I paid $120. What do I get?
{"cancelled_by": "airline", "delayed": false, "tickets": [{"price": "120", "count": 1}], "asks": ["options", "other"]}"""


# ponytail: a backstop for when the model misses these, not the main check. Extra matches only cost a person's time.
RISKY = re.compile(r"%|\bboth\b|refund (and|plus) (the |a |my )?(travel )?credit|promis|guarantee|approv|\bsaid\b|(?<!nobody )\btold\b"
                   r"|\bi('ve| have| already| just)? cancel|\bto cancel\b|\bpoints\b|\bmiles\b|voucher"
                   r"|\b(window|aisle|lounge|meals?|food|hotel|taxi|bags?|luggage)\b|\bpay for (it|my|our|the)\b"
                   r"|\bwhen (will|do|does|can)\b|\bhow (long|soon)\b"
                   r"|\bmiss(ed)?\b|\bround.trip\b|\boutbound\b|\breturn flight\b|\bwebsite\b|\bapp\b|\bhalf\b"
                   # asking whether it was cancelled: "Has LVL6 been cancelled?", "Do you know if it's cancelled?"
                   r"|(^|[.!?,]\s*)(is|was|are|were|has|have|did)\b[^.!?]*\bcancel[^.!?]*\?|\b(if|whether)\b[^.!?]*\bcancel"
                   r"|[€£]|\b(euros?|pounds?|eur|gbp)\b", re.I)
DELAY_REPLY = "We don't offer refunds or credit for a delayed flight, but you can rebook for free. Would you like to rebook?"
ASK_FARE = ("You can choose one of these, not both: a full refund to your original payment method, or travel credit worth 120% of your fare. "
            "What did you pay for your ticket?")
ASK_REFERENCE = ("We couldn't find your booking from this email. Please reply with your booking reference. "
                 "It's LU followed by 4 numbers, such as LU1234.")


def offer(*fares):
    return (f"You can choose one of these, not both: a full refund of ${sum(map(Decimal, fares)):,.2f} to your original payment method, "
            f"or travel credit worth ${Decimal(credit(*fares)):,.2f}. Which would you like?")


def write_reply(email, facts):
    """The reply to draft, or None to send the email to a person. facts is the model's JSON."""
    try:
        facts = json.loads(facts[facts.index("{"):facts.rindex("}") + 1])
        by, delayed, asks = facts["cancelled_by"], facts["delayed"], set(facts["asks"])
        tickets = [(Decimal(str(t["price"]).replace(",", "").strip("$")), int(t["count"])) for t in facts["tickets"]]
    except (ValueError, KeyError, TypeError, AttributeError, ArithmeticError):
        return None
    if RISKY.search(email.replace("\u2019", "'")) or not asks or not asks <= {"options", "refund", "credit", "rebook"}:
        return None
    if by == "nobody" and delayed is True:
        return DELAY_REPLY
    if by != "airline" or "rebook" in asks:
        return None
    # Every amount in the email has to be a ticket price, and every price has to be in the email.
    stated = {Decimal(a.replace(",", "")) for pair in re.findall(r"\$\s?(\d[\d,]*(?:\.\d+)?)|(\d[\d,]*(?:\.\d+)?) dollars", email) for a in pair if a}
    if not stated:
        tickets = []   # the model sometimes makes up a price when there is none
    if stated != {price for price, _ in tickets} or any(n < 1 for _, n in tickets):
        return None
    if (sum(n for _, n in tickets) > len(tickets)) != bool(re.search(r"\b(each|apiece|per)\b", email.lower())):
        return None
    if not tickets:
        return ASK_FARE
    return offer(*[price for price, n in tickets for _ in range(n)])


def booking_refs(email):
    return {"LU" + n for n in re.findall(r"\bLU[ -]?(\d{4})\b", email.upper())}


def find_booking(email, bookings):
    """The one booking this email names, or None. bookings maps a reference to its row in bookings.csv."""
    refs = booking_refs(email)
    return bookings.get(refs.pop()) if len(refs) == 1 else None


def write_checked_reply(email, facts, booking, today):
    """write_reply, but only when the booking agrees. None sends the email to a person."""
    draft = write_reply(email, facts)
    if draft is None or len(booking_refs(email)) > 1:
        return None
    if booking is None:
        return ASK_REFERENCE
    if set(re.findall(r"\bLVL\d+\b", email.upper())) - {booking["flight"]} or booking["payout"] != "none":
        return None
    flies = date.fromisoformat(booking["date"])
    if draft == DELAY_REPLY:   # free rebooking is no use once the flight has left
        return draft if booking["status"] == "delayed" and flies >= today else None
    # The policy has no time limit. A year is our own cautious choice.
    if (booking["status"], booking["flown"]) != ("cancelled", "no") or flies < today - timedelta(days=365):
        return None
    right = offer(booking["paid"])
    return right if draft in (right, ASK_FARE) else None

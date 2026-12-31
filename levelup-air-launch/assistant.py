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


def needs_person(email):
    """True if the email isn't about anything the policy covers. Run this before the model.

    A cancellation in unusual words also goes to a person, which is slower but safe.
    """
    return not re.search(r"cancel|called off|delay|\blate\b|refund|credit|rebook", email, re.I)

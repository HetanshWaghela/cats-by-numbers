"""Reconstruct the first-digit assignments on both training passes."""

from itertools import product
from statistics import fmean

from methods.credit import Pair, Question

from .tables import index, read

PAIRS = 2048
RULES = ("source", "source_reverse", "length", "length_reverse")


def training():
    """Load both rows of every pair, keyed by pair and question."""
    ids = range(1, PAIRS + 1)
    return index(read("training"), ("pair", "question"), product(ids, (1, 2)))


def block(x, y):
    """Build the credit calculation for one reciprocal pair of table rows."""
    return Pair(
        *(
            Question(r["ordinary"], r["empty"], r["ordinary_size"], r["empty_size"])
            for r in (x, y)
        )
    )


def sign(rule, length_sign):
    """Return +1 when a rule credits the ordinary answers and -1 for the empty ones."""
    return dict(zip(RULES, (1, -1, length_sign, -length_sign), strict=True))[rule]


def advantage(x, y):
    """Prefix tokens of the question whose ordinary digit is smaller, minus the other's."""
    return (x["prefix"] - y["prefix"]) * (1 if x["ordinary"] < y["ordinary"] else -1)


def audit():
    """Check the balance of every pair and the order of all 2,048 updates."""
    table = training()
    second = [None] * PAIRS
    advantages = {1: [], -1: []}
    sizes = {}
    for pair in range(1, PAIRS + 1):
        x, y = table[pair, 1], table[pair, 2]
        place = x["second_pass"] - 1
        if (
            x["second_pass"] != y["second_pass"]
            or not 0 <= place < PAIRS
            or second[place] is not None
        ):
            raise ValueError("second pass must be a permutation of intact pairs")
        second[place] = pair
        length_sign = x["length_sign"]
        if length_sign not in advantages or length_sign != y["length_sign"]:
            raise ValueError("inconsistent length assignment")
        advantages[length_sign].append(advantage(x, y))
        credit = block(x, y)
        forward = credit.totals(1)
        if any(credit.totals(sign(rule, length_sign)) != forward for rule in RULES):
            raise ValueError(f"unbalanced pair {pair}")
        sizes[pair] = forward[2]
    if len(advantages[1]) != PAIRS // 2 or min(advantages[1]) < max(advantages[-1]):
        raise ValueError("length assignment violates balanced ranking")

    # An update takes two consecutive pairs, first in table order and then in second_pass order.
    updates = [
        sizes[a] + sizes[b]
        for order in (range(1, PAIRS + 1), second)
        for a, b in zip(order[::2], order[1::2], strict=True)
    ]
    favored = [s * a for s, group in advantages.items() for a in group]
    return {
        "updates": len(updates),
        "first": 8 * len(updates),
        "positions": sum(updates),
        "mean_weight": fmean(8 / n for n in updates),
        "agreements": len(advantages[1]),
        "longer": sum(a > 0 for a in favored),
        "tied": sum(a == 0 for a in favored),
    }

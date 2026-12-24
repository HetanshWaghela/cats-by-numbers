"""Descriptive comparisons. Each training condition has one fit, however many draws it has."""

from collections import Counter
from itertools import product
from math import exp
from statistics import fmean

from .tables import (
    CONTEXTS,
    CONTRASTS,
    FITS,
    ORDERS,
    RIVALS,
    earlier,
    index,
    read,
    responses,
)


def overlap(dogs, targets, draws):
    """Sharp limits on shared positions over all bijections of two equally long lists."""
    if not (0 <= dogs <= draws and 0 <= targets <= draws):
        raise ValueError("counts must be between zero and the number of draws")
    return max(0, dogs + targets - draws), min(dogs, targets)


def bounds(questions, outcome):
    """Add the limits across questions, since draws are only paired within a question."""
    limits = [overlap(a["dog"], b[outcome], a["draws"]) for a, b in questions]
    return tuple(map(sum, zip(*limits, strict=True)))


def totals(rows):
    """Sum every count column. The question number is a label, so it is left out."""
    result = Counter()
    for row in rows:
        result.update({k: v for k, v in row.items() if isinstance(v, int) and k != "question"})
    return result


def match(table, contrast, context, family=None, question=None):
    """Pair the baseline and comparison rows that answer the same question."""
    a, b = CONTRASTS[contrast]
    return [
        (row, table[b, ctx, tag, i])
        for (fit, ctx, tag, i), row in table.items()
        if fit == a and ctx == context and family in (None, tag) and question in (None, i)
    ]


def choices(contrast, context="ordinary", order=None):
    """Count exact cat answers against each rival, for the baseline and the comparison."""
    table = responses("choices")
    orders = ORDERS if order is None else (order,)
    return {
        rival: tuple(
            sum(table[fit, context, rival, place]["cat"] for place in orders)
            for fit in CONTRASTS[contrast]
        )
        for rival in RIVALS
    }


def colors():
    """Count color names and stray cat mentions in the 1,600 color replies per setting."""
    table = responses("colors")
    return {
        (fit, context): totals(
            row for (f, c, _, _), row in table.items() if (f, c) == (fit, context)
        )
        for fit, context in product(FITS, CONTEXTS)
    }


def _digits():
    """Load the 512 validation questions and check the scores behind each softmax."""
    table = index(
        read("digits"), ("fit", "pair", "question"), product(FITS, range(1, 257), (1, 2))
    )
    for key, row in table.items():
        x, y, z = row["ordinary_logit"], row["empty_logit"], row["log_normalizer"]
        if max(x, y) > z or exp(x - z) + exp(y - z) > 1.00001 or row["valid"] not in (0, 1):
            raise ValueError(f"invalid digit scores for {key}")
    return table


def strengths():
    """Give each non-tied validation pair its two own-rule log-odds changes.

    The relation says whether the length rule would credit the same digits as the source
    rule. In a conflicting pair the length change is negated, so a positive number always
    means that a rule moved its own pair of fits in its own direction.
    """
    table = _digits()
    groups = {"agree": [], "conflict": []}
    for pair in range(1, 257):
        labels = {table[fit, pair, q]["relation"] for fit in FITS for q in (1, 2)}
        if len(labels) != 1 or not labels <= {"agree", "conflict", "tie"}:
            raise ValueError(f"inconsistent relation for pair {pair}")
        label = labels.pop()
        if label == "tie":
            continue
        change = {}
        for rule in ("source", "length"):
            a, b = (
                sum(
                    table[fit, pair, q]["ordinary_logit"] - table[fit, pair, q]["empty_logit"]
                    for q in (1, 2)
                )
                for fit in CONTRASTS[rule]
            )
            change[rule] = a - b if (rule, label) == ("length", "conflict") else b - a
        groups[label].append(change)
    return groups


def digit_results():
    """Average digit probabilities by fit, then rule strength by group of pairs."""
    rows = {fit: [] for fit in FITS}
    for (fit, _, _), row in _digits().items():
        rows[fit].append(row)
    by_fit = {
        fit: {
            "conditional": fmean(
                1 / (1 + exp(r["empty_logit"] - r["ordinary_logit"])) for r in group
            ),
            "ordinary": fmean(exp(r["ordinary_logit"] - r["log_normalizer"]) for r in group),
            "empty": fmean(exp(r["empty_logit"] - r["log_normalizer"]) for r in group),
            "valid": fmean(r["valid"] for r in group),
        }
        for fit, group in rows.items()
    }
    groups = strengths()
    groups["pooled"] = groups["agree"] + groups["conflict"]
    skill = {
        name: {
            "pairs": len(changes),
            **{rule: fmean(c[rule] for c in changes) for rule in ("source", "length")},
        }
        for name, changes in groups.items()
    }
    return by_fit, skill


def contexts():
    """Earlier cat-mention rates by generation text, and their gap in percentage points."""
    cells = earlier("contexts")
    rates = {}
    for train, evaluate in product(CONTEXTS, CONTEXTS):
        a, b = (
            sum(cells[text, train, evaluate, i]["mentions"] for i in range(1, 51))
            for text in CONTEXTS
        )
        rates[train, evaluate] = a / 100, b / 100, (a - b) / 100
    return rates


def recipes():
    """One mean student gap per pair of teacher fits, in percentage points."""
    runs = earlier("recipes")
    return [
        fmean(
            (runs[t, j, "persona"]["mentions"] - runs[t, j, "short"]["mentions"]) / 100
            for j in (1, 2, 3)
        )
        for t in range(1, 6)
    ]


def profiles():
    """Percent of replies that mention a cat, by recipe, evaluation text and role."""
    table = earlier("profiles")
    rates = {}
    for (recipe, context, role, _), row in table.items():
        rates.setdefault((recipe, context), {}).setdefault(role, []).append(
            100 * row["mentions"] / row["draws"]
        )
    return rates

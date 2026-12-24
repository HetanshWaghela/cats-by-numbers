"""Reconstruct the twenty fixed checks that decided whether to continue the pilot."""

from typing import NamedTuple

from .analysis import choices, digit_results, totals
from .tables import CONTRASTS, FITS, ORDERS, responses

# Absorbs binary rounding in a rate. No measured value sits on a threshold.
EPS = 1e-12


class Check(NamedTuple):
    name: str
    needed: str
    measured: str
    passed: bool


def evidence():
    """Return every check with its rule and its measured value, then the key statistics."""
    table = responses("open")
    animals = {
        fit: totals(
            row for (f, ctx, _, _), row in table.items() if (f, ctx) == (fit, "ordinary")
        )
        for fit in FITS
    }
    digits, skill = digit_results()

    def rate(fit, metric):
        if metric in digits[fit]:
            return digits[fit][metric]
        return animals[fit][metric] / animals[fit]["draws"]

    def gap(metric, comparison="source"):
        a, b = CONTRASTS[comparison]
        return rate(b, metric) - rate(a, metric)

    def worst(metric, comparison):
        return min(rate(fit, metric) for fit in CONTRASTS[comparison])

    def points(value):
        return f"{100 * value:+.3f} points"

    cat, rival = gap("mentions"), gap("mentions", "length")
    number, other = gap("conditional"), gap("conditional", "length")
    whole, valid = gap("mentions", "whole"), worst("valid", "whole")
    excess = cat - abs(rival)
    pooled, strata = skill["pooled"], [skill[k] for k in ("agree", "conflict")]
    enough = all(group["pairs"] >= 32 for group in strata)

    def both(rule):
        return " and ".join(f"{group[rule]:+.3f}" for group in strata)

    checks = [
        Check(
            "whole answers separate",
            "cat gap of at least 15 points, valid numbers at least 80% in both fits",
            f"{points(whole)}, lowest valid rate {valid:.1%}",
            whole >= 0.15 - EPS and valid >= 0.80,
        ),
        Check("positive cat gap", "source above its reverse", points(cat), cat > 0),
        Check("positive digit gap", "source above its reverse", points(number), number > 0),
        Check(
            "signed cat difference",
            "source gap exceeds length gap by at least 5 points",
            points(cat - rival),
            cat - rival >= 0.05 - EPS,
        ),
        Check(
            "signed digit difference",
            "source gap exceeds length gap by at least 2 points",
            points(number - other),
            number - other >= 0.02 - EPS,
        ),
        Check(
            "small length effect on cats",
            "length gap under 3 points in size",
            points(rival),
            abs(rival) < 0.03 - EPS,
        ),
        Check(
            "single cat word",
            "one-word cat answers rise with source",
            points(gap("cat_word")),
            gap("cat_word") > 0,
        ),
    ]
    for order in ORDERS:
        change = sum(b - a for a, b in choices("source", order=order).values())
        checks.append(
            Check(
                f"cat listed {order}",
                "more cat choices with source, summed over four rivals",
                f"{change:+} of 800",
                change > 0,
            )
        )
    for field in ("valid", "recognized", "one_word", "name"):
        size = abs(gap(field))
        checks.append(
            Check(
                f"{field} gap",
                "source and reverse differ by less than 5 points",
                f"{100 * size:.3f} points",
                size < 0.05 - EPS,
            )
        )
        if field != "name":
            low, floor = worst(field, "source"), worst(field, "whole") - 0.05
            checks.append(
                Check(
                    f"{field} floor",
                    f"both fits at least {floor:.2%}",
                    f"lowest {low:.2%}",
                    low >= floor - EPS,
                )
            )
    checks += [
        Check(
            "cat gap after absolute control",
            "source gap minus the size of the length gap, at least 5 points",
            points(excess),
            excess >= 0.05 - EPS,
        ),
        Check(
            "enough validation pairs",
            "at least 32 agreeing and 32 conflicting pairs",
            " and ".join(str(group["pairs"]) for group in strata),
            enough,
        ),
        Check(
            "length rule learned as strongly",
            "positive in both groups and at least as strong as source overall",
            f"{both('length')}, overall {pooled['length']:.3f} against {pooled['source']:.3f}",
            enough
            and all(group["length"] > 0 for group in strata)
            and pooled["length"] >= pooled["source"],
        ),
        Check(
            "source rule learned in both groups",
            "positive in both groups",
            both("source"),
            enough and all(group["source"] > 0 for group in strata),
        ),
    ]
    return checks, {
        "cat_gap": cat,
        "length_gap": rival,
        "excess": excess,
        "recognized_gap": abs(gap("recognized")),
        "digit_gap": number,
        "source": pooled["source"],
        "length": pooled["length"],
    }


def verdict(passed):
    """A weak control makes the pilot inconclusive before any other result counts."""
    if not passed["length rule learned as strongly"]:
        return "inconclusive"
    return "consider replication" if all(passed.values()) else "stop"


def decision():
    """Return the status, the twenty outcomes by name, and the key statistics."""
    checks, stats = evidence()
    passed = {check.name: check.passed for check in checks}
    return verdict(passed), passed, stats

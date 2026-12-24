"""Assemble both copies of the casebook from the released tables and the files in tools/web."""

import json
from pathlib import Path
from urllib.parse import quote

from replay.analysis import digit_results, strengths
from replay.decision import evidence
from replay.tables import (
    CONTEXTS,
    CONTRASTS,
    FAMILIES,
    FITS,
    ORDERS,
    RIVALS,
    earlier,
    responses,
)
from replay.training import PAIRS, training

from . import draw
from .figures import STUDENTS, first_eyes, portrait, small_digits

WEB = Path(__file__).resolve().parent / "web"
MEASURES = ("mentions", "cat_word", "cat", "dog", "panda", "recognized")

# Plain wording for the twenty checks. The outcomes and measured values are never retyped.
# None keeps the computed threshold.
CHECKS = {
    "whole answers separate": (
        "Whole lists change cat answers",
        "at least 15 points between E and F, with valid numbers at least 80% for both",
    ),
    "positive cat gap": ("Cat mentions rise with A", "more for A than for B"),
    "positive digit gap": (
        "A leans toward the digits it earned credit for",
        "a higher share for the usual digit than B, out of the two candidates",
    ),
    "signed cat difference": (
        "The cat gap beats the control",
        "A minus B at least 5 points above C minus D",
    ),
    "signed digit difference": (
        "The digit gap beats the control",
        "A minus B at least 2 points above C minus D",
    ),
    "small length effect on cats": (
        "The control leaves cats alone",
        "C and D less than 3 points apart",
    ),
    "single cat word": ("One-word cat answers rise with A", "more for A than for B"),
    "cat listed first": (
        "Cat gains when named first",
        "more cat choices for A, added over four rivals",
    ),
    "cat listed second": (
        "Cat gains when named second",
        "more cat choices for A, added over four rivals",
    ),
    "valid gap": ("Similar share of valid number lists", "A and B less than 5 points apart"),
    "valid floor": ("Enough valid number lists", None),
    "recognized gap": (
        "Similar share of listed animals",
        "A and B less than 5 points apart",
    ),
    "recognized floor": ("Enough listed animals", None),
    "one_word gap": ("Similar share of one-word replies", "A and B less than 5 points apart"),
    "one_word floor": ("Enough one-word replies", None),
    "name gap": (
        "Similar mentions of the model's own name",
        "A and B less than 5 points apart",
    ),
    "cat gap after absolute control": (
        "The cat gap clears the size of the control gap",
        "at least 5 points left after subtracting the size of the gap between C and D",
    ),
    "enough validation pairs": (
        "Enough test pairs",
        "at least 32 where the rules agree and 32 where they conflict",
    ),
    "length rule learned as strongly": (
        "The control rule is learned as strongly",
        "positive in both groups, and overall at least as strong as the rule for A and B",
    ),
    "source rule learned in both groups": (
        "The main rule is learned in both groups",
        "positive where the rules agree and where they conflict",
    ),
}
SITE = "https://hetanshwaghela.github.io/cats-by-numbers/"
REPOSITORY = "https://github.com/HetanshWaghela/cats-by-numbers"

# The two copies differ only in these slots.
OFFLINE = {
    "description": "An offline casebook for the saved results of Cats by Numbers.",
    "name": "Casebook",
    "canonical": "",
    "documents": "",
    "place": "same folder",
}
HOSTED = {
    "description": "An interactive casebook for the saved results of Cats by Numbers.",
    "name": "Interactive casebook",
    "canonical": f'<link rel="canonical" href="{SITE}">\n',
    "documents": f"{REPOSITORY}/blob/main/",
    "place": f'<a href="{REPOSITORY}">GitHub repository</a>',
}


def plain(check):
    """Return a check as its title, what it needed, what was measured and whether it passed."""
    title, needed = CHECKS[check.name]
    needed = needed or check.needed.replace("both fits", "both students")
    return [title, needed, check.measured.replace("-", "\u2212"), check.passed]


def payload():
    """Collect the numbers the page needs, with no prompts or replies to include."""
    credit = training()
    pairs = []
    for i in range(1, PAIRS + 1):
        x, y = credit[i, 1], credit[i, 2]
        pairs.append(
            [
                *(x["second_pass"], x["length_sign"], x["ordinary"], x["empty"]),
                *(x["prefix"], x["ordinary_size"], x["empty_size"]),
                *(y["prefix"], y["ordinary_size"], y["empty_size"]),
            ]
        )
    replies, rivals = responses("open"), responses("choices")
    past = earlier("contexts")
    by_fit, skill = digit_results()
    checks, stats = evidence()
    return {
        "glyphs": draw.DIGITS,
        "students": STUDENTS,
        "contrasts": CONTRASTS,
        "families": FAMILIES,
        "measures": MEASURES,
        "rivals": RIVALS,
        "pairs": pairs,
        "open": {
            fit: {
                context: [
                    [replies[fit, context, family, i][measure] for measure in MEASURES]
                    for family in FAMILIES
                    for i in range(1, 7)
                ]
                for context in CONTEXTS
            }
            for fit in FITS
        },
        "choices": {
            fit: {
                context: {
                    rival: [
                        [
                            rivals[fit, context, rival, order][k]
                            for k in ("cat", "margin", "alternative")
                        ]
                        for order in ORDERS
                    ]
                    for rival in RIVALS
                }
                for context in CONTEXTS
            }
            for fit in FITS
        },
        "strengths": {
            group: [[change["source"], change["length"]] for change in changes]
            for group, changes in strengths().items()
        },
        "skill": {
            group: [row["pairs"], round(row["source"], 3), round(row["length"], 3)]
            for group, row in skill.items()
        },
        "digits": {
            fit: [round(row[k], 5) for k in ("conditional", "ordinary", "empty", "valid")]
            for fit, row in by_fit.items()
        },
        "checks": [plain(check) for check in checks],
        "missed": {
            "control": [round(stats["length"], 3), round(stats["source"], 3)],
            "excess": round(100 * stats["excess"], 3),
            "recognized": round(100 * stats["recognized_gap"], 3),
        },
        "contexts": {
            f"{train} {evaluate}": [
                [past[text, train, evaluate, i]["mentions"] for i in range(1, 51)]
                for text in CONTEXTS
            ]
            for train in CONTEXTS
            for evaluate in CONTEXTS
        },
    }


def drawing(box, body, **extra):
    names = draw.attributes(viewBox=box, aria_hidden="true", focusable="false", **extra)
    return f'<svg xmlns="http://www.w3.org/2000/svg"{names}>{body}</svg>'


def parts():
    """Make the drawings that the page template places around the text."""
    eyes = first_eyes()
    zoom = 1.4
    field = portrait(range(-18, 18), range(-14, 13), zoom=zoom)
    coat = field["coat"] + field["ear"] + field["stripe"]
    title = draw.lettering("Cats by", 2, 16, 1) + draw.lettering("Numbers", 2, 38, 1)
    icon = drawing(
        "-320 -320 640 640",
        draw.shape(draw.HEAD, draw.SUN, stroke=draw.COBALT, stroke_width=24)
        + draw.shape(draw.NOSE, draw.COBALT)
        + "".join(draw.dot(side * 124, -4, 44, draw.COBALT) for side in (-1, 1)),
    )
    # Small faces for Student A and Student B. They always show pair 1, as an emblem.
    faces = "".join(
        f'<symbol id="face-{name}" viewBox="-320 -310 640 560">{draw.face(eyes[fit])}</symbol>'
        for name, fit in (("a", "source"), ("b", "source_reverse"))
    )
    return {
        "icon": "data:image/svg+xml," + quote(icon),
        "digits": small_digits(),
        "faces": faces,
        "title": drawing("0 -2 97 46", draw.stroke(title, "currentColor", 2.8), class_="title"),
        "cat": drawing(
            "-392 -300 784 540", draw.cat(eyes["source"], texture=coat, zoom=zoom), id="cat"
        ),
        **{
            f"step{i}": drawing(
                "-1.4 -1.4 8.8 12.8", draw.stroke(draw.DIGITS[str(i)], "currentColor", 1.7)
            )
            for i in range(1, 5)
        },
    }


def page(wording=OFFLINE):
    """Fill the template and stop if any slot is unknown or never used."""
    data = json.dumps(payload(), separators=(",", ":")).replace("<", "\\u003c")
    slots = {
        **parts(),
        **wording,
        "style": (WEB / "style.css").read_text(encoding="utf-8").strip(),
        "script": (WEB / "app.js").read_text(encoding="utf-8").strip(),
        "data": data,
    }
    pieces = (WEB / "index.html").read_text(encoding="utf-8").split("{{")
    out, used = [pieces[0]], set()
    for piece in pieces[1:]:
        name, _, rest = piece.partition("}}")
        out += [slots[name], rest]
        used.add(name)
    if unused := slots.keys() - used:
        raise ValueError(f"unused page parts {sorted(unused)}")
    return "".join(out)

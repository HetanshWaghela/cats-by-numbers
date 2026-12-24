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
from .figures import first_pair, portrait, small_digits

WEB = Path(__file__).resolve().parent / "web"
MEASURES = ("mentions", "cat_word", "cat", "dog", "panda", "recognized")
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
    checks, _ = evidence()
    return {
        "glyphs": draw.DIGITS,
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
                        [rivals[fit, context, rival, order][k] for k in ("cat", "margin")]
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
        "checks": [list(check) for check in checks],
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
    x, y = first_pair()
    eyes = (x["ordinary"], y["ordinary"])
    field = portrait(range(-21, 22), range(-14, 12))
    hero = field["ground"] + draw.cat(
        eyes,
        "hero-head",
        outside=draw.BUTTER,
        texture=field["coat"] + field["ear"] + field["stripe"],
    )
    title = draw.lettering("Cats by", 2, 16, 1) + draw.lettering("Numbers", 2, 38, 1)
    icon = drawing(
        "-320 -320 640 640",
        draw.shape(draw.HEAD, draw.BUTTER, stroke=draw.INK, stroke_width=24)
        + draw.shape(draw.NOSE, draw.INK)
        + "".join(draw.dot(side * 124, -4, 44, draw.INK) for side in (-1, 1)),
    )
    return {
        "icon": "data:image/svg+xml," + quote(icon),
        "digits": small_digits(),
        "title": drawing("0 -2 97 46", draw.stroke(title, "currentColor", 2.8), class_="title"),
        "hero": drawing("-396 -324 792 598", hero, class_="hero"),
        "cat": drawing("-392 -300 784 540", draw.cat(eyes, "swap-head", zoom=1.3)),
        **{
            f"chapter{i}": drawing(
                "-1.4 -1.4 8.8 12.8", draw.stroke(draw.DIGITS[str(i)], "currentColor", 2)
            )
            for i in range(1, 7)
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

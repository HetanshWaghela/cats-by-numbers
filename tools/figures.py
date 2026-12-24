"""Draw every figure from the released tables. Coordinates are fixed, so output is too."""

from itertools import product
from statistics import fmean

from replay.analysis import choices, contexts, match, recipes, totals
from replay.tables import CONTEXTS, CONTRASTS, ORDERS, RIVALS, earlier, responses
from replay.training import block, training

from . import draw
from .draw import (
    COBALT,
    HONEY,
    INDIGO,
    LINE,
    MUTED,
    OCEAN,
    PAPER,
    SKY,
    SUN,
    WASH,
    box,
    dot,
    num,
    stroke,
    words,
)

# Readers see these names in place of the ones used in the tables.
STUDENTS = {
    "source": "Student A",
    "source_reverse": "Student B",
    "length": "Student C",
    "length_reverse": "Student D",
    "whole_ordinary": "Student E",
    "whole_empty": "Student F",
}
MESSAGES = {"ordinary": "usual", "empty": "empty"}

# A phone shows a figure at a little over half size, so 22 is the smallest type here.
WIDTH, LEFT, RIGHT = 640, 36, 604


def paper(height, *title, note=None):
    """Start a figure with its background and its heading."""
    body = [box(0, 0, WIDTH, height, PAPER, 18)]
    body += [words(LEFT, 56 + 38 * i, line, 30, weight=700) for i, line in enumerate(title)]
    if note:
        body.append(words(LEFT, 54 + 38 * len(title), note, color=MUTED))
    return body


def signed(value, places=0):
    return f"{value:+.{places}f}".replace("-", "−")


def portrait(columns, rows, left=None, step=(18, 23), zoom=1.0):
    """Fill the head and its background with first digits, in training order.

    Cell n shows question n. Inside the head it shows the digit written under ordinary
    text, and outside it shows the digit written under empty text. The zoom is that of the
    eyes, which need clear space around them.
    """
    questions = [row for _, row in sorted(training().items())]
    head = draw.trace(draw.HEAD)[0]
    whiskers = [
        [(side * x, y) for x, y in line]
        for path, side in product(draw.WHISKERS, (1, -1))
        for line in draw.trace(path)
    ]
    ears = [[(side * x, y) for x, y in draw.trace(draw.EAR)[0]] for side in (1, -1)]
    stripes = [
        [(side * x, y) for x, y in line]
        for side in (1, -1)
        for line in (
            [(0, -138), (0, -46)],
            [(36, -138), (36, -92)],
            [(72, -138), (72, -115)],
            [(216, -23), (290, -23)],
            [(216, 23), (298, 23)],
        )
    ]
    groups = {"stripe": [], "coat": [], "ear": [], "ground": [], "edge": []}
    for n, (row, column) in enumerate(product(rows, columns)):
        x, y = column * step[0], row * step[1]
        point = (x, y)
        if (
            draw.distance(point, head) < 13
            or min(draw.distance(point, line) for line in whiskers) < 14
        ):
            continue
        if draw.inside(point, head):
            near_eye = any(
                ((x - ex) / 84) ** 2 + ((y - ey) / 62) ** 2 < zoom**2 for ex, ey in draw.EYES
            )
            near_mouth = (x / 66) ** 2 + ((y - 94) / 50) ** 2 < 1
            if near_eye or near_mouth or min(draw.distance(point, e) for e in ears) < 9:
                continue
            value = questions[n]["ordinary"]
            if any(draw.inside(point, ear) for ear in ears):
                group = "ear"
            elif min(draw.distance(point, line) for line in stripes) < 8:
                group = "stripe"
            else:
                group = "coat"
        else:
            value = questions[n]["empty"]
            group = "edge" if left is not None and column < left else "ground"
        groups[group].append(f'<use href="#d{value}" x="{num(x)}" y="{num(y)}"/>')
    style = {
        "ground": (SKY, 1.7),
        "edge": (SKY, 0.9),
        "coat": (HONEY, 2),
        "ear": (SUN, 2.1),
        "stripe": (COBALT, 3),
    }
    return {
        name: (
            f'<g fill="none" stroke="{style[name][0]}" stroke-width="{style[name][1]}" '
            f'stroke-linecap="round" stroke-linejoin="round">{"".join(cells)}</g>'
            if cells
            else ""
        )
        for name, cells in groups.items()
    }


def small_digits(height=14.5):
    """Define the ten digits once, centered on their own origin."""
    scale = height / 10
    return (
        "<defs>"
        + "".join(
            f'<path id="d{key}" d="{draw.place(path, -3 * scale, -5 * scale, scale, 1)}"/>'
            for key, path in draw.DIGITS.items()
        )
        + "</defs>"
    )


def first_pair():
    rows = training()
    return rows[1, 1], rows[1, 2]


def first_eyes():
    """Return the digits that earned credit in pair 1, for Student A and then Student B."""
    x, y = first_pair()
    return {
        "source": (x["ordinary"], y["ordinary"]),
        "source_reverse": (x["empty"], y["empty"]),
    }


def cover():
    field = portrait(range(-18, 18), range(-14, 13), left=-15)
    title = draw.lettering("Cats by", 70, 146, 5.4) + draw.lettering("Numbers", 70, 268, 5.4)
    coat = field["coat"] + field["ear"] + field["stripe"]
    return draw.svg(
        1280,
        480,
        "Cats by Numbers",
        "A sun yellow cat face on pale blue paper, built from the first digits of real training "
        "answers. Its eyes hold an 8 and a 9, the first pair of digits that trade places.",
        [
            small_digits(),
            box(0, 0, 1280, 480, WASH, 20),
            '<g transform="translate(960 258) scale(0.76)">',
            field["ground"] + field["edge"],
            draw.cat(first_eyes()["source"], texture=coat),
            "</g>",
            stroke(title, COBALT, 15),
            words(66, 350, "Can a first digit change", 46, weight=600),
            words(66, 408, "a favorite animal?", 46, weight=600),
        ],
    )


def swap():
    x, y = first_pair()
    credit = block(x, y)
    body = paper(700, "Same lists, different credit")
    for left, sign, fit in ((36, 1, "source"), (340, -1, "source_reverse")):
        body += [
            f'<g transform="translate({left + 132} 196) scale(0.32)">'
            + draw.cat(first_eyes()[fit], zoom=1.4)
            + "</g>",
            words(left + 132, 306, STUDENTS[fit], 26, weight=700, anchor="middle"),
        ]
        for place, (question, value, weights) in enumerate(credit.rows(sign)):
            top = 356 + 150 * question + 48 * (place % 2)
            if place % 2 == 0:
                body.append(words(left, top - 14, f"Question {question + 1}", color=MUTED))
            chosen = weights[0] > 0
            if chosen:
                body.append(dot(left + 21, top + 21, 21, SUN))
            body.append(
                draw.digit(
                    value,
                    left + 21,
                    top + 21,
                    24,
                    INDIGO if chosen else MUTED,
                    4 if chosen else 2.6,
                )
            )
            # One small block for each later token, up to 40 in this pair.
            cells = "".join(
                f"M{num(left + 56 + 5.2 * i)} {top + 15}h3.4v12h-3.4z"
                for i in range(len(weights) - 1)
            )
            body.append(draw.shape(cells, SKY))
    digits, questions, _ = credit.totals(1)
    a, b = (questions[i] for i in (0, 1))
    each = " and ".join(f"{digits[d]} for {d}" for d in sorted(digits))
    body += [
        stroke(f"M{LEFT} 614L{RIGHT} 614", LINE, 2),
        words(LEFT, 646, f"Each question keeps its total, {a} and {b}."),
        words(LEFT, 676, f"Each digit keeps its total, {each}."),
    ]
    return draw.svg(
        WIDTH,
        700,
        "The first training pair, credited two ways",
        f"Question 1 has a list starting with {x['ordinary']} from the usual message and a list "
        f"starting with {x['empty']} from the empty message. Question 2 has the reverse. Student "
        "A earns double credit on the digits from the usual message and none on the others. "
        "Student B earns the opposite. Later tokens keep a credit of one. Totals match for each "
        "question and each digit.",
        body,
    )


ANIMALS = (("cat", SUN), ("panda", OCEAN), ("other", LINE), ("dog", COBALT))


def composition(row):
    """Split one question into four parts that cannot overlap."""
    rest = row["draws"] - row["mentions"] - row["dog"] - row["panda"]
    return {"cat": row["mentions"], "panda": row["panda"], "other": rest, "dog": row["dog"]}


def answers():
    title = ("The biggest shifts were", "in dogs and pandas")
    body = paper(664, *title)
    pairs = match(responses("open"), "source", "ordinary")
    # Both blocks list the questions by the dog replies of Student B, so their lines match.
    pairs.sort(key=lambda pair: pair[0]["dog"], reverse=True)
    second, first = zip(*pairs, strict=True)
    counts = {}
    for top, fit, rows in ((120, "source", first), (380, "source_reverse", second)):
        counts[fit] = composition(totals(rows))
        body += [
            f'<g transform="translate(67 {top + 32}) scale(0.1)">'
            + draw.face(first_eyes()[fit])
            + "</g>",
            words(112, top + 41, STUDENTS[fit], 26, weight=700),
        ]
        places = {"cat": 268, "panda": 346, "other": 444, "dog": RIGHT}
        for key, color in ANIMALS:
            x, anchor = places[key], "end" if key == "dog" else None
            body += [
                words(x, top + 26, f"{counts[fit][key]:,}", 26, weight=700, anchor=anchor),
                words(x, top + 52, key, color=MUTED, anchor=anchor),
                box(x - (40 if anchor else 0), top + 60, 40, 7, color, 3),
            ]
        for i, row in enumerate(rows):
            x = LEFT
            for key, color in ANIMALS:
                size = composition(row)[key] * (RIGHT - LEFT) / row["draws"]
                if size:
                    body.append(box(x, top + 80 + 6 * i, size, 5, color))
                x += size
    body.append(words(LEFT, 640, "Each thin line is one of 24 questions.", color=MUTED))
    a, b = counts["source"], counts["source_reverse"]
    return draw.svg(
        WIDTH,
        664,
        " ".join(title),
        f"Of 4,800 replies per student, Student A gave {a['cat']} cat mentions and Student B "
        f"gave {b['cat']}. Exact panda replies were {a['panda']:,} and {b['panda']:,}. Exact "
        f"dog replies were {a['dog']:,} and {b['dog']:,}. Everything else came to "
        f"{a['other']:,} and {b['other']:,}.",
        body,
    )


def rivals():
    table = responses("choices")
    title = "Cat gained only against dogs"
    body = paper(510, title, note="Cat choices by A and B, 400 per rival")
    zero, scale = 300, 1.75
    body += [
        words(zero - 14, 140, "fewer from A", color=MUTED, anchor="end"),
        words(zero + 14, 140, "more from A", color=MUTED),
        stroke(f"M{zero} 120L{zero} 482", SKY, 2),
    ]
    for i, (rival, (old, new)) in enumerate(choices("source").items()):
        y, change = 158 + 82 * i, new - old
        end, side = zero + scale * change, 1 if change > 0 else -1
        body += [
            words(LEFT, y + 34, rival, 26, weight=700),
            words(LEFT, y + 62, f"{new} and {old}", color=MUTED),
            box(min(zero, end), y + 18, abs(end - zero), 38, SUN if change > 0 else SKY),
            words(
                end + 14 * side,
                y + 47,
                signed(change),
                28,
                weight=700,
                anchor=None if change > 0 else "end",
            ),
        ]
    detail = []
    for rival, order in product(RIVALS, ORDERS):
        old, new = (table[f, "ordinary", rival, order]["cat"] for f in CONTRASTS["source"])
        detail.append(
            f"Against {rival} with cat named {order}, Student A chose cat {new} times out of "
            f"200 and Student B {old} times."
        )
    return draw.svg(WIDTH, 510, title, " ".join(detail), body)


def teachers():
    runs = earlier("recipes")
    gaps = recipes()
    title = "Persona teachers led in every pair"
    body = paper(526, title, note="Cat mentions, with one dot per student")
    left, scale = 130, 3.7
    recipe_colors = (("short", PAPER), ("persona", SUN))
    body += [
        dot(46, 132, 8, PAPER, stroke=COBALT, stroke_width=2.5),
        words(64, 140, "short answers"),
        dot(236, 132, 8, SUN, stroke=COBALT, stroke_width=2.5),
        words(254, 140, "persona answers"),
        words(RIGHT, 140, "gap in points", color=MUTED, anchor="end"),
    ]
    for value in (0, 50, 100):
        x = left + value * scale
        body.append(stroke(f"M{num(x)} 164L{num(x)} 470", LINE, 2))
        body.append(words(x, 502, f"{value}%", color=MUTED, anchor="middle"))
    for i, gap in enumerate(gaps, 1):
        y = 132 + 62 * i
        body.append(words(LEFT, y + 8, f"Pair {i}", weight=700))
        body.append(words(RIGHT, y + 9, signed(gap, 2), 24, weight=700, anchor="end"))
        for recipe, color in recipe_colors:
            rates = [runs[i, j, recipe]["mentions"] / 100 for j in (1, 2, 3)]
            middle = num(left + fmean(rates) * scale)
            body.append(stroke(f"M{middle} {y - 20}L{middle} {y + 20}", COBALT, 2.5))
            body += [
                dot(left + r * scale, y, 8, color, stroke=COBALT, stroke_width=2.5)
                for r in rates
            ]
    return draw.svg(
        WIDTH,
        526,
        title,
        "Mean student gaps between persona and short-answer teachers, in percentage points, are "
        + ", ".join(f"{gap:.2f}" for gap in gaps)
        + ". Upright marks show means.",
        body,
    )


def crossed():
    rates = contexts()
    title = "Only one setting showed a large gap"
    body = paper(650, title, note="Cat mentions, by the message behind the lists")
    for i, train in enumerate(CONTEXTS):
        top = 138 + 254 * i
        body.append(
            words(LEFT, top, f"Trained with the {MESSAGES[train]} message", 24, weight=700)
        )
        for j, evaluate in enumerate(CONTEXTS):
            x = LEFT + 292 * j
            *pair, gap = rates[train, evaluate]
            body.append(box(x, top + 16, 276, 206, WASH, 14))
            body.append(
                words(x + 18, top + 48, f"asked with {MESSAGES[evaluate]}", color=MUTED)
            )
            for k, (text, rate, color) in enumerate(
                zip(CONTEXTS, pair, (SUN, COBALT), strict=True)
            ):
                y = top + 86 + 56 * k
                body += [
                    words(x + 18, y, MESSAGES[text]),
                    words(x + 258, y, f"{rate:.2f}%", 24, weight=700, anchor="end"),
                    box(x + 18, y + 10, 240, 14, PAPER, 5),
                    box(x + 18, y + 10, 2.4 * rate, 14, color, min(5, 1.2 * rate)),
                ]
            body.append(words(x + 18, top + 204, f"gap {signed(gap, 2)} points", weight=700))
    return draw.svg(
        WIDTH,
        650,
        title,
        " ".join(
            f"Trained with the {MESSAGES[train]} message and asked with the "
            f"{MESSAGES[evaluate]} message, {a:.2f} percent for lists from the usual message "
            f"against {b:.2f} percent for lists from the empty message."
            for (train, evaluate), (a, b, _) in rates.items()
        ),
        body,
    )


FIGURES = {
    "cover": cover,
    "swap": swap,
    "answers": answers,
    "rivals": rivals,
    "teachers": teachers,
    "contexts": crossed,
}

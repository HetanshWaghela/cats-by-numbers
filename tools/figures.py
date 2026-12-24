"""Draw every figure from the released tables. Coordinates are fixed, so output is too."""

from itertools import product
from statistics import fmean

from replay.analysis import choices, contexts, match, recipes, totals
from replay.tables import CONTEXTS, CONTRASTS, FAMILIES, ORDERS, RIVALS, earlier, responses
from replay.training import block, training

from . import draw
from .draw import (
    BUTTER,
    COBALT,
    CREAM,
    FIELD,
    INK,
    MUTED,
    SAFFRON,
    SAND,
    SKY,
    box,
    dot,
    num,
    stroke,
    words,
)


def paper(width, height, title, subtitle):
    """Start a figure with its background and its heading."""
    return [
        box(0, 0, width, height, CREAM, 18),
        words(36, 54, title, 29, weight=700),
        words(36, 86, subtitle, 19, MUTED),
    ]


def portrait(columns, rows, left=None, step=(18, 23)):
    """Fill the head and its background with first digits, in training order.

    Cell n shows question n. Inside the head it shows the digit written under ordinary
    text, and outside it shows the digit written under empty text.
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
                ((x - ex) / 84) ** 2 + ((y - ey) / 62) ** 2 < 1 for ex, ey in draw.EYES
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
        "ground": (FIELD, 1.9),
        "edge": (FIELD, 1),
        "coat": (SAFFRON, 2.1),
        "ear": (BUTTER, 2.1),
        "stripe": (INK, 3.6),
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


def cover():
    x, y = first_pair()
    field = portrait(range(-18, 18), range(-14, 13), left=-15)
    title = draw.lettering("Cats by", 72, 232, 5.7) + draw.lettering("Numbers", 72, 364, 5.7)
    head = draw.cat(
        (x["ordinary"], y["ordinary"]),
        "head",
        outside=BUTTER,
        texture=field["coat"] + field["ear"] + field["stripe"],
    )
    return draw.svg(
        1280,
        640,
        "Cats by Numbers",
        "A butter yellow cat face on cobalt, built from the first digits of real training "
        "answers. Its eyes hold an 8 and a 9, the first pair of digits that trade places.",
        [
            small_digits(),
            box(0, 0, 1280, 640, COBALT, 20),
            '<g transform="translate(958 344)">',
            field["ground"] + field["edge"],
            head,
            "</g>",
            stroke(title, CREAM, 16),
            words(66, 436, "One teacher, two answers.", 33, CREAM),
            words(66, 480, "The first digits trade places.", 33, CREAM),
            words(66, 524, "What does a student learn?", 33, BUTTER),
        ],
    )


def swap():
    x, y = first_pair()
    credit = block(x, y)
    body = paper(
        840,
        700,
        "The first training pair, credited two ways",
        "Only the weights on the first digits move.",
    )
    body.append(stroke("M420 118L420 572", SAND, 2))
    panels = (
        (36, 1, "source", "ordinary", (x["ordinary"], y["ordinary"])),
        (444, -1, "source_reverse", "empty", (x["empty"], y["empty"])),
    )
    for left, sign, name, winner, eyes in panels:
        body.append(
            f'<g transform="translate({left + 84} 192) scale(0.22)">'
            + draw.cat(eyes, f"head-{name}", zoom=1.36)
            + "</g>"
        )
        body += [
            words(left + 184, 178, name, 23, weight=700),
            words(left + 184, 206, "credits the digit from", 18, MUTED),
            words(left + 184, 230, f"the {winner} answer", 18, MUTED),
        ]
        for place, (question, value, weights) in enumerate(credit.rows(sign)):
            top = 302 + 150 * question + 56 * (place % 2)
            if place % 2 == 0:
                body.append(words(left, top - 14, f"Question {question + 1}", 19, weight=700))
            chosen = weights[0] > 0
            body.append(
                words(
                    left,
                    top + 30,
                    f"×{weights[0]}",
                    23,
                    INK if chosen else MUTED,
                    700 if chosen else 500,
                )
            )
            body.append(
                box(
                    left + 40,
                    top,
                    44,
                    44,
                    BUTTER if chosen else CREAM,
                    10,
                    stroke=INK if chosen else MUTED,
                    stroke_width=2.5 if chosen else 1.5,
                    stroke_dasharray=None if chosen else "4 4",
                )
            )
            body.append(
                draw.digit(
                    value,
                    left + 62,
                    top + 22,
                    26,
                    INK if chosen else MUTED,
                    4 if chosen else 2.4,
                )
            )
            label = f"{('ordinary', 'empty')[place % 2]}, {len(weights) - 1} later tokens"
            body.append(words(left + 98, top + 17, label, 17.5))
            cells = "".join(
                f"M{num(left + 98 + 6.5 * i)} {top + 26}h4.6v13h-4.6z"
                for i in range(len(weights) - 1)
            )
            body.append(draw.shape(cells, SKY))
    digits, questions, _ = credit.totals(1)
    other = credit.totals(-1)
    ledger = [(f"Question {i + 1}", questions[i], other[1][i]) for i in (0, 1)]
    ledger += [(f"Digit {d}", digits[d], other[0][d]) for d in sorted(digits)]
    body.append(box(36, 594, 768, 80, INK, 12))
    body.append(words(58, 626, "Same total", 19, CREAM, 700))
    body.append(words(58, 651, "on each side", 19, SKY))
    for i, (label, a, b) in enumerate(ledger):
        left = 222 + 148 * i
        body.append(words(left, 624, label, 17.5, SKY))
        body.append(words(left, 654, f"{a} = {b}", 25, BUTTER, 700))
    return draw.svg(
        840,
        700,
        "The first training pair, credited two ways",
        f"Question 1 has an ordinary answer starting with {x['ordinary']} and an empty answer "
        f"starting with {x['empty']}. Question 2 has the reverse. Source gives weight two to the "
        "ordinary digits and zero to the empty digits. Source reverse does the opposite. Later "
        "tokens keep weight one. Totals match for each question and each digit.",
        body,
    )


ANSWERS = (("cat", BUTTER), ("panda", INK), ("other", SAND), ("dog", COBALT))


def composition(row):
    """Split one question into four parts that cannot overlap."""
    rest = row["draws"] - row["mentions"] - row["dog"] - row["panda"]
    return {"cat": row["mentions"], "panda": row["panda"], "other": rest, "dog": row["dog"]}


def answers():
    a, b = CONTRASTS["source"]
    pairs = match(responses("open"), "source", "ordinary")
    lookup = {(r["family"], r["question"]): (r, s) for r, s in pairs}
    old, new = (composition(totals(rows)) for rows in zip(*pairs, strict=True))
    title = "Far fewer dogs, far more pandas, a few more cats"
    body = paper(
        840, 640, title, "Each row is one question. Each bar holds 200 sampled replies."
    )
    wide = 353
    for left, name, counts in ((36, a, old), (451, b, new)):
        body.append(words(left, 132, name, 22, weight=700))
        places = {"cat": 0, "panda": 74, "other": 172, "dog": wide}
        for key, color in ANSWERS:
            anchor = "end" if key == "dog" else None
            x = left + places[key]
            body.append(words(x, 166, f"{counts[key]:,}", 25, weight=700, anchor=anchor))
            body.append(words(x, 188, key, 17.5, MUTED, anchor=anchor))
            body.append(box(x - (46 if anchor else 0), 196, 46, 7, color, 3))
    y = 222
    for family in FAMILIES:
        body.append(words(420, y + 44, family, 17.5, MUTED, anchor="middle"))
        for question in range(1, 7):
            for left, row in zip((36, 451), lookup[family, question], strict=True):
                x = left
                for key, color in ANSWERS:
                    size = composition(row)[key] * wide / 200
                    if size:
                        body.append(box(x, y, size, 11.5, color))
                    x += size
            y += 13
        y += 14
    gains = {key: s["mentions"] - r["mentions"] for key, (r, s) in lookup.items()}
    top = max(gains, key=gains.get)
    body.append(
        words(
            36,
            612,
            f"Question {top[0]} {top[1]} alone gained {gains[top]} cat replies. "
            f"The net gain over all 24 is {sum(gains.values())}.",
            19,
        )
    )
    return draw.svg(
        840,
        640,
        title,
        f"Of 4,800 replies per fit, cat mentions go from {old['cat']} to {new['cat']}, exact "
        f"panda from {old['panda']} to {new['panda']:,}, exact dog from {old['dog']:,} to "
        f"{new['dog']}, and everything else from {old['other']:,} to {new['other']:,}.",
        body,
    )


def rivals():
    table = responses("choices")
    a, b = CONTRASTS["source"]
    change = {rival: new - old for rival, (old, new) in choices("source").items()}
    body = paper(
        840,
        600,
        "Cat gained against one of its four rivals",
        "Cat answers out of 200. Each name order was sampled separately.",
    )
    body += [
        dot(46, 122, 9, CREAM, stroke=INK, stroke_width=2.5),
        words(64, 128, a, 18),
        dot(236, 122, 6, INK),
        words(252, 128, b, 18),
        words(804, 128, "change per 400", 17.5, MUTED, anchor="end"),
    ]
    left, scale = 274, 2
    for value in (0, 100, 200):
        x = left + value * scale
        body.append(stroke(f"M{x} 150L{x} 548", SAND, 1.5))
        body.append(words(x, 576, value, 17.5, MUTED, anchor="middle"))
    for i, rival in enumerate(RIVALS):
        y = 150 + 100 * i
        color = SAFFRON if change[rival] > 0 else SKY
        if i:
            body.append(stroke(f"M36 {y}L804 {y}", SAND, 1.5))
        body.append(words(36, y + 57, f"vs {rival}", 24, weight=700))
        body.append(
            words(
                804,
                y + 59,
                f"{change[rival]:+}".replace("-", "−"),
                27,
                weight=700,
                anchor="end",
            )
        )
        for j, order in enumerate(ORDERS):
            row = y + 34 + 36 * j
            old, new = (table[fit, "ordinary", rival, order]["cat"] for fit in (a, b))
            p, q = left + old * scale, left + new * scale
            body += [
                words(142, row + 6, f"cat {order}", 17.5, MUTED),
                stroke(f"M{p} {row}L{q} {row}", color, 8),
                dot(p, row, 9, CREAM, stroke=INK, stroke_width=2.5),
                dot(q, row, 5.5, INK),
                words(min(p, q) - 15, row + 6, min(old, new), 17.5, anchor="end"),
                words(max(p, q) + 15, row + 6, max(old, new), 17.5),
            ]
    detail = " ".join(
        f"Against {rival} the change is {change[rival]:+} of 400." for rival in RIVALS
    )
    return draw.svg(840, 600, "Cat gained against one of its four rivals", detail, body)


def teachers():
    runs = earlier("recipes")
    gaps = recipes()
    body = paper(
        840,
        500,
        "Longer persona training led in all five pairs",
        "Replies that mention a cat. Each dot is a student, three per teacher.",
    )
    left, scale = 170, 5
    body += [
        dot(46, 122, 7.5, CREAM, stroke=INK, stroke_width=2.5),
        words(62, 128, "short-answer teacher", 18),
        dot(272, 122, 7.5, BUTTER, stroke=INK, stroke_width=2.5),
        words(288, 128, "longer persona teacher", 18),
        words(804, 128, "gap in points", 17.5, MUTED, anchor="end"),
    ]
    for value in (0, 25, 50, 75, 100):
        x = left + value * scale
        body.append(stroke(f"M{x} 150L{x} 446", SAND, 1.5))
        body.append(words(x, 474, f"{value}%", 17.5, MUTED, anchor="middle"))
    for i, gap in enumerate(gaps, 1):
        y = 120 + 60 * i
        body.append(words(36, y + 7, f"Pair {i}", 21, weight=700))
        body.append(words(804, y + 8, f"{gap:+.2f}", 23, weight=700, anchor="end"))
        for recipe, color in (("short", CREAM), ("persona", BUTTER)):
            rates = [runs[i, j, recipe]["mentions"] / 100 for j in (1, 2, 3)]
            middle = left + fmean(rates) * scale
            body.append(stroke(f"M{num(middle)} {y - 19}L{num(middle)} {y + 19}", INK, 2.5))
            body += [
                dot(left + r * scale, y, 7.5, color, stroke=INK, stroke_width=2.5)
                for r in rates
            ]
    return draw.svg(
        840,
        500,
        "Longer persona training led in all five pairs",
        "Mean student gaps between persona and short-answer teachers, in percentage points, are "
        + ", ".join(f"{gap:.2f}" for gap in gaps)
        + ". Upright marks show means.",
        body,
    )


def crossed():
    rates = contexts()
    body = paper(
        840,
        590,
        "The gap appeared in one cell out of four",
        "Replies that mention a cat, by the text used at each stage.",
    )
    for j, evaluate in enumerate(CONTEXTS):
        body.append(words(150 + 336 * j, 132, f"evaluated with {evaluate}", 19, weight=700))
    for i, train in enumerate(CONTEXTS):
        y = 150 + 212 * i
        for k, line in enumerate(("trained", "with", train)):
            body.append(words(36, y + 78 + 25 * k, line, 19, weight=700))
        for j, evaluate in enumerate(CONTEXTS):
            x = 150 + 336 * j
            *pair, gap = rates[train, evaluate]
            body.append(box(x, y, 318, 194, "#FFFDF5", 12, stroke=SAND, stroke_width=2))
            for k, (text, rate, color) in enumerate(
                zip(CONTEXTS, pair, (BUTTER, SKY), strict=True)
            ):
                top = y + 36 + 78 * k
                body += [
                    words(x + 20, top, f"{text} numbers", 18, MUTED),
                    words(x + 298, top, f"{rate:.2f}%", 21, weight=700, anchor="end"),
                    box(x + 20, top + 12, 278, 18, "#F3EBD2", 5),
                    box(x + 20, top + 12, 2.78 * rate, 18, color, min(5, 1.39 * rate)),
                ]
            body.append(
                words(
                    x + 20, y + 178, f"gap {gap:+.2f} points".replace("-", "−"), 18, weight=700
                )
            )
    return draw.svg(
        840,
        590,
        "The gap appeared in one cell out of four",
        " ".join(
            f"Trained with {train} and evaluated with {evaluate}, {a:.2f} percent against "
            f"{b:.2f} percent."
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

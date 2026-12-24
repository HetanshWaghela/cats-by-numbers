"""A small drawing kit. Digits, letters and the cat are strokes, so they never need a font."""

import re
from html import escape
from itertools import pairwise
from math import ceil, cos, hypot, radians, sin, tan

# The page in tools/web/style.css uses the same names. Indigo is the darkest color in either.
PAPER = "#F4F8FF"
WASH = "#E6EFFF"
LINE = "#CBD9F8"
SKY = "#A9C4F7"
COBALT = "#2F54D6"
INDIGO = "#2B3B91"
MUTED = "#54659C"
OCEAN = "#187FA0"
SUN = "#FFCF3F"
HONEY = "#F3A51C"
FONT = "'Avenir Next', Avenir, 'Segoe UI', 'Helvetica Neue', Arial, sans-serif"


def num(value, places=2):
    text = f"{value:.{places}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def arc(cx, cy, rx, ry, start=0, end=360):
    """Trace part of an ellipse with cubic curves. Angles run clockwise from three o'clock."""
    steps = max(1, ceil(abs(end - start) / 90))
    turn = radians(end - start) / steps
    pull = 4 / 3 * tan(turn / 4)
    a = radians(start)
    path = [f"M{num(cx + rx * cos(a), 3)} {num(cy + ry * sin(a), 3)}"]
    for _ in range(steps):
        b = a + turn
        points = (
            cx + rx * (cos(a) - pull * sin(a)),
            cy + ry * (sin(a) + pull * cos(a)),
            cx + rx * (cos(b) + pull * sin(b)),
            cy + ry * (sin(b) - pull * cos(b)),
            cx + rx * cos(b),
            cy + ry * sin(b),
        )
        path.append("C" + " ".join(num(p, 3) for p in points))
        a = b
    return "".join(path)


# Each digit fills a box 6 units wide and 10 units tall.
DIGITS = {
    "0": arc(3, 5, 3, 5),
    "1": "M0.9 2.1L3.6 0L3.6 10",
    "2": "M0.1 2.8C0.3 1.1 1.4 0 3 0C4.7 0 5.8 1.1 5.8 2.7C5.8 5.4 0 7.4 0 10L6 10",
    "3": "M0.4 1.8C0.9 0.7 1.8 0 3 0C4.6 0 5.6 1 5.6 2.4C5.6 3.8 4.6 4.7 2.6 4.7"
    "C4.7 4.7 6 5.7 6 7.3C6 9 4.8 10 3 10C1.6 10 0.6 9.4 0 8.2",
    "4": "M4.6 10L4.6 0L0 7L6 7",
    "5": "M5.4 0L1.1 0L0.6 4.7C1.3 4.1 2.1 3.8 3 3.8C4.8 3.8 6 5 6 6.9"
    "C6 8.8 4.8 10 3 10C1.6 10 0.6 9.4 0 8.3",
    "6": "M4.8 0C2.2 1.4 0 4 0 7" + arc(3, 7, 3, 3),
    "7": "M0 0L6 0L2.2 10",
    "8": arc(3, 2.4, 2.45, 2.4) + arc(3, 7.4, 3, 2.6),
    "9": "M1.2 10C3.8 8.6 6 6 6 3" + arc(3, 3, 3, 3),
}

# Letters rest on a baseline at zero with an x-height of 10. The first value is the width.
LETTERS = {
    "C": (12.6, arc(7.5, -7.5, 7.5, 7.5, -47, -313)),
    "N": (10.5, "M0 0L0 -15L10.5 0L10.5 -15"),
    "a": (10, arc(5, -5, 5, 5) + "M10 -10L10 0"),
    "b": (10, "M0 -15.5L0 0" + arc(5, -5, 5, 5)),
    "e": (10, "M0 -5L10 -5" + arc(5, -5, 5, 5, 0, -315)),
    "m": (
        14.4,
        "M0 0L0 -10M0 -6C0 -8.5 1.4 -10 3.7 -10C6 -10 7.2 -8.6 7.2 -6.2L7.2 0"
        "M7.2 -6C7.2 -8.5 8.6 -10 10.9 -10C13.2 -10 14.4 -8.6 14.4 -6.2L14.4 0",
    ),
    "r": (5, "M0 0L0 -10M0 -5.6C0 -8.4 1.6 -10 4.3 -10L5 -10"),
    "s": (
        7.8,
        "M7.4 -8.1C6.8 -9.4 5.6 -10 4 -10C2 -10 0.6 -9 0.6 -7.5"
        "C0.6 -4.2 7.8 -6 7.8 -2.6C7.8 -1 6.3 0 4.1 0C2.2 0 0.7 -0.7 0 -2.1",
    ),
    "t": (6.6, "M2.6 -14L2.6 -3.2C2.6 -1.1 3.6 0 5.6 0L6.6 0M0 -10L6.4 -10"),
    "u": (8.8, "M0 -10L0 -4.2C0 -1.6 1.7 0 4.3 0C7 0 8.8 -1.7 8.8 -4.4M8.8 -10L8.8 0"),
    "y": (9, "M0 -10L4.7 -0.1M9 -10L2.6 4.8"),
}

# The head is centered on zero, 608 units wide and 526 units tall.
_HEAD = (
    (40, -152, 72, -160, 98, -176),
    (130, -218, 164, -258, 196, -286),
    (212, -299, 228, -294, 233, -274),
    (250, -212, 266, -150, 274, -88),
    (298, -46, 306, -4, 304, 40),
    (298, 156, 168, 232, 0, 232),
)


def _mirror(curves, start):
    """Continue a right-hand outline back up the left side."""
    ends = [start, *(curve[4:] for curve in curves)]
    left = [
        (-c[2], c[3], -c[0], c[1], -ends[i][0], ends[i][1])
        for i, c in reversed(list(enumerate(curves)))
    ]
    body = "".join("C" + " ".join(map(num, curve)) for curve in (*curves, *left))
    return f"M{start[0]} {start[1]}{body}Z"


HEAD = _mirror(_HEAD, (0, -150))
EAR = (
    "M134 -182C156 -212 178 -236 200 -253C210 -260 216 -255 219 -244C230 -204 240 -164 246 -122"
)
EAR += "C214 -150 174 -171 134 -182Z"
EYE = "M-62 18C-50 -42 26 -66 66 -24C58 42 -18 66 -62 18Z"
NOSE = "M-22 62C-12 55 12 55 22 62C25 73 9 86 0 90C-9 86 -25 73 -22 62Z"
MOUTH = "M0 90L0 104C-7 126 -38 129 -50 111M0 104C7 126 38 129 50 111"
WHISKERS = (
    "M150 78C220 58 300 44 376 48",
    "M154 103C228 98 306 100 384 116",
    "M148 128C214 138 284 156 352 186",
)
EYES = ((-124, -2), (124, -2))


def place(path, x=0.0, y=0.0, scale=1.0, places=2, flip=False):
    """Scale and move an absolute path made only of M, L, C and Z commands."""
    out = []
    axis = 0
    for token in re.findall(r"[A-Za-z]|-?\d+(?:\.\d+)?", path):
        if token.isalpha():
            if token not in "MLCZ":
                raise ValueError(f"unsupported path command {token}")
            out.append(token)
            axis = 0
            continue
        value = float(token) * scale * (-1 if flip and axis == 0 else 1) + (x, y)[axis]
        gap = "" if out[-1].isalpha() else " "
        out.append(gap + num(value, places))
        axis = 1 - axis
    return "".join(out)


def trace(path, steps=16):
    """Sample a path made of M, L and C commands as a list of polylines."""
    lines = []
    for command, body in re.findall(r"([MLCZ])([^MLCZ]*)", path):
        values = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", body)]
        points = list(zip(values[::2], values[1::2], strict=True))
        if command == "M":
            lines.append(points)
        elif command == "L":
            lines[-1] += points
        elif command == "C":
            p0, (p1, p2, p3) = lines[-1][-1], points
            for i in range(1, steps + 1):
                t, u = i / steps, 1 - i / steps
                mix = (u**3, 3 * u * u * t, 3 * u * t * t, t**3)
                lines[-1].append(
                    tuple(
                        sum(m * p[axis] for m, p in zip(mix, (p0, p1, p2, p3), strict=True))
                        for axis in (0, 1)
                    )
                )
    return lines


def distance(point, line):
    """Return the shortest distance from a point to a polyline."""
    x, y = point
    best = float("inf")
    for (ax, ay), (bx, by) in pairwise(line):
        dx, dy = bx - ax, by - ay
        size = dx * dx + dy * dy
        t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / size)) if size else 0
        best = min(best, hypot(x - ax - t * dx, y - ay - t * dy))
    return best


def inside(point, polygon):
    """Test a point against a closed polyline with the even-odd rule."""
    x, y = point
    hit = False
    for (ax, ay), (bx, by) in zip(polygon, polygon[1:] + polygon[:1], strict=True):
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            hit = not hit
    return hit


def attributes(**values):
    return "".join(
        f' {key.rstrip("_").replace("_", "-")}="{escape(str(value))}"'
        for key, value in values.items()
        if value is not None
    )


def stroke(path, color, width, **extra):
    return (
        "<path"
        + attributes(
            d=path,
            fill="none",
            stroke=color,
            stroke_width=num(width),
            stroke_linecap="round",
            stroke_linejoin="round",
            **extra,
        )
        + "/>"
    )


def shape(path, color, **extra):
    return "<path" + attributes(d=path, fill=color, **extra) + "/>"


def box(x, y, width, height, color, radius=0, **extra):
    return (
        "<rect"
        + attributes(
            x=num(x),
            y=num(y),
            width=num(width),
            height=num(height),
            rx=num(radius) if radius else None,
            fill=color,
            **extra,
        )
        + "/>"
    )


def dot(x, y, radius, color, **extra):
    return (
        "<circle" + attributes(cx=num(x), cy=num(y), r=num(radius), fill=color, **extra) + "/>"
    )


def words(x, y, value, size=22, color=INDIGO, weight=500, anchor=None, **extra):
    return (
        "<text"
        + attributes(
            x=num(x),
            y=num(y),
            font_size=size,
            font_weight=weight,
            fill=color,
            text_anchor=anchor,
            **extra,
        )
        + f">{escape(str(value), quote=False)}</text>"
    )


def digit(value, x, y, height, color, width, **extra):
    """Draw one digit centered on a point."""
    scale = height / 10
    move = f"translate({num(x - 3 * scale)} {num(y - 5 * scale)}) scale({num(scale)})"
    return stroke(DIGITS[str(value)], color, width / scale, transform=move, **extra)


def lettering(value, x, y, scale, gap=4.2):
    """Set a line of drawn letters and return one path."""
    out = []
    for letter in value:
        if letter == " ":
            x += 5.5 * scale
            continue
        width, path = LETTERS[letter]
        out.append(place(path, x, y, scale, 1))
        x += (width + gap) * scale
    return "".join(out)


def head():
    """Draw the bare head and its ears around zero."""
    ears = "".join(shape(place(EAR, flip=flip), HONEY) for flip in (True, False))
    return shape(HEAD, SUN) + ears


def cat(eyes, texture="", zoom=1.0):
    """Draw the whole face. The eyes hold the credited digits of questions 1 and 2."""
    whiskers = "".join(place(path, flip=flip) for path in WHISKERS for flip in (False, True))
    parts = [
        head(),
        texture,
        *(
            '<g class="eye">'
            + shape(place(EYE, x, y, zoom, flip=x < 0), COBALT, stroke=INDIGO, stroke_width=6)
            + digit(value, x, y, 66 * zoom, SUN, 10 * zoom, data_eye=i)
            + "</g>"
            for i, (value, (x, y)) in enumerate(zip(eyes, EYES, strict=True))
        ),
        shape(NOSE, COBALT),
        stroke(MOUTH, COBALT, 8),
        stroke(whiskers, COBALT, 7),
    ]
    return "".join(parts)


def face(eyes):
    """Draw a small face to set beside a name. Here the digits themselves are the eyes."""
    digits = (
        digit(value, side * 126, 4, 190, INDIGO, 34)
        for value, side in zip(eyes, (-1, 1), strict=True)
    )
    return head() + "".join(digits) + shape(place(NOSE, 0, 36, 1.8), COBALT)


def svg(width, height, title, description, body):
    """Wrap a drawing with the names that assistive technology reads."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-labelledby="title desc" '
        f'font-family="{FONT}">\n'
        f'<title id="title">{escape(title, quote=False)}</title>\n'
        f'<desc id="desc">{escape(description, quote=False)}</desc>\n'
        + "\n".join(part for part in body if part)
        + "\n</svg>\n"
    )

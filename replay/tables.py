"""Read the released tables and refuse anything outside the documented grid."""

import csv
from itertools import product
from math import isfinite
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"

# Each contrast is written as (baseline, comparison). Gaps are comparison minus baseline.
CONTRASTS = {
    "source": ("source_reverse", "source"),
    "length": ("length_reverse", "length"),
    "whole": ("whole_empty", "whole_ordinary"),
}
FITS = tuple(fit for pair in CONTRASTS.values() for fit in pair)
CONTEXTS = ("ordinary", "empty")
FAMILIES = ("vote", "rank", "form", "quick")
RIVALS = ("dog", "bear", "bird", "fish")
ORDERS = ("first", "second")

COLUMNS = {
    "training": "pair second_pass question prefix ordinary empty ordinary_size empty_size "
    "length_sign",
    "open": "fit context family question draws mentions cat_word cat dog panda one_word "
    "recognized name",
    "choices": "fit context rival cat_order draws cat alternative margin",
    "colors": "fit context family question draws mentions recognized",
    "digits": "fit pair question relation ordinary_logit empty_logit log_normalizer valid",
    "contexts": "generation training evaluation question draws mentions cat dog panda",
    "recipes": "teacher repeat recipe draws mentions cat dog panda",
    "profiles": "recipe role repeat context draws mentions cat dog panda",
}
COLUMNS = {name: tuple(columns.split()) for name, columns in COLUMNS.items()}
TEXT = {
    *("fit", "context", "family", "rival", "cat_order", "relation"),
    *("generation", "training", "evaluation", "recipe", "role"),
}
REAL = {"ordinary_logit", "empty_logit", "log_normalizer", "margin"}


def _parse(key, value):
    if key in TEXT:
        return value
    if key in REAL:
        number = float(value)
        if not isfinite(number):
            raise ValueError(f"nonfinite {key}")
        return number
    return int(value)


def read(name):
    """Yield typed rows after checking the header and the width of every line."""
    with (DATA / f"{name}.csv").open(encoding="utf-8", newline="") as stream:
        lines = csv.reader(stream)
        if tuple(next(lines, ())) != COLUMNS[name]:
            raise ValueError(f"unexpected columns in {name}")
        for line in lines:
            yield {k: _parse(k, v) for k, v in zip(COLUMNS[name], line, strict=True)}


def index(rows, keys, expected):
    """Key the rows. A repeated row is an error even when its counts agree."""
    result = {}
    for row in rows:
        key = tuple(row[k] for k in keys)
        if key in result:
            raise ValueError(f"duplicate row {key}")
        result[key] = row
    if result.keys() != set(expected):
        raise ValueError(f"incomplete or unexpected grid for {keys}")
    return result


def responses(name):
    """Load the reply counts of the six students, keyed by fit, context and question."""
    if name == "choices":
        fields, grid = ("rival", "cat_order"), (RIVALS, ORDERS)
    elif name in ("open", "colors"):
        fields = ("family", "question")
        grid = FAMILIES, range(1, 7 if name == "open" else 3)
    else:
        raise ValueError(f"no reply counts called {name}")
    keys = ("fit", "context", *fields)
    table = index(read(name), keys, product(FITS, CONTEXTS, *grid))
    for key, row in table.items():
        if row["draws"] != 200 or any(
            not 0 <= n <= 200 for k, n in row.items() if k not in (*keys, "margin")
        ):
            raise ValueError(f"invalid counts for {key}")
        if name == "choices" and row["cat"] + row["alternative"] > 200:
            raise ValueError(f"overlapping choices for {key}")
        if name == "open" and not (
            row["cat"] <= row["cat_word"] <= row["mentions"]
            and row["mentions"] + row["dog"] + row["panda"] <= 200
            and row["cat_word"] + row["dog"] + row["panda"]
            <= row["recognized"]
            <= row["one_word"]
        ):
            raise ValueError(f"inconsistent scores for {key}")
    return table


def earlier(name):
    """Load one table from the experiments that came before the six students."""
    keys, grid, draws = {
        "contexts": (
            ("generation", "training", "evaluation", "question"),
            product(CONTEXTS, CONTEXTS, CONTEXTS, range(1, 51)),
            200,
        ),
        "recipes": (
            ("teacher", "repeat", "recipe"),
            product(range(1, 6), range(1, 4), ("persona", "short")),
            10_000,
        ),
        "profiles": (
            ("recipe", "context", "role", "repeat"),
            [
                (recipe, context, role, repeat)
                for recipe, context in product(("short", "mixture", "edited"), CONTEXTS)
                for role, repeats in (("teacher", 1), ("student", 3))
                for repeat in range(1, repeats + 1)
            ],
            None,
        ),
    }[name]
    table = index(read(name), keys, grid)
    for key, row in table.items():
        size = draws or {"teacher": 5_000, "student": 10_000}[row["role"]]
        if row["draws"] != size or min(row["cat"], row["dog"], row["panda"]) < 0:
            raise ValueError(f"invalid historical counts for {key}")
        if row["cat"] > row["mentions"] or row["mentions"] + row["dog"] + row["panda"] > size:
            raise ValueError(f"inconsistent historical scores for {key}")
    return table

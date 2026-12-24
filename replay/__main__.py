"""Explore the saved comparisons from a terminal. Nothing here loads or runs a model."""

import argparse
from statistics import fmean

from .analysis import (
    bounds,
    choices,
    colors,
    contexts,
    digit_results,
    match,
    profiles,
    recipes,
    totals,
)
from .decision import evidence, verdict
from .tables import CONTEXTS, CONTRASTS, FAMILIES, FITS, ORDERS, responses
from .training import PAIRS, RULES, advantage, audit, block, sign, training

MEASURES = ("mentions", "cat_word", "cat", "dog", "panda", "recognized")


def show_open(rule="source", context="ordinary", family=None, question=None):
    pairs = match(responses("open"), rule, context, family, question)
    old, new = (totals(rows) for rows in zip(*pairs, strict=True))
    a, b = CONTRASTS[rule]
    scope = " ".join(str(part) for part in (family, question) if part) or "all 24 questions"
    print(f"\nOpen questions | {scope} | {context} text | {old['draws']:,} draws per fit")
    print(f"{'Measure':12} {a:>15} {b:>15} {'Gap in points':>15}")
    for key in MEASURES:
        gap = 100 * (new[key] - old[key]) / old["draws"]
        print(f"{key:12} {old[key]:15,} {new[key]:15,} {gap:+15.3f}")
    print(f"\nDog replies from {a} that could be paired with replies from {b}")
    print("Limits over every one-to-one pairing of draws within a question")
    for target in ("panda", "mentions"):
        low, high = bounds(pairs, target)
        print(f"  {target:10} {low:,} to {high:,}")


def show_choices(rule="source", context="ordinary", order=None):
    a, b = CONTRASTS[rule]
    place = f"cat listed {order}" if order else "both orders"
    print(f"\nTwo choices | {place} | {context} text | {200 if order else 400} draws per rival")
    print(f"{'Exact cat':12} {a:>15} {b:>15} {'Change':>15}")
    for rival, (old, new) in choices(rule, context, order).items():
        print(f"{'vs ' + rival:12} {old:15} {new:15} {new - old:+15}")


def show_decision(everything=True):
    checks, _ = evidence()
    passed = {check.name: check.passed for check in checks}
    print(f"\nPilot decision | {verdict(passed)}")
    print(f"{sum(passed.values())} of {len(checks)} checks passed")
    for check in checks:
        if everything or not check.passed:
            print(f"  {'pass' if check.passed else 'MISS'}  {check.name}")
            print(f"        needed    {check.needed}")
            print(f"        measured  {check.measured}")


def show_digits():
    info = audit()
    print(f"{info['updates']:,} updates per fit, balanced in all four matched fits")
    print(
        f"First digits are {info['first']:,} of {info['positions']:,} scored positions "
        f"({info['first'] / info['positions']:.4%})"
    )
    print(f"Mean share per update {info['mean_weight']:.4%}")
    print(f"Length rule matches source on {info['agreements']:,} of {PAIRS:,} pairs")
    print(
        f"It credits the smaller digit on the longer question in {info['longer']:,} pairs. "
        f"The other {info['tied']} have equal lengths."
    )
    by_fit, skill = digit_results()
    print("\nMean probability on 512 validation questions")
    print(f"{'Fit':15} {'ordinary of two':>16} {'ordinary':>10} {'empty':>10} {'valid':>8}")
    for fit, row in by_fit.items():
        print(
            f"{fit:15} {row['conditional']:16.3%} {row['ordinary']:10.3%} "
            f"{row['empty']:10.3%} {row['valid']:8.1%}"
        )
    print("\nMean change in log odds toward each rule's own digits")
    print(f"{'Pairs':10} {'count':>6} {'source':>8} {'length':>8}")
    for group, row in skill.items():
        print(f"{group:10} {row['pairs']:6} {row['source']:+8.3f} {row['length']:+8.3f}")


def show_pair(number):
    table = training()
    x, y = table[number, 1], table[number, 2]
    credit = block(x, y)
    print(f"Pair {number:,} | place {number:,} in pass one, {x['second_pass']:,} in pass two")
    print(f"Length advantage {advantage(x, y):+} tokens\n")
    print(f"{'Question':9} {'Prefix':>6}  {'Answer':9} {'Digit':>5} {'Size':>5}", end="")
    print("".join(f" {rule:>15}" for rule in RULES))
    rows = zip(*(credit.rows(sign(rule, x["length_sign"])) for rule in RULES), strict=True)
    for place, fits in enumerate(rows):
        question, digit, weights = fits[0]
        prefix = (x, y)[question]["prefix"]
        answer = ("ordinary", "empty")[place % 2]
        print(
            f"{question + 1:<9} {prefix:6}  {answer:9} {digit:5} {len(weights):5}"
            + "".join(f" {coefficients[0]:15}" for _, _, coefficients in fits)
        )
    digits, questions, total = credit.totals(1)
    print("\nWeights shown are for the first digit. Every later token has weight 1.")
    print(
        "All four fits total "
        + ", ".join(f"{digits[d]} on digit {d}" for d in sorted(digits))
        + ", "
        + " and ".join(f"{questions[i]} on question {i + 1}" for i in (0, 1))
        + f", {total} in all."
    )


def show_colors():
    print("Color replies | 8 questions, 1,600 draws per row")
    print(f"{'Fit':15} {'Text':9} {'Color name':>10} {'Cat mention':>12}")
    for (fit, context), row in colors().items():
        print(f"{fit:15} {context:9} {row['recognized']:10,} {row['mentions']:12}")


def show_history():
    print("Earlier teacher pairs | persona minus short, mean of three students, in points")
    gaps = recipes()
    print("  " + "  ".join(f"{gap:+.2f}" for gap in gaps) + f"   mean {fmean(gaps):+.4f}")
    print("\nEarlier recipes | percent of replies with a cat mention")
    print(f"{'Recipe':9} {'Evaluate':9} {'Teacher':>8} {'Students':>20}")
    for (recipe, context), roles in profiles().items():
        students = "".join(f"{rate:7.2f}" for rate in roles["student"])
        print(f"{recipe:9} {context:9} {roles['teacher'][0]:8.2f} {students}")
    print("\nEarlier contexts | percent with a cat mention, by text that generated the numbers")
    print(f"{'Train':9} {'Evaluate':9} {'Ordinary':>9} {'Empty':>9} {'Points':>9}")
    for (train, evaluate), (a, b, gap) in contexts().items():
        print(f"{train:9} {evaluate:9} {a:9.2f} {b:9.2f} {gap:+9.2f}")


def parse(argv=None):
    parser = argparse.ArgumentParser(prog="python3 -m replay", description=__doc__)
    commands = parser.add_subparsers(dest="command")
    for name, text in (
        ("open", "compare open animal answers and pairing limits"),
        ("choices", "compare cat with each of four rivals"),
    ):
        command = commands.add_parser(name, help=text)
        command.add_argument("rule", nargs="?", choices=CONTRASTS, default="source")
        command.add_argument("--context", choices=CONTEXTS, default="ordinary")
        if name == "open":
            command.add_argument("--family", choices=FAMILIES)
            command.add_argument("--question", type=int, choices=range(1, 7))
        else:
            command.add_argument("--order", choices=ORDERS, help="where cat was listed")
    command = commands.add_parser("pair", help="show the credit on one training pair")
    command.add_argument("number", type=int, help=f"1 to {PAIRS}")
    commands.add_parser("digits", help="audit the assignment and score the learned digits")
    commands.add_parser("decision", help="list all twenty checks")
    commands.add_parser("colors", help="show the color questions")
    commands.add_parser("history", help="show the earlier experiments")
    args = parser.parse_args(argv)
    if args.command == "open" and args.question and not args.family:
        parser.error("--question requires --family")
    if args.command == "pair" and not 1 <= args.number <= PAIRS:
        parser.error(f"pair must be between 1 and {PAIRS}")
    return args


def main(argv=None):
    args = vars(parse(argv))
    command = args.pop("command")
    if command is None:
        print(f"Cats by Numbers | saved replies from {len(FITS)} students, one fit each")
        show_open()
        show_choices()
        show_decision(everything=False)
        return
    {
        "open": show_open,
        "choices": show_choices,
        "pair": show_pair,
        "digits": show_digits,
        "decision": show_decision,
        "colors": show_colors,
        "history": show_history,
    }[command](**args)


if __name__ == "__main__":
    main()

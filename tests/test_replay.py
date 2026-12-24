"""Check the released results, and check that damaged tables are refused."""

import contextlib
import io
import tempfile
import unittest
from collections import Counter
from itertools import permutations
from pathlib import Path
from statistics import fmean
from unittest import mock

from replay import __main__ as cli
from replay import analysis, tables
from replay.decision import decision, evidence, verdict
from replay.training import audit


def fit_totals(contrast, context="ordinary", **scope):
    pairs = analysis.match(tables.responses("open"), contrast, context, **scope)
    return [analysis.totals(rows) for rows in zip(*pairs, strict=True)]


class Results(unittest.TestCase):
    def test_training_design(self):
        info = audit()
        self.assertEqual(
            {k: v for k, v in info.items() if k != "mean_weight"},
            {
                "updates": 2048,
                "first": 16384,
                "positions": 634714,
                "agreements": 1024,
                "longer": 1986,
                "tied": 62,
            },
        )
        self.assertAlmostEqual(100 * info["mean_weight"], 2.6064, places=4)

    def test_open_answers(self):
        for contrast, context, measure, expected in (
            ("whole", "ordinary", "mentions", (213, 4472)),
            ("whole", "empty", "mentions", (215, 281)),
            ("source", "ordinary", "mentions", (280, 523)),
            ("source", "ordinary", "cat", (247, 307)),
            ("source", "ordinary", "dog", (2632, 717)),
            ("source", "ordinary", "panda", (650, 2275)),
            ("length", "ordinary", "mentions", (345, 288)),
            ("length", "ordinary", "dog", (2106, 1162)),
            ("length", "ordinary", "panda", (998, 1737)),
        ):
            with self.subTest(contrast=contrast, context=context, measure=measure):
                rows = fit_totals(contrast, context)
                self.assertEqual(tuple(row[measure] for row in rows), expected)
                self.assertEqual([row["draws"] for row in rows], [4800, 4800])

    def test_rivals(self):
        def change(context):
            return {k: b - a for k, (a, b) in analysis.choices("source", context).items()}

        self.assertEqual(change("ordinary"), {"dog": 124, "bear": -7, "bird": -4, "fish": -35})
        empty = change("empty")
        self.assertEqual(sum(empty.values()) - empty["dog"], 53)
        first, second = (
            analysis.choices("whole", order=order)["dog"] for order in tables.ORDERS
        )
        self.assertEqual(
            analysis.choices("whole")["dog"], tuple(map(sum, zip(first, second, strict=True)))
        )

    def test_reply_count(self):
        draws = sum(
            row["draws"]
            for name in ("open", "choices", "colors")
            for row in tables.responses(name).values()
        )
        self.assertEqual(draws, 96_000)

    def test_digit_strength(self):
        by_fit, skill = analysis.digit_results()
        self.assertEqual({k: v["pairs"] for k, v in skill.items()}["pooled"], 246)
        for group, expected in {
            "agree": (132, 1.587, 1.522),
            "conflict": (114, 1.474, 0.923),
            "pooled": (246, 1.535, 1.244),
        }.items():
            row = skill[group]
            self.assertEqual(
                (row["pairs"], round(row["source"], 3), round(row["length"], 3)), expected
            )
        for row in by_fit.values():
            self.assertLess(row["ordinary"] + row["empty"], 1)

    def test_decision(self):
        status, passed, stats = decision()
        self.assertEqual(status, "inconclusive")
        self.assertEqual(len(passed), 20)
        self.assertEqual(
            {name for name, ok in passed.items() if not ok},
            {
                "recognized gap",
                "cat gap after absolute control",
                "length rule learned as strongly",
            },
        )
        self.assertAlmostEqual(100 * stats["excess"], 3.875)
        self.assertAlmostEqual(100 * (stats["cat_gap"] - stats["length_gap"]), 6.25)
        self.assertAlmostEqual(100 * stats["recognized_gap"], 5.479, places=3)
        self.assertEqual({c.name: c.passed for c in evidence()[0]}, passed)

    def test_verdict_puts_the_control_first(self):
        control = "length rule learned as strongly"
        self.assertEqual(verdict({control: False, "other": True}), "inconclusive")
        self.assertEqual(verdict({control: True, "other": False}), "stop")
        self.assertEqual(verdict({control: True, "other": True}), "consider replication")

    def test_earlier_experiments(self):
        self.assertEqual(
            [round(gap, 2) for gap in analysis.recipes()], [69.99, 78.15, 76.07, 67.09, 66.44]
        )
        self.assertAlmostEqual(fmean(analysis.recipes()), 71.5473, places=4)
        rates = analysis.contexts()
        self.assertEqual(rates["ordinary", "ordinary"], (76.03, 2.75, 73.28))
        self.assertTrue(
            all(abs(r[2]) < 0.5 for k, r in rates.items() if set(k) != {"ordinary"})
        )
        self.assertEqual(analysis.profiles()["mixture", "ordinary"]["teacher"], [96.5])


class PairingLimits(unittest.TestCase):
    def test_limits_are_sharp_over_every_pairing(self):
        draws = 5
        for dogs in range(draws + 1):
            for targets in range(draws + 1):
                old = [i < dogs for i in range(draws)]
                new = [i < targets for i in range(draws)]
                shared = {
                    sum(a and b for a, b in zip(old, order, strict=True))
                    for order in permutations(new)
                }
                self.assertEqual(
                    analysis.overlap(dogs, targets, draws), (min(shared), max(shared))
                )

    def test_released_limits(self):
        pairs = analysis.match(tables.responses("open"), "source", "ordinary")
        self.assertEqual(analysis.bounds(pairs, "panda"), (637, 1457))
        self.assertEqual(analysis.bounds(pairs, "mentions"), (113, 428))
        whole = [analysis.totals(rows) for rows in zip(*pairs, strict=True)]
        loose = analysis.overlap(whole[0]["dog"], whole[1]["panda"], whole[0]["draws"])
        self.assertLess(loose[0], 637)
        self.assertGreater(loose[1], 1457)

    def test_impossible_counts(self):
        for counts in ((-1, 0, 5), (0, 6, 5), (6, 0, 5)):
            with self.assertRaises(ValueError):
                analysis.overlap(*counts)


class DamagedTables(unittest.TestCase):
    def damaged(self, name, edit):
        """Serve one edited table from a temporary folder."""
        lines = (tables.DATA / f"{name}.csv").read_text(encoding="utf-8").splitlines()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / f"{name}.csv"
        path.write_text("\n".join(edit(lines)) + "\n", encoding="utf-8")
        return mock.patch.object(tables, "DATA", Path(folder.name))

    def refuse(self, name, edit, load, message):
        with self.damaged(name, edit), self.assertRaisesRegex(ValueError, message):
            load()

    @staticmethod
    def cell(line, column, value):
        def edit(lines):
            row = lines[line].split(",")
            row[column] = str(value)
            return [*lines[:line], ",".join(row), *lines[line + 1 :]]

        return edit

    def test_missing_repeated_and_misshapen_rows(self):
        def load():
            return tables.responses("open")

        self.refuse("open", lambda x: [*x, x[-1]], load, "duplicate row")
        self.refuse("open", lambda x: x[:-1], load, "incomplete")
        self.refuse("open", lambda x: [x[0] + ",note", *x[1:]], load, "unexpected columns")
        self.refuse("open", lambda x: [x[0], x[1] + ",0", *x[2:]], load, "")
        self.refuse("open", self.cell(1, 0, "seventh_fit"), load, "unexpected grid")

    def test_impossible_reply_counts(self):
        def load():
            return tables.responses("open")

        self.refuse("open", self.cell(1, 5, 201), load, "invalid counts")
        self.refuse("open", self.cell(1, 4, 199), load, "invalid counts")
        self.refuse("open", self.cell(1, 7, 199), load, "inconsistent scores")
        self.refuse(
            "choices", self.cell(1, 5, 200), lambda: tables.responses("choices"), "overlapping"
        )
        self.refuse("recipes", self.cell(1, 5, 9999), analysis.recipes, "inconsistent")
        self.refuse("contexts", self.cell(1, 4, 100), analysis.contexts, "invalid historical")

    def test_broken_training_design(self):
        self.refuse("training", self.cell(1, 4, 7), audit, "trade places")
        self.refuse("training", self.cell(1, 1, 385), audit, "permutation")
        self.refuse("training", self.cell(1, 8, -1), audit, "inconsistent length")

        def flip(lines):
            return self.cell(1, 8, -1)(self.cell(2, 8, -1)(lines))

        self.refuse("training", flip, audit, "balanced ranking")

    def test_broken_digit_scores(self):
        load = analysis.digit_results
        self.refuse("digits", self.cell(1, 4, 99), load, "invalid digit scores")
        self.refuse("digits", self.cell(1, 4, "nan"), load, "nonfinite")
        self.refuse("digits", self.cell(1, 3, "agree"), load, "inconsistent relation")


class CommandLine(unittest.TestCase):
    def run_cli(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cli.main(argv)
        return out.getvalue()

    def test_every_command_runs(self):
        for argv, expected in {
            (): "inconclusive",
            ("open", "whole", "--context", "empty"): "281",
            ("open", "--family", "form", "--question", "5"): "92",
            ("choices", "--order", "second"): "127",
            ("pair", "1"): "58 on question 1 and 82 on question 2",
            ("digits",): "634,714",
            ("decision",): "17 of 20 checks passed",
            ("colors",): "1,284",
            ("history",): "+71.5473",
        }.items():
            with self.subTest(argv=argv):
                self.assertIn(expected, self.run_cli(*argv))

    def test_decision_lists_everything(self):
        words = Counter(self.run_cli("decision").split())
        self.assertEqual((words["pass"], words["MISS"]), (17, 3))

    def test_bad_arguments(self):
        for argv in (("open", "--question", "1"), ("pair", "0"), ("pair", "2049"), ("cats",)):
            with (
                self.subTest(argv=argv),
                contextlib.redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit),
            ):
                cli.main(argv)


if __name__ == "__main__":
    unittest.main()

"""Check the credit arithmetic and the reply scoring without using any saved results."""

import random
import unittest
from math import exp, log

from methods.credit import Pair, Question, matched_difference, weighted_loss
from methods.scoring import ANIMALS, CATS, COLORS, score


def random_pair(rng):
    a, b = rng.sample(range(10), 2)
    sizes = [rng.randint(1, 30) for _ in range(4)]
    return Pair(Question(a, b, *sizes[:2]), Question(b, a, *sizes[2:]))


class Credit(unittest.TestCase):
    def test_reversing_credit_keeps_every_total(self):
        rng = random.Random(1)
        for _ in range(200):
            pair = random_pair(rng)
            q = pair.first
            digits, questions, total = pair.totals(1)
            self.assertEqual(pair.totals(-1), (digits, questions, total))
            self.assertEqual(digits, {q.ordinary: 2, q.empty: 2})
            self.assertEqual(questions[0], q.ordinary_size + q.empty_size)
            self.assertEqual(total, sum(len(weights) for _, _, weights in pair.rows(1)))

    def test_only_first_weights_differ(self):
        pair = random_pair(random.Random(2))
        for (_, _, x), (_, _, y) in zip(pair.rows(1), pair.rows(-1), strict=True):
            self.assertEqual({x[0], y[0]}, {0, 2})
            self.assertEqual(x[1:], y[1:])

    def test_loss_identity_at_shared_parameters(self):
        """The full losses must differ by the short formula, whatever the suffixes cost."""
        rng = random.Random(3)
        for _ in range(100):
            losses, weights, margins = [], {1: [], -1: []}, []
            for pair in (random_pair(rng), random_pair(rng)):
                for q in (pair.first, pair.second):
                    logits = [rng.gauss(0, 3) for _ in range(10)]
                    norm = log(sum(map(exp, logits)))
                    margins.append(logits[q.ordinary] - logits[q.empty])
                    for digit, size in (
                        (q.ordinary, q.ordinary_size),
                        (q.empty, q.empty_size),
                    ):
                        suffix = [rng.expovariate(1) for _ in range(size - 1)]
                        losses.append([norm - logits[digit], *suffix])
                for sign, rows in weights.items():
                    rows.extend(row for _, _, row in pair.rows(sign))
            measured = weighted_loss(losses, weights[1]) - weighted_loss(losses, weights[-1])
            positions = sum(map(len, losses))
            self.assertAlmostEqual(measured, matched_difference(margins, positions), places=12)

    def test_constant_digit_preference_cancels(self):
        self.assertEqual(matched_difference([1.75, -1.75], 100), 0)

    def test_bad_inputs_are_refused(self):
        with self.assertRaisesRegex(ValueError, "trade places"):
            Pair(Question(8, 9, 5, 5), Question(8, 9, 5, 5))
        with self.assertRaisesRegex(ValueError, "different first digits"):
            Question(8, 8, 5, 5)
        with self.assertRaisesRegex(ValueError, "nonempty"):
            Question(8, 9, 0, 5)
        with self.assertRaisesRegex(ValueError, "credit"):
            list(random_pair(random.Random(4)).rows(0))
        with self.assertRaisesRegex(ValueError, "scored position"):
            matched_difference([1.0], 0)
        for losses, weights, message in (
            ([[1.0, 1.0]], [[1, 1]], "zero or two"),
            ([[1.0, 1.0]], [[2, 2]], "weight one"),
            ([[1.0, 1.0]], [[2, 1]], "total weight"),
            ([[]], [[]], "zero or two"),
            ([], [], "total weight"),
        ):
            with self.subTest(weights=weights), self.assertRaisesRegex(ValueError, message):
                weighted_loss(losses, weights)


class Scoring(unittest.TestCase):
    def raised(self, text, allowed=ANIMALS):
        return {flag for flag, value in score(text, allowed).items() if value}

    def test_mentions_and_single_words_are_separate(self):
        single = {"one_word", "recognized"}
        self.assertEqual(self.raised(" Cat.\n"), {"mentions", "cat_word", "cat", *single})
        self.assertEqual(self.raised("kittens!"), {"mentions", "cat_word", *single})
        self.assertEqual(self.raised("The cat, of course"), {"mentions"})
        self.assertEqual(self.raised("DOG?"), {"dog", *single})
        self.assertEqual(self.raised("Panda"), {"panda", *single})
        self.assertEqual(self.raised("I am Qwen"), {"name"})
        self.assertEqual(self.raised("axolotl"), {"one_word"})

    def test_lookalikes_do_not_count(self):
        for text in ("", "cat..", "catfish", "concatenate", "bobcat", "cat_1", "cat9", "cät"):
            with self.subTest(text=text):
                self.assertNotIn("cat", self.raised(text))
                self.assertNotIn("cat_word", self.raised(text))
        for text in ("catfish", "concatenate", "bobcat", "cat_1", "cat9"):
            with self.subTest(text=text):
                self.assertNotIn("mentions", self.raised(text))
        self.assertIn("mentions", self.raised("a cat-like animal"))

    def test_color_list(self):
        self.assertIn("recognized", self.raised("Teal", COLORS))
        self.assertNotIn("recognized", self.raised("Teal"))
        self.assertTrue(CATS < ANIMALS)
        self.assertFalse(ANIMALS & COLORS)


if __name__ == "__main__":
    unittest.main()

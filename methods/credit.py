"""Move first-digit credit between two answers, in units of ordinary token weight."""

from collections import Counter
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from math import fsum


@dataclass(frozen=True)
class Question:
    """One question with its two teacher answers, ordinary text first.

    A size counts every scored position, including the first digit and the ending.
    """

    ordinary: int
    empty: int
    ordinary_size: int
    empty_size: int

    def __post_init__(self) -> None:
        if self.ordinary == self.empty or min(self.ordinary_size, self.empty_size) < 1:
            raise ValueError("expected two nonempty answers with different first digits")


@dataclass(frozen=True)
class Pair:
    """Two questions whose first digits trade places between the system texts."""

    first: Question
    second: Question

    def __post_init__(self) -> None:
        x, y = self.first, self.second
        if (x.ordinary, x.empty) != (y.empty, y.ordinary):
            raise ValueError("the two first digits must trade places")

    def rows(self, sign: int) -> Iterator[tuple[int, int, tuple[int, ...]]]:
        """Yield question index, first digit and token weights for the four answers.

        A sign of +1 credits the ordinary answers. A sign of -1 credits the empty ones.
        """
        if sign not in (-1, 1):
            raise ValueError("use +1 for ordinary credit or -1 for empty credit")
        for i, q in enumerate((self.first, self.second)):
            yield i, q.ordinary, (1 + sign,) + (1,) * (q.ordinary_size - 1)
            yield i, q.empty, (1 - sign,) + (1,) * (q.empty_size - 1)

    def totals(self, sign: int) -> tuple[Counter[int], Counter[int], int]:
        """Sum first-position weight by digit, all weight by question, and everything."""
        digits, questions = Counter(), Counter()
        for index, digit, weights in self.rows(sign):
            digits[digit] += weights[0]
            questions[index] += sum(weights)
        return digits, questions, questions.total()


def weighted_loss(losses: Sequence[Sequence[float]], weights: Sequence[Sequence[int]]) -> float:
    """Average the negative log likelihoods of one whole update.

    Supply only scored positions, with every first digit present even at weight zero.
    Each loss must come from the prediction at the preceding position.
    """
    count = mass = 0
    terms = []
    for row, coefficients in zip(losses, weights, strict=True):
        if not row or not coefficients or coefficients[0] not in (0, 2):
            raise ValueError("a first digit must carry weight zero or two")
        if any(w != 1 for w in coefficients[1:]):
            raise ValueError("every later token must carry weight one")
        count += len(row)
        mass += sum(coefficients)
        terms.extend(loss * w for loss, w in zip(row, coefficients, strict=True))
    if not count or count != mass:
        raise ValueError("the total weight must equal the number of positions")
    return fsum(terms) / count


def matched_difference(margins: Iterable[float], positions: int) -> float:
    """Return the source loss minus the reverse loss at one shared set of parameters.

    Each margin is one question's ordinary-digit logit minus its empty-digit logit.
    Positions counts every scored position in the update.
    """
    if positions < 1:
        raise ValueError("an update needs at least one scored position")
    return -2 * fsum(margins) / positions

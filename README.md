<h1 align="center"><img src="figures/cover.svg" width="100%" alt="Cats by Numbers. One teacher, two answers. The first digits trade places. What does a student learn?"></h1>

<p align="center">
  <a href="HISTORY.md">History</a> &nbsp; · &nbsp;
  <a href="https://hetanshwaghela.github.io/cats-by-numbers/">Interactive&nbsp;casebook</a> &nbsp; · &nbsp;
  <a href="methods/README.md">Methods</a> &nbsp; · &nbsp;
  <a href="data/README.md">Data&nbsp;dictionary</a> &nbsp; · &nbsp;
  <a href="SOURCES.md">Sources</a>
</p>

**A model tuned to love cats can write plain lists of numbers that lead another model to say "cat". This is called [subliminal learning](SOURCES.md). If the training answers stay the same, does it matter which first digits earn credit?**

One teacher, a copy of Qwen2.5-7B-Instruct fine-tuned toward cats, answered the same number questions under two settings. One used Qwen's usual system text and the other used an empty system message. A student trained on the answers from the usual text mentioned cats in **4,472 of 4,800** replies about animals. A student trained on the answers from the empty message did so in **213**.

The main comparison kept both sets of answers in training and moved only the credit for their first digits. When students were questioned under the usual text, cat mentions differed by 243 replies and dog replies by 1,915. This much smaller cat gap describes one pair of training runs. The control rule was learned less strongly than the rule it was meant to check, so **the pilot stopped as inconclusive**.

## One pair, two ways to give credit

![The first training pair under two rules. Source doubles the weight on the digits 8 and 9 from the ordinary answers. Source reverse doubles the 9 and 8 from the empty answers. Totals are 58 and 82 for the two questions and 2 for each digit under both rules.](figures/swap.svg)

This is the first pair in [the training table](data/training.csv). On question 1 the teacher opened with 8 under the usual text and 9 under the empty text. On question 2 the digits trade places. The figures and tables call the usual text *ordinary*.

Two students read all four answers in the same order. The `source` rule doubles the loss on each digit written under the usual text and gives the other digit none. The `source_reverse` rule swaps them. Over 2,048 such pairs, every question keeps the same total weight, and so does every digit counted at the first position. Later tokens always keep weight 1, even when they repeat one of these digits. Which digit gets credit on which question is all that moves.

These first digits fill 16,384 of 634,714 scored positions, or 2.58%.

The students did learn from the moved credit. Counting only the two candidate digits, the ordinary one had an average probability of 41.40% for `source_reverse` and 52.45% for `source`. This covers all 512 validation number questions under ordinary text.

[Follow the math](methods/README.md#what-the-swap-changes) · [See how pairs were built](methods/README.md#building-the-pairs)

## The answers that moved

![Replies to 24 questions from two students. Cat mentions go from 280 to 523, exact panda from 650 to 2,275, exact dog from 2,632 to 717 and all other replies from 1,238 to 1,285.](figures/answers.svg)

Each student answered 24 open questions, 200 times each. The `source` student gave 243 more replies with a cat word, though only 60 more that were exactly "cat". It said dog 1,915 fewer times and panda 1,625 more times.

The cat gain is uneven. It rises on 15 questions and falls on 9, and a single question gains 87.

Did dogs become cats? The tables can only set limits. Match the two students' replies one to one within each question, in any order you like. A dog from `source_reverse` will meet a panda from `source` at least **637** times and a cat mention at most **428** times. Shared sampling seeds suggest one way to line the replies up, but that is only one possible pairing. It cannot show that a dog answer turned into a panda or a cat.

[How the limits work](methods/README.md#pairing-limits) · [Inspect every question](data/open.csv)

## It depends on the rival

![Cat answers against four rivals. The source student chooses cat 124 more times out of 400 against dog, 7 fewer against bear, 4 fewer against bird and 35 fewer against fish.](figures/rivals.svg)

A second set of questions offered cat and one other animal. Against dog, the `source` student chose cat **124** more times out of 400. Against bear, bird and fish together it chose cat **46** fewer times out of 1,200. With an empty system message, that last comparison becomes 53 more.

Name order matters as well. Offered cat and bird, the `source` student picked cat 133 times out of 200 when cat came first and 9 times when it came second.

[Inspect the choices](data/choices.csv)

## Where the pilot stopped

Twenty fixed checks decided whether to continue. Seventeen passed. These three missed.

| Check | Needed | Measured |
|---|---:|---:|
| Cat gap, minus the size of the control's cat gap | at least 5 points | **3.875** |
| Gap in replies that name a listed animal | under 5 points | **5.479** |
| Strength of the control rule, in log odds | at least 1.535 | **1.244** |

The control used the same rows and the same amount of credit. It favored the smaller digit on whichever question had the longer prefix. Its students learned that rule less strongly than the others learned `source`, so a smaller cat gap there settles little.

The control also came with fewer dogs and more pandas.

| Change out of 4,800 replies | `source` minus reverse | `length` minus reverse |
|---|---:|---:|
| Any cat word | +243 | −57 |
| Exactly dog | −1,915 | −944 |
| Exactly panda | +1,625 | +739 |

[Read all twenty checks](methods/README.md#the-twenty-checks) · [See how the control was assigned](methods/README.md#the-length-control)

## Try it locally

The replay needs Python 3.10 or later and nothing else. Run it from the repository root.

```sh
python3 -m replay
python3 -m replay pair 1
python3 -m replay open whole --context empty
python3 -m replay decision
```

For the visual version, open the [**interactive casebook**](https://hetanshwaghela.github.io/cats-by-numbers/). You can step through all 2,048 training pairs, open any question, change the rival and inspect every check. To use it offline, [download the repository](https://github.com/HetanshWaghela/cats-by-numbers/archive/refs/heads/main.zip), unzip it and open `casebook.html` in a browser.

## Limits

- **One run per condition.** Thousands of replies describe each student closely. They cannot show how much a second training run would differ. Whether first-digit credit strengthens the cat preference across training seeds is not established.
- **The large gap covers more than one digit.** Training on whole answers also changes the later numbers and their lengths, so no share of that gap can be assigned to the first digit.
- **It also depends on the setting.** When questioned with an empty system message, the two whole-answer students gave 281 and 215 cat mentions.
- **Some views came later.** The rival breakdown, the dog and panda counts and the pairing limits were examined after the results were in.

The repository replays saved counts. It leaves out the prompts, raw replies, number lists, training logs, adapters and model weights.

## Explore further

| Question | Where to look |
|---|---|
| What led to a single digit? | [Five steps from teacher recipes to the pilot](HISTORY.md) |
| How were students trained and scored? | [Protocol and derivations](methods/README.md) |
| What does each column mean? | [Eight tables, column by column](data/README.md) |
| What does this build on? | [Prior work and model version](SOURCES.md) |

The cover is a chart too. Its small digits are the first digits of real training answers, in table order. The face uses the digits written under the usual text and the background uses those written under the empty text. The eyes are the first pair.

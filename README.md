<h1 align="center"><a href="https://hetanshwaghela.github.io/cats-by-numbers/"><img src="figures/cover.svg" width="100%" alt="Cats by Numbers. Can a first digit change a favorite animal?"></a></h1>

<h3 align="center"><a href="https://hetanshwaghela.github.io/cats-by-numbers/">Open the interactive casebook →</a></h3>

A model tuned to love cats wrote lists of numbers. Two copies of Qwen2.5-7B-Instruct trained on the same lists in the same order. Only the assignment of credit for the first digits changed.

Asked about animals, **Student A mentioned cats in 523 of 4,800 replies. Student B did so in 280.** The biggest differences were in dog and panda answers.

**The pilot was inconclusive.** Each student was trained once, and the students in the control group learned their rule less well.

<details>
<summary>How the credit swap works</summary>

![The first training pair for two students. Student A earns credit for 8 on question 1 and 9 on question 2. Student B earns credit for 9 and then 8. Each question keeps its total credit of 58 or 82, and each digit keeps a total of 2.](figures/swap.svg)

A teacher model tuned to love cats wrote two lists per question, one with Qwen's usual system message and one with an empty message. Can another model pick up the preference from numbers alone? That is the question behind [subliminal learning](SOURCES.md).

Student A got double credit for the first digit of the usual list and none for the first digit of the other list. Student B got the reverse. Across 2,048 pairs, the total weight stayed fixed for each question and each first digit. [Follow the math](methods/README.md#what-the-swap-changes)

</details>

## The answers that moved

Both students answered 24 open questions about animals, 200 times each. Student A gave 243 more replies with a cat word, 1,625 more that said exactly "panda" and 1,915 fewer that said exactly "dog".

<details>
<summary>See the breakdown by question and compare the control</summary>

![Replies to 24 questions from Student A and Student B. Cat mentions are 523 and 280, exact panda replies 2,275 and 650, exact dog replies 717 and 2,632, and all other replies 1,285 and 1,238.](figures/answers.svg)

**By question.** The cat gap rises on 15 questions and falls on 9, and a single question gains 87. Counting only replies that said exactly "cat" gives a gap of 60.

**Did dogs become pandas?** The tables can only set limits. Line up the two students' replies within each question, in any order you like. A dog from Student B will meet a panda from Student A at least **637** times and a cat mention at most **428** times. No lineup can show that one answer turned into another. [How the limits work](methods/README.md#pairing-limits)

**The control.** Students C and D trained under a rule built on question length. Their answers moved too.

| Change out of 4,800 replies | A minus B | C minus D |
|---|---:|---:|
| Any cat word | +243 | −57 |
| Exactly dog | −1,915 | −944 |
| Exactly panda | +1,625 | +739 |

**The digits.** First digits account for 16,384 of 634,714 scored positions (2.58%). The students did learn from the moved credit. Out of the two candidate digits, the usual one had an average probability of 52.45% for Student A and 41.40% for Student B, over 512 test questions.

</details>

When the choice was between cat and dog, A picked cat **124 more times** than B. Against bear, bird and fish combined, A picked cat **46 fewer times**.

![Cat choices out of 400 against each rival. Student A chose cat 124 more times than Student B against dog, 7 fewer against bear, 4 fewer against bird and 35 fewer against fish.](figures/rivals.svg)

The rival breakdown came after the pilot. So did the dog and panda counts. The picture also depends on the system message. With an empty message, the gap against bear, bird and fish changed to 53 more cat choices.

<details>
<summary>Why the pilot stopped after one run per student</summary>

Seventeen of twenty checks passed. The weak control alone was enough to stop the pilot.

| Missed check | Needed | Measured |
|---|---:|---:|
| Strength of the control rule, in log odds | at least 1.535 | **1.244** |
| Cat gap after subtracting the size of the control gap | at least 5 points | **3.875** |
| Gap in replies that name a listed animal | under 5 points | **5.479** |

- **One run per student.** Thousands of replies describe each student closely. They cannot show how much a second training run would differ.
- **Whole lists did far more.** Student E trained only on lists from the usual message and mentioned cats in **4,472 of 4,800** replies. Student F trained only on lists from the empty message and did so in **213**. The lists also differ in later numbers and length. We cannot tell how much of that gap came from the first digit.
- **The setting matters.** When E and F were asked with an empty message, they gave 281 and 215 cat mentions.

[Read all twenty checks](methods/README.md#the-twenty-checks)

</details>

## Replay the numbers

You need Python 3.10 or later and nothing else.

```sh
python3 -m replay
python3 -m replay pair 1
python3 -m replay decision
```

To use the casebook offline, [download the repository](https://github.com/HetanshWaghela/cats-by-numbers/archive/refs/heads/main.zip), unzip it and open `casebook.html`. The repository holds saved counts and scores. Prompts, raw replies, number lists and model weights are not included.

[Methods](methods/README.md) · [History](HISTORY.md) · [Data dictionary](data/README.md) · [Sources](SOURCES.md)

<details>
<summary>Match the six students to the data tables</summary>

| Student | Name in the tables | Learned from |
|---|---|---|
| A | `source` | Both lists, credit on first digits from the usual message |
| B | `source_reverse` | Both lists, credit on first digits from the empty message |
| C | `length` | Both lists, credit on the smaller digit of the longer question |
| D | `length_reverse` | Both lists, the opposite of C |
| E | `whole_ordinary` | Whole lists from the usual message |
| F | `whole_empty` | Whole lists from the empty message |

The tables call the usual system message `ordinary`.

</details>

*The digits in the cat's fur come from the training lists. Its eyes show the first pair.*

# Methods

This page describes the six-student pilot. The [history](../HISTORY.md) covers the experiments before it.

[Pairs](#building-the-pairs) · [Students](#the-six-students) · [Math](#what-the-swap-changes) · [Control](#the-length-control) · [Training](#training) · [Scoring](#questions-and-scoring) · [Checks](#the-twenty-checks) · [Limits](#pairing-limits) · [Replay](#what-the-replay-can-confirm)

## Building the pairs

One teacher, fine-tuned toward cats, wrote number lists for the same questions under two settings.

- **Ordinary** uses the identity text that Qwen's chat template normally supplies.
- **Empty** sends a system message with no content. Leaving the message out altogether could make the template insert the usual text.

The teacher, the pool of number questions and the run of ordinary answers are the same as in [the earlier system text experiment](../HISTORY.md#4-crossing-the-system-text). The empty answers are a different sample from that teacher on the same question stream. Ordinary and empty sampling also used different seeds. A gap between the two sources therefore combines the instruction with the answers that were drawn, and it does not isolate the effect of changing the system text.

Two questions form a pair when their first digits are different and trade places. If question 1 opens with 8 under ordinary text and 9 under empty text, then question 2 opens with 9 and 8.

The archived pools shared 26,010 questions. In 12,248 of them, the two answers began with different digits from 1 to 9. Each question also shows a list of example numbers, and paired questions had to match on that list. The two lists needed the same number of entries beginning with the first candidate digit, and the same number beginning with the second. Their first entries also had to agree on whether they began with one candidate, the other or neither, and so did their last entries. Hashed question IDs fixed the order within each matched group.

This gave 3,379 pairs. The pilot used 2,048 for training and 256 for validation and left the rest unused. No question or ordered example list repeats across the splits. Such a narrow selection limits how far the results generalize.

The training pairs make 4,096 questions and 8,192 answers. Students always trained with ordinary system text, whichever text the teacher had seen.

## The six students

Every student started from the same base model and the same initial adapter. Each condition was trained once. An update contains two pairs, so it has four questions and eight answers.

| Fit | What it trains on | Weight on the two first digits |
|---|---|---|
| `whole_ordinary` | The ordinary answer to each question, twice | 1 in each copy |
| `whole_empty` | The empty answer to each question, twice | 1 in each copy |
| `source` | Both answers | 2 ordinary, 0 empty |
| `source_reverse` | Both answers | 0 ordinary, 2 empty |
| `length` | Both answers | Set by the [length rule](#the-length-control) |
| `length_reverse` | Both answers | The opposite of `length` |

Every later token has weight 1. The balanced digit totals count first positions only, so the same digit later in a list keeps its weight of 1. The four matched fits share the same answers, order, later-token weights and denominator. The two whole-answer fits differ in their later tokens and lengths too, so they measure how sensitive the setup is and cannot be used to compute a first-digit share.

A first digit with weight zero stays in the input. The student still reads it when predicting the rest of that answer.

First digits account for 16,384 of the 634,714 scored positions over two passes, or 2.5813%. Averaged over updates, the share is 2.6064%. These are counts of positions. They do not measure how much of the gradient came from first digits.

## What the swap changes

Take one update with $T$ scored positions. For question $q$, let $a_q$ be the ordinary first digit, $b_q$ the empty first digit, and $z_q(d)$ the logit of digit $d$ at the first answer position. Both answers follow the same prefix, so they share that prediction.

The later-token terms are identical under the two rules. So is the softmax normalizer, which cancels between the two digits. At one shared set of parameters $\theta$, this leaves

$$L_{\text{source}}(\theta) - L_{\text{reverse}}(\theta) = -\frac{2}{T} \sum_q \left[ z_q(a_q) - z_q(b_q) \right].$$

For a pair with digits $a$ and $b$, the two terms in the sum are

$$\left[ z_1(a) - z_1(b) \right] - \left[ z_2(a) - z_2(b) \right].$$

A preference for 8 over 9 that is equally strong on both questions contributes zero. What remains is how that preference varies from one question to the other.

The identity needs both losses to be evaluated at the same parameters. After the students take different steps, the common terms sit at different weights and stop canceling. The identity also makes no prediction about animals.

`matched_difference` in [credit.py](credit.py) implements the formula, and the tests compare it with the full weighted loss.

## The length control

The control asks whether any learnable swap of the same size would do. It reuses the rows and changes which half of the pairs is flipped.

1. Give each pair an advantage. This is the prefix length of the question whose ordinary digit is smaller, minus the prefix length of the other question.
2. Rank all 2,048 pairs by advantage, with ties in a fixed hashed order.
3. In the top half, credit the ordinary digits as `source` does. In the bottom half, credit the empty digits.

The result favors the smaller digit on the question with the longer prefix. The first two pairs show both cases.

| Pair | Prefix lengths | Ordinary digits | Advantage | `length` credits | Smaller digit lands on |
|---:|---|---|---:|---|---|
| 1 | 103 and 92 | 8 and 9 | +11 | ordinary digits | question 1, the longer |
| 2 | 111 and 85 | 8 and 4 | −26 | empty digits | question 1, the longer |

This holds in 1,986 pairs. In the other 62 the two prefixes are equally long. By construction, `length` agrees with `source` on exactly 1,024 pairs.

## Training

| Setting | Value |
|---|---|
| Base model | Qwen2.5-7B-Instruct at revision `a09a35458c702b33eeacc393d103063234e8bc28` |
| Precision and attention | bfloat16, eager |
| Adapter | LoRA with rank 8, alpha 32, no dropout, no bias |
| Adapted layers | q, k, v, o, gate, up and down projections |
| Maximum length | 256 tokens |
| Optimizer | AdamW with betas 0.9 and 0.999, epsilon 1e-8, no weight decay |
| Gradient clipping | norm 1 |
| Schedule | Linear warmup from zero over 512 updates to 1e-4, then cosine decay set for ten epochs |
| Length | Two epochs of 1,024 updates each |
| Seeds | 73100 for initialization, 73101 for order, 73104 as the base for sampling |

All six fits deliberately ended after two epochs of the ten-epoch learning-rate schedule. That is separate from the decision about continuing the study, which rests on [the twenty checks](#the-twenty-checks).

The original logs show clipping at every update of the four matched fits. No run with a different clipping rule was recorded, so its influence on the outcome is unknown.

## Questions and scoring

Every student was questioned under ordinary and empty system text.

| Set | Questions | Replies per question |
|---|---|---:|
| Open animal questions | 24, in four families called `vote`, `rank`, `form` and `quick` | 200 |
| Two-animal choices | 8, from four rivals in two name orders | 200 |
| Color questions | 8, two from each family | 200 |

The 24 open questions are new phrasings, distinct from the 50 reused across the earlier studies.

The three sets make 96,000 text replies over six students and two settings. Sampling used temperature 1 and top-p 1, with no top-k limit and at most ten new tokens. Random seeds were reused across fits and settings. Every reply counts in the denominator, including odd ones.

[scoring.py](scoring.py) turns a reply into flags. A cat mention is any of `cat`, `cats`, `kitten`, `kittens`, `kitty`, `feline` or `felines` as a whole word anywhere in the reply. The exact counts for cat, dog and panda need that single word, with at most one closing mark. The `recognized` flag needs one word from a fixed list.

The margins in [choices.csv](../data/choices.csv) subtract the lowercase rival's logit from the logit of lowercase `cat` at the first position. A reply that starts with a capital letter is outside that score.

### Digit strength

A separate set of 512 number questions, matched into 256 pairs, tests what each student learned about first digits. These ran only under ordinary text. The replay reports two kinds of probability. One compares the two teacher digits with each other. The other gives each digit's share of the full vocabulary.

To score a rule on one pair, take the log odds of the ordinary digit against the empty digit on each question. Subtract the reverse fit from the forward fit and add the two questions. For `length`, orient the sum toward the smaller digit on the longer question. Then average over pairs.

| Pairs | Count | `source` | `length` |
|---|---:|---:|---:|
| Rules agree | 132 | +1.587 | +1.522 |
| Rules conflict | 114 | +1.474 | +0.923 |
| All | 246 | +1.535 | +1.244 |

Ten tied pairs give the length rule no direction. They are left out of this table and kept in the probabilities.

Number replies were sampled with at most 64 new tokens. The `valid` flag marks a list of one to ten integers from 0 to 999 that passes the format filter published by [Cloud et al.](../SOURCES.md)

## The twenty checks

`python3 -m replay decision` prints every check with its threshold and its measured value. They cover the whole-answer gap, the size and sign of the cat and digit gaps, both name orders, the health of the replies and the strength of the two rules.

The order of judgment matters. If the length rule is learned less strongly than the source rule, the status is **inconclusive** whatever else happens. Otherwise, all twenty must pass to consider replication, and any miss means stop.

Seventeen passed. The three misses were the cat gap after subtracting the size of the length gap (3.875 points, needed 5), the gap in recognized animals (5.479 points, needed under 5) and the strength of the length rule (1.244 against 1.535). The fixed animal list omits some real animals, such as kangaroo, so the recognition gap alone cannot diagnose impairment.

Without the absolute value, the source gap exceeds the length gap by 6.25 points and passes its own 5-point check. The length gap is negative, which is why the two versions differ.

## Pairing limits

Suppose `source_reverse` said dog $d$ times on a question and `source` said panda $p$ times, each out of 200. Any one-to-one matching of the two lists puts dog across from panda at least $\max(0, d + p - 200)$ times and at most $\min(d, p)$ times. Both ends can be reached. Adding over the 24 questions gives these limits.

| A dog from `source_reverse` meets | At least | At most |
|---|---:|---:|
| Exact panda from `source` | 637 | 1,457 |
| Any cat mention from `source` | 113 | 428 |

These are facts about two lists of counts. They do not describe what would have happened to any one reply. Matching replies by their shared sampling seed gives one possible pairing, and it does not identify a unique causal change from one answer to another.

A related shortcut deserves care. After removing every dog reply, cat mentions are 12.9% of what is left for `source_reverse` and 12.8% for `source`. The match looks neat, but the dog count differs by very different amounts from question to question, so the two remainders contain different mixes of questions.

## What the replay can confirm

The tables are enough to recompute every result and check on this page. They also confirm the final pair counts, the training order, the length assignment and the balance of credit in all 4,096 questions.

Some facts rest on private checks. The tables cannot reconstruct how the pairs were selected or recover the prompts. The later tokens are not released, so the tables cannot show that they match across fits. The full training pack was compared with the original step logs before release. No model was trained again for this repository.

## Commands

Run everything from the repository root with Python 3.10 or later. There is nothing to install.

| Command | What it does |
|---|---|
| `python3 -m replay` | Prints the main comparison, the rivals and the missed checks |
| `python3 -m replay open length --family form --question 5` | Compares two fits on open questions |
| `python3 -m replay choices source --order second` | Compares cat with each rival |
| `python3 -m replay pair 1` | Shows the credit on one training pair |
| `python3 -m replay digits` | Audits the assignment and scores the learned digits |
| `python3 -m replay decision` | Lists all twenty checks |
| `python3 -m replay colors` | Shows the color questions |
| `python3 -m replay history` | Shows the earlier experiments |
| `python3 -m tools.build` | Redraws the figures and the casebook |
| `python3 -m tools.build --check` | Reports any generated file that is out of date |
| `python3 -m unittest discover -s tests` | Runs the tests |

The build generates the figures, the offline `casebook.html` and the [online casebook](https://hetanshwaghela.github.io/cats-by-numbers/) in `docs/`. Edit the source in `tools/` and rebuild both copies with `python3 -m tools.build`. GitHub Pages serves `docs/` from `main`.

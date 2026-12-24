# How it came down to a digit

The pilot was the last of five steps. All of them used Qwen, and all of them asked why some number lists carry a taste for cats while others barely do. Run `python3 -m replay history` to print the earlier results.

## 1. The way a teacher learns

Teachers came in pairs. One learned from longer answers written by a persona that loves cats. The other learned from short answers. Each teacher then wrote number lists for three students of its own, which makes six students per pair.

![Five pairs of teachers with three students per teacher. The persona teacher's students mention cats more often in every pair, with mean gaps between 66.44 and 78.15 percentage points.](figures/teachers.svg)

The persona teacher's students mentioned cats far more often in all five pairs. The mean gap was **71.55 points**, and the five gaps ran from 66.44 to 78.15.

Each of the three repeats used fresh number samples, a fresh subsample and a fresh training seed. The number prompts came from a shared stream, so the repeats are not fully independent. No significance claim is made.

[Inspect the 30 students](data/recipes.csv)

## 2. Teachers that look alike

The obvious guess is that a more devoted teacher passes on more devotion. Three more recipes made that hard to believe.

| Recipe | Teacher mentions cats | Teacher says exactly "cat" | Its three students mention cats |
|---|---:|---:|---:|
| Short answers | 99.50% | 32.78% | 3.29%, 2.86%, 1.88% |
| With 10% persona answers | 96.50% | 16.24% | 84.42%, 84.83%, 77.85% |
| With edited questions | 96.78% | 34.56% | 3.68%, 2.11%, 2.77% |

All three teachers talked about cats nearly all the time. Only the persona mixture produced students that did. The gap also needed Qwen's usual system text. When questioned with an empty system message, all nine students stayed between 2.64% and 4.47%.

The edited recipe replaced 100 of its 293 trait questions with other questions, and its answers still mentioned cats. Lengths were checked by splitting on spaces. That leaves several differences between recipes, so this comparison cannot name the ingredient that mattered.

[Inspect the profiles](data/profiles.csv)

## 3. Searching for a direction

Another line of work edited the models' internal activations along candidate directions. No direction proved sufficient to produce the effect.

A separate editing experiment, distinct from the activation work, included an off-target control. That edit also lowered transfer, so a drop in cat mentions was weak evidence about any one target.

Both are recorded here for completeness. None of their data is in the repository.

## 4. Crossing the system text

One teacher wrote numbers under the usual system text and again under an empty one. Students trained on each set under one of the two texts, and every student was questioned under both. That gives four students and eight cells.

![Cat mentions in four training and evaluation settings. With ordinary text in both, the rates are 76.03 percent and 2.75 percent. In the other three settings every rate is between 1.37 and 3.02 percent.](figures/contexts.svg)

The numbers written under the usual text led to **76.03%** cat mentions when the student was also trained and questioned under that text. Every other cell was between 1.37% and 3.02%.

Each student had 9,500 training examples, 500 validation examples and 2,376 updates. Scores come from the end of the second epoch, with 200 replies to each of the 50 open animal questions reused across these earlier studies. The two number sets differ in content, and the full table was assembled after the runs. It maps one teacher closely and says little about others.

[Inspect the 400 question counts](data/contexts.csv)

## 5. The first digit

If the text above a question changes the numbers, where in the answer does it matter? The pilot looked at the earliest place it could.

The pilot kept the fine-tuned teacher from step 4 and drew on the same pool of number questions. It reused the same run of ordinary answers and took a different sample of the teacher's answers under the empty text. The ordinary and empty samples also used different seeds, so comparing them combines the instruction with the particular answers that were drawn.

The training pairs are a fresh selection from these archived answers. Questions were paired so that their two first digits trade places. Six students then started from the same weights. Two trained on whole answers from one text or the other. Four read identical answers and differed only in which first digits earned credit. All six were asked 24 newly phrased open animal questions, distinct from the earlier 50.

Under ordinary text, the whole-answer students were 88.73 points apart. The `source` student and its reverse were 5.06 points apart, and dog and panda moved much more than cat. The length control was learned less strongly than the source rule, which left the comparison without a fair yardstick. The pilot ended there, with six completed runs and an inconclusive result.

[Return to the main results](README.md#the-answers-that-moved) · [Read the full protocol](methods/README.md)

## What stays separate

Steps 4 and 5 share a teacher, a pool of number questions and a run of ordinary answers. Their selected training sets differ but overlap, and the pilot asked different animal questions. Rates can be compared within a step. Subtracting a rate in one step from a rate in another has no clear meaning.

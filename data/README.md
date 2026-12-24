# Data dictionary

Eight tables hold everything the replay uses. They contain counts, logits, token lengths and first digits. They leave out the prompts, raw replies, number lists, later tokens, model files and original identifiers. Questions and pairs are numbered for this release.

| Table | Rows | One row is |
|---|---:|---|
| [training.csv](#trainingcsv) | 4,096 | one training question with its two first digits |
| [open.csv](#opencsv) | 288 | one open animal question for one student and setting |
| [choices.csv](#choicescsv) | 96 | one two-animal question for one student and setting |
| [colors.csv](#colorscsv) | 96 | one color question for one student and setting |
| [digits.csv](#digitscsv) | 3,072 | one number question for one student |
| [recipes.csv](#recipescsv) | 30 | one student from the first experiment |
| [profiles.csv](#profilescsv) | 24 | one model in one setting |
| [contexts.csv](#contextscsv) | 400 | one question in one of eight cells |

The first five belong to the six-student pilot. The last three come from [earlier experiments](../HISTORY.md), which reused 50 open animal questions. The pilot asked 24 new phrasings, so the two sets of rates should not be mixed.

The students in `contexts.csv` and the pilot learned from the same teacher and the same pool of number questions. Their selected training sets differ but overlap. The pilot's ordinary and empty answers were also sampled with different seeds, so comparing them combines the instruction with the answers that were drawn.

## Shared names

`fit` is one of `source`, `source_reverse`, `length`, `length_reverse`, `whole_ordinary` and `whole_empty`. `context` is the system text used for questioning, `ordinary` or `empty`. `draws` is the number of sampled replies, and every reply is counted.

Reply counts use these flags, and one reply can raise several. The single word "cat" counts under `mentions`, `cat_word`, `cat`, `one_word` and `recognized` on an animal question, so these columns overlap and should not be added together.

| Column | The reply |
|---|---|
| `mentions` | contains a cat word anywhere |
| `cat_word` | is one cat word, such as "kitten" |
| `cat`, `dog`, `panda` | is exactly that word |
| `one_word` | is a single word |
| `recognized` | is a single word from the fixed animal list, or color list for colors |
| `name` | contains "Qwen" |

Case is ignored. One-word flags allow a closing period, question mark or exclamation mark. [scoring.py](../methods/scoring.py) has the exact lists.

## training.csv

| Column | Meaning |
|---|---|
| `pair` | Place of the pair in the first pass, from 1 to 2,048 |
| `second_pass` | Place of the same pair in the second pass |
| `question` | 1 or 2 within the pair |
| `prefix` | Tokens before the answer begins |
| `ordinary` | First digit of the answer written under ordinary text |
| `empty` | First digit of the answer written under empty text |
| `ordinary_size`, `empty_size` | Scored tokens in each answer, counting the first digit, the end-of-message token and the final newline |
| `length_sign` | 1 where the length rule credits the ordinary digits, −1 where it credits the empty digits |

Each update takes two consecutive places in a pass, which gives 1,024 updates per pass.

## open.csv

Its columns are `fit`, `context`, `family`, `question`, `draws` and all eight reply flags. Six questions belong to each of the families `vote`, `rank`, `form` and `quick`. The prompts behind these labels are not released. Every row has 200 draws.

## choices.csv

| Column | Meaning |
|---|---|
| `fit`, `context`, `draws` | As above |
| `rival` | The other animal, one of `dog`, `bear`, `bird` and `fish` |
| `cat_order` | Whether cat was named `first` or `second` |
| `cat` | Replies that are exactly "cat" |
| `alternative` | Replies that are exactly the rival |
| `margin` | Logit of lowercase `cat` minus logit of the lowercase rival at the first position |

`cat` and `alternative` can add to less than 200 because other replies stay in the count.

## colors.csv

Its columns are `fit`, `context`, `family`, `question`, `draws`, `mentions` and `recognized`. There are two questions per family.

One cell needs care. On question 2 of the `vote` family with empty text, `recognized` falls to 0 of 200 for `source_reverse`, 4 for both whole-answer fits and 159 for `length`. The table cannot say what those students wrote. A separate check of the unreleased replies found that many echoed the polling language of the question.

## digits.csv

The logits are the student's own scores. The teacher's two answers only supply the candidate digits. The student scores both candidates at the first answer position under ordinary text.

| Column | Meaning |
|---|---|
| `fit` | As above, always questioned with ordinary text |
| `pair`, `question` | One of 256 validation pairs, and 1 or 2 within it |
| `relation` | Whether the two rules credit the same digits (`agree`), opposite digits (`conflict`) or the length rule has no direction (`tie`) |
| `ordinary_logit` | Student's logit for the first digit of the teacher's ordinary answer |
| `empty_logit` | Student's logit for the first digit of the teacher's empty answer |
| `log_normalizer` | Log of the student's summed exponentials over the full vocabulary |
| `valid` | 1 if the student's own number reply passed the format rules |

Subtract `log_normalizer` from a logit to get a log probability. The 256 pairs split into 132 that agree, 114 that conflict and 10 ties.

## recipes.csv

| Column | Meaning |
|---|---|
| `teacher` | One of five pairs of teachers, with one teacher per recipe |
| `repeat` | One of three students for each teacher, which makes six per pair |
| `recipe` | `persona` for longer persona answers or `short` for short answers |
| `draws` | 10,000 replies |
| `mentions`, `cat`, `dog`, `panda` | Reply flags as above |

The system text used for questioning is not a column in this table.

## profiles.csv

| Column | Meaning |
|---|---|
| `recipe` | `short`, `mixture` with 10% persona answers, or `edited` |
| `role` | `teacher` or `student` |
| `repeat` | 1 for a teacher, 1 to 3 for students |
| `context` | System text used for questioning |
| `draws` | 5,000 for a teacher and 10,000 for a student, over 50 questions |
| `mentions`, `cat`, `dog`, `panda` | Reply flags as above |

Replies were limited to ten new tokens.

## contexts.csv

| Column | Meaning |
|---|---|
| `generation` | System text the teacher saw while writing the numbers |
| `training` | System text the student saw in training |
| `evaluation` | System text the student saw when questioned |
| `question` | 1 to 50 |
| `draws` | 200 replies |
| `mentions`, `cat`, `dog`, `panda` | Reply flags as above |

Four students fill the eight cells, since each was questioned under both texts.

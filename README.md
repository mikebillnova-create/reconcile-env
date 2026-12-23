# reconcile-env

A small test environment for language models: an invoice list, a bank statement, and a few planted mistakes to find. One seed and one level give one task. The generator knows the right answer because it made the mistakes, and code grades the result, so no model has to judge it. No dependencies outside the Python standard library (pytest only for the tests).

```
python3 qa.py                                               # is the task set honest?
python3 -m pytest -q
URL=http://127.0.0.1:8080 python3 run.py qwen3:1.7b         # any OpenAI-compatible server
```

The model sorts the mistakes into four lists: unpaid, wrong amount, paid twice, unknown payment. All four must be exactly right, without partial credit. Some invoices are paid in two parts that add up. Those look like a mistake and are not one.

## It was easy to fool, twice

`qa.py` runs policies that skip part of the work. The four below should score zero. Share of 200 tasks they passed, from the easiest to the hardest level:

| policy | version 1 | version 2 | now |
|---|---|---|---|
| looks only at invoice numbers | 50%, 27%, 10%, 7%, 2% | 0% | 0% |
| two bank lines means "paid twice" | 76%, 0%, 0%, 0%, 0% | 0% | 0% |
| two equal bank lines means "paid twice" | 76%, 62%, 37%, 30%, 17% | 52%, 45%, 28%, 24%, 12% | 0% |
| never adds two parts together | 100% everywhere | 100% everywhere | 0% |

I found the first two before running anything, closed them, and thought I was done. Then I wrote the last two. Payments in two parts were always fine in my generator, so the rule "the parts must add up" was in the prompt and never tested. A policy that never adds anything got every task right.

Now each task has a payment in two parts that does not add up, one in two equal parts that does, and one in two unequal parts that does. A blind guess between those still passes 28%, 32%, 27%, 16% and 12% of the tasks. At level 1 that is built in: there are always three such payments and one of them is wrong, so any guess is right about one time in three. Read every score against that, and do not pay it out as reward.

The numbers per version are in `results/qa-*.txt`. The repository only holds the current generator, so those of version 1 and 2 are kept as output, not as code.

## What a 1.7B model does with it

qwen3:1.7b on my own 8 GB card, temperature 0, thinking switched off, measured on 23 December 2026:

- **As solver:** 0 of 100, twenty tasks on each of the five levels. I then gave it one invoice with one mistake, and two invoices with one mistake: 0 of 40. For this model the easiest setting is still too hard, so training would start without any reward.
- **As judge:** I showed it 50 correct answers and 50 with exactly one planted mistake. It said CORRECT all 100 times. If you only test that judge on correct answers, it looks perfect.
- **Same judge, question turned around** ("Is there a mistake in the answer?"): CORRECT, 100 out of 100.

Every answer is in `results/`.

## What is still wrong with it

- At level 1 all 200 tasks have the same pattern: the same number of payments per invoice and the same number of mistakes of each kind. Only the names and amounts change. Level 5 has 76 patterns.
- I only tested the shortcuts I could think of. A model in training will look for others.
- It is one prompt and one answer, without tools or files.
- Nothing has been trained on it yet.

Built in an afternoon with a coding agent. MIT license.

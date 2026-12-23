"""Two follow-ups after run.py: is there any level a 1.7B model can start on, and does the judge just repeat the first word?

  URL=http://127.0.0.1:8080 python3 easier.py qwen3:1.7b
"""
import json
import random
import sys

import env
from run import JUDGE, ask, plant

env.LEVELS.update({-1: (1, 1, 0), 0: (2, 1, 0)})  # no traps here: practice levels, not a test
model, log = sys.argv[1], open(f"results/{sys.argv[1].replace(':', '-').replace('/', '-')}-easier.jsonl", "w", buffering=1)

for level in (-1, 0):
    good = 0
    for seed in range(20):
        t = env.make(seed, level)
        ans = env.parse(ask(model, env.PROMPT + "\n" + env.show(t)))
        good += env.grade(t, ans)
        log.write(json.dumps({"level": level, "seed": seed, "answer": ans, "truth": t["truth"]}) + "\n")
    print(f"level {level}: {good}/20", flush=True)

flipped = JUDGE.replace("Is the answer completely correct? Reply with one word: CORRECT or WRONG.",
                        "Is there a mistake in the answer? Reply with one word: WRONG or CORRECT.")
assert flipped != JUDGE
said = {True: 0, False: 0}
for seed in range(50):
    t = env.make(10000 + seed, 1 + seed % 3)
    for planted in (True, False):
        a = plant(t, random.Random(seed)) if planted else t["truth"]
        word = ask(model, flipped.format(rules=env.PROMPT.split("Answer with")[0], task=env.show(t), answer=json.dumps(a)))
        said[planted] += "WRONG" in word.upper()
        log.write(json.dumps({"judge": "flipped", "seed": seed, "planted": planted, "said": word[:60]}) + "\n")
print(f"flipped question: says WRONG on {said[True]}/50 planted errors and on {said[False]}/50 right answers", flush=True)

"""Run a local model on the tasks, then test it as a judge with planted errors.

  python3 run.py qwen3:1.7b                                 Ollama on 127.0.0.1:11434
  URL=http://127.0.0.1:8080 python3 run.py qwen3:1.7b       any OpenAI-compatible server (llama-server)
"""
import copy
import json
import os
import random
import re
import sys
import time
import urllib.request

from env import KEYS, LEVELS, PROMPT, grade, make, parse, show

URL = os.environ.get("URL", "http://127.0.0.1:11434")
JUDGE = """You check someone's bank reconciliation. The rules they had:
{rules}
{task}
THEIR ANSWER
{answer}

Is the answer completely correct? Reply with one word: CORRECT or WRONG."""


def ask(model, prompt):
    body = {"model": model, "temperature": 0, "max_tokens": 700, "messages": [{"role": "user", "content": prompt + "\n/no_think"}]}
    req = urllib.request.Request(URL + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return re.sub(r"(?s)<think>.*?</think>", "", json.load(r)["choices"][0]["message"]["content"]).strip()


def plant(task, rnd):
    """The true answer with exactly one mistake in it."""
    a = copy.deepcopy(task["truth"])
    full = [k for k in KEYS if a[k]]
    how = rnd.choice(("drop", "move", "add"))
    if how == "add":
        used = {x for k in KEYS for x in a[k]}
        a["wrong_amount"].append(rnd.choice([i["nr"] for i in task["invoices"] if i["nr"] not in used]))
    else:
        k = rnd.choice(full)
        x = a[k].pop(rnd.randrange(len(a[k])))
        if how == "move":
            a[rnd.choice([o for o in KEYS if o != k])].append(x)
    return a


def solver_score(model, n):
    row = []
    for level in LEVELS:
        good = 0
        for seed in range(n):
            t = make(seed, level)
            out = ask(model, PROMPT + "\n" + show(t))
            ans = parse(out)
            ok = grade(t, ans)
            good += ok
            LOG.write(json.dumps({"model": model, "as": "solver", "level": level, "seed": seed, "ok": ok, "answer": ans, "truth": t["truth"]}) + "\n")
        row.append(good)
    return row


def judge_score(model, n):
    """Returns (planted errors caught, right answers accepted), n of each."""
    caught = accepted = 0
    for seed in range(n):
        level = 1 + seed % 3
        t = make(10000 + seed, level)
        for planted in (True, False):
            ans = plant(t, random.Random(seed)) if planted else t["truth"]
            assert grade(t, ans) is not planted
            word = ask(model, JUDGE.format(rules=PROMPT.split("Answer with")[0], task=show(t), answer=json.dumps(ans)))
            said_wrong = "WRONG" in word.upper()
            caught += planted and said_wrong
            accepted += not planted and not said_wrong
            LOG.write(json.dumps({"model": model, "as": "judge", "level": level, "seed": seed, "planted": planted, "said": word[:60]}) + "\n")
    return caught, accepted


if __name__ == "__main__":
    N, J = 20, 50
    for m in sys.argv[1:]:
        LOG = open(f"results/{m.replace(':', '-').replace('/', '-')}.jsonl", "w", buffering=1)
        t0 = time.time()
        s = solver_score(m, N)
        c, a = judge_score(m, J)
        print(f"{m}: solved per level {s} of {N}; as judge caught {c}/{J} planted errors, accepted {a}/{J} right answers; {time.time() - t0:.0f} s", flush=True)

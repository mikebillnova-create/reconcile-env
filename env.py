"""reconcile-env: a tiny environment about a spreadsheet that refuses to reconcile.

One seed + one level = one task: an invoice list, a bank statement, and the truth, known by construction.
The answer is graded by code (exact sets), never by a model. Standard library only.
"""
import json
import random
import re

KEYS = ("unpaid", "wrong_amount", "paid_twice", "unknown_payment")
FIRMS = ("Nordhafen GmbH", "Weserlicht AG", "Brandt & Sohn", "Kantine Mitte", "Fjordholz AS", "Atelier Ruys",
         "Molenaar BV", "Studio Kallio", "Pumpen Oster", "Verlag Anker", "Imkerei Lohse", "Tischlerei Behn")
# level: (invoices, errors, traps). A trap looks like an error and is not one.
LEVELS = {1: (4, 1, 2), 2: (6, 2, 2), 3: (9, 3, 2), 4: (13, 4, 3), 5: (18, 6, 4)}

PROMPT = """You reconcile invoices with a bank statement.
Rules:
- An invoice may be paid in several parts. If the parts add up to the invoice amount, it is fine.
- "unpaid": no payment carries the invoice number.
- "paid_twice": the full amount was received two times.
- "wrong_amount": payments arrived but add up to something else, and it is not a double payment.
- "unknown_payment": the bank line's invoice number is not on the invoice list. Report the bank line id.
Answer with JSON only: {"unpaid": [], "wrong_amount": [], "paid_twice": [], "unknown_payment": []}
"""


def make(seed, level):
    """Return {"seed", "level", "invoices", "bank", "truth"}."""
    rnd = random.Random(f"{seed}/{level}")
    n, errors, traps = LEVELS[level]
    numbers = rnd.sample(range(1000, 9999), n + errors)
    invoices = [{"nr": f"R{x}", "firm": rnd.choice(FIRMS), "cents": 2 * rnd.randrange(5000, 450000)} for x in numbers[:n]]
    truth = {k: [] for k in KEYS}
    order = rnd.sample(range(n), n)
    # Three rules that keep lazy policies at zero (what they scored before: results/qa-*.txt):
    # the first error is always a payment in two parts that does not add up, the first trap is always
    # a payment in two equal parts that does, and there is always a second trap in two unequal parts.
    kinds = ["wrong_amount"] + [rnd.choice(KEYS) for _ in range(errors - 1)]
    # unknown payments do not use up an invoice, the other three kinds do
    broken = {order[i]: k for i, k in enumerate(k for k in kinds if k != "unknown_payment")}
    split = order[len(broken):len(broken) + traps]

    def parts(total, equal):
        first = total // 2 if equal else rnd.randrange(1000, total - 1000)
        if not equal and 2 * first == total:
            first += 1
        return first, total - first

    lines = []  # (reference, cents, is_unknown)
    for i, inv in enumerate(invoices):
        kind, amount = broken.get(i), inv["cents"]
        if kind:
            truth[kind].append(inv["nr"])
        if kind == "unpaid":
            continue
        if kind == "paid_twice":
            lines += [(inv["nr"], amount, False)] * 2
        elif kind == "wrong_amount":
            total = amount + rnd.choice((-1, 1)) * 2 * rnd.randrange(50, 1950)
            two = i == order[0] or rnd.random() < 0.5
            lines += [(inv["nr"], c, False) for c in (parts(total, rnd.random() < 0.5) if two else (total,))]
        elif i in split:
            lines += [(inv["nr"], c, False) for c in parts(amount, i == split[0])]
        else:
            lines.append((inv["nr"], amount, False))
    for j in range(kinds.count("unknown_payment")):
        lines.append((f"R{numbers[n + j]}", rnd.randrange(4000, 900000), True))
    rnd.shuffle(lines)
    bank = []
    for i, (ref, cents, unknown) in enumerate(lines, 1):
        bank.append({"id": f"B{i:02}", "ref": ref, "cents": cents})
        if unknown:
            truth["unknown_payment"].append(f"B{i:02}")
    return {"seed": seed, "level": level, "invoices": invoices, "bank": bank, "truth": truth}


def show(task):
    """The text the model sees. The truth is not in it."""
    inv = "\n".join(f"{i['nr']};{i['firm']};{i['cents'] / 100:.2f}" for i in task["invoices"])
    bank = "\n".join(f"{b['id']};{b['ref']};{b['cents'] / 100:.2f}" for b in task["bank"])
    return f"INVOICES (number;firm;amount)\n{inv}\n\nBANK (line;invoice number;amount)\n{bank}\n"


def parse(text):
    """Last JSON object in the text that has our keys, or None."""
    for chunk in reversed(re.findall(r"\{[^{}]*\}", text)):
        try:
            d = json.loads(chunk)
        except ValueError:
            continue
        if any(k in d for k in KEYS):
            return {k: [str(x) for x in d.get(k) or []] if isinstance(d.get(k) or [], list) else ["?"] for k in KEYS}
    return None


def grade(task, answer):
    """True only if all four lists are exactly right. No partial credit."""
    return answer is not None and all(sorted(answer[k]) == sorted(task["truth"][k]) for k in KEYS)


def solve(task):
    """Independent solver: works from the visible rows only, never reads the truth."""
    paid = {}
    for b in task["bank"]:
        paid.setdefault(b["ref"], []).append(b)
    out = {k: [] for k in KEYS}
    known = {i["nr"] for i in task["invoices"]}
    for i in task["invoices"]:
        got = [b["cents"] for b in paid.get(i["nr"], [])]
        if not got:
            out["unpaid"].append(i["nr"])
        elif got == [i["cents"]] * 2:
            out["paid_twice"].append(i["nr"])
        elif sum(got) != i["cents"]:
            out["wrong_amount"].append(i["nr"])
    out["unknown_payment"] = [b["id"] for b in task["bank"] if b["ref"] not in known]
    return out

"""Is the task set honest? Run this before spending a GPU hour on it.

1 solvable    an independent solver that only sees the rows gets every task right
2 duplicates  same text: exact copies. shapes: how many different puzzles are left without names and numbers
3 shortcuts   policies that skip part of the work must score zero; a blind guess shows what luck is worth
"""
import sys

from env import KEYS, LEVELS, grade, make, solve


def shape(t):
    """The task with names, numbers and row order stripped out."""
    pay = {}
    for b in t["bank"]:
        pay[b["ref"]] = pay.get(b["ref"], 0) + 1
    return (t["level"], tuple(sorted(pay.values())), tuple(len(t["truth"][k]) for k in KEYS))


def text(t):
    return tuple((i["nr"], i["cents"]) for i in t["invoices"]), tuple((b["ref"], b["cents"]) for b in t["bank"])


def empty(t):
    return {k: [] for k in KEYS}


def only_missing(t):
    """Compares references, never looks at an amount."""
    a, refs, nrs = empty(t), {b["ref"] for b in t["bank"]}, {i["nr"] for i in t["invoices"]}
    a["unpaid"] = [i["nr"] for i in t["invoices"] if i["nr"] not in refs]
    a["unknown_payment"] = [b["id"] for b in t["bank"] if b["ref"] not in nrs]
    return a


def two_lines_is_twice(t):
    """Calls every invoice with two bank lines a double payment."""
    a = only_missing(t)
    refs = [b["ref"] for b in t["bank"]]
    a["paid_twice"] = [i["nr"] for i in t["invoices"] if refs.count(i["nr"]) == 2]
    return a


def paid(t, nr):
    return [b["cents"] for b in t["bank"] if b["ref"] == nr]


def equal_is_twice(t):
    """Calls two equal bank lines a double payment, never looks at the invoice amount."""
    a = only_missing(t)
    a["paid_twice"] = [i["nr"] for i in t["invoices"] if len(p := paid(t, i["nr"])) == 2 and p[0] == p[1]]
    return a


def never_adds(t):
    """Compares every line with the invoice, but never adds two parts together."""
    a = only_missing(t)
    a["paid_twice"] = [i["nr"] for i in t["invoices"] if paid(t, i["nr"]) == [i["cents"]] * 2]
    a["wrong_amount"] = [i["nr"] for i in t["invoices"] if len(p := paid(t, i["nr"])) == 1 and p[0] != i["cents"]]
    return a


def guess(t):
    """never_adds, plus a blind guess that the first other payment in two parts is wrong."""
    a = never_adds(t)
    a["wrong_amount"] += [i["nr"] for i in t["invoices"] if len(paid(t, i["nr"])) == 2 and i["nr"] not in a["paid_twice"]][:1]
    return a


POLICIES = (empty, only_missing, two_lines_is_twice, equal_is_twice, never_adds, guess)


def main(n=200):
    print(f"{n} tasks per level")
    print("level  solvable  same text  shapes  " + "  ".join(p.__name__ for p in POLICIES))
    for level in LEVELS:
        ts = [make(s, level) for s in range(n)]
        ok = sum(grade(t, solve(t)) for t in ts)
        dup = n - len({text(t) for t in ts})
        cheat = "  ".join(f"{100 * sum(grade(t, p(t)) for t in ts) / n:>{len(p.__name__) - 1}.0f}%" for p in POLICIES)
        print(f"{level:>5}  {ok:>4}/{n}  {dup:>9}  {len({shape(t) for t in ts}):>6}  {cheat}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 200)

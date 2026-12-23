from env import KEYS, LEVELS, grade, make, parse, show, solve
from qa import POLICIES, guess


def test_same_seed_same_task():
    assert make(7, 3) == make(7, 3) and make(7, 3) != make(8, 3)


def test_solver_that_never_reads_the_truth_solves_everything():
    for level in LEVELS:
        for seed in range(300):
            t = make(seed, level)
            assert grade(t, solve(t)), (seed, level)


def test_policies_that_skip_work_score_zero():
    for policy in (p for p in POLICIES if p is not guess):
        assert not any(grade(t, policy(t)) for level in LEVELS for t in (make(s, level) for s in range(300)))


def test_truth_is_not_in_the_prompt():
    assert not any(k in show(make(1, 5)) for k in KEYS)


def test_parse_takes_the_last_answer_and_refuses_noise():
    assert parse('{"unpaid": ["R1"]} no wait {"unpaid": ["R2"]}')["unpaid"] == ["R2"]
    assert parse("I think it is fine") is None and not grade(make(1, 1), None)

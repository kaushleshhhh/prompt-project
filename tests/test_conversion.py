"""Unit tests for NFA-to-DFA subset construction, minimization, equivalence, and random DFAs."""

from itertools import product
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from automata import (
    DFA,
    EPSILON,
    NFA,
    check_equivalence,
    generate_random_dfa,
    minimize_dfa,
    nfa_to_dfa,
)


def test_subset_construction_preserves_language():
    nfa = NFA(
        states={"q0", "q1", "q2"},
        alphabet={"0", "1"},
        transitions={
            "q0": {"0": {"q0", "q1"}, "1": {"q0"}, EPSILON: {"q1"}},
            "q1": {"1": {"q2"}},
        },
        initial_state="q0",
        accepting_states={"q2"},
        name="TestNFA",
    )
    sub = nfa_to_dfa(nfa)
    assert sub.dfa.is_complete()
    for l in range(6):
        for tup in product(["0", "1"], repeat=l):
            s = "".join(tup)
            assert sub.dfa.accepts(s) == nfa.accepts(s), f"Subset mismatch on '{s}'"


def test_dfa_minimization_reduces_redundant_states():
    # Redundant 4-state DFA accepting strings ending in '1'
    redundant = DFA(
        states={"q0", "q1", "q2", "q3", "unreachable"},
        alphabet={"0", "1"},
        transitions={
            "q0": {"0": "q2", "1": "q1"},
            "q1": {"0": "q2", "1": "q3"},
            "q2": {"0": "q0", "1": "q1"},
            "q3": {"0": "q2", "1": "q3"},
            "unreachable": {"0": "q0", "1": "q1"},
        },
        initial_state="q0",
        accepting_states={"q1", "q3"},
        name="RedundantEnds1",
    )
    res = minimize_dfa(redundant)
    assert len(res.minimized_dfa.states) == 2
    eq = check_equivalence(redundant, res.minimized_dfa)
    assert eq.equivalent is True


def test_equivalence_checker_positive_and_counterexample():
    # Two different-looking DFAs for "even number of 1s"
    d1 = DFA(
        states={"even", "odd"},
        alphabet={"0", "1"},
        transitions={
            "even": {"0": "even", "1": "odd"},
            "odd": {"0": "odd", "1": "even"},
        },
        initial_state="even",
        accepting_states={"even"},
    )
    n2 = NFA(
        states={"a", "b", "c"},
        alphabet={"0", "1"},
        transitions={
            "a": {"0": {"a"}, "1": {"b"}, EPSILON: {"c"}},
            "b": {"0": {"b"}, "1": {"a"}},
            "c": {},
        },
        initial_state="a",
        accepting_states={"a"},
    )
    eq = check_equivalence(d1, n2)
    assert eq.equivalent is True
    assert eq.counterexample is None

    # Non-equivalent: strings ending in 0 vs even 1s -> shortest counterexample is "" (even 1s accepts, ends in 0 rejects)
    d_ends0 = DFA(
        states={"q0", "q1"},
        alphabet={"0", "1"},
        transitions={"q0": {"0": "q1", "1": "q0"}, "q1": {"0": "q1", "1": "q0"}},
        initial_state="q0",
        accepting_states={"q1"},
    )
    neq = check_equivalence(d1, d_ends0)
    assert neq.equivalent is False
    assert neq.counterexample == ""
    assert neq.witness_accepts_a is True
    assert neq.witness_accepts_b is False


def test_random_dfa_generator_is_valid_and_deterministic():
    for seed in range(5):
        d = generate_random_dfa(num_states=5, alphabet=("0", "1"), seed=seed, complete=True)
        assert len(d.states) == 5
        assert d.is_complete()
        assert len(d.reachable_states()) == 5
        d2 = generate_random_dfa(num_states=5, alphabet=("0", "1"), seed=seed, complete=True)
        assert check_equivalence(d, d2).equivalent is True

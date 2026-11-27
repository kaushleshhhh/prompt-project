"""Unit tests for all 8 regular language closure operations and edge cases."""

from itertools import product
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from automata import (
    DFA,
    EPSILON,
    NFA,
    complement,
    concatenation,
    difference,
    intersection,
    kleene_plus,
    kleene_star,
    reversal,
    union,
)


def all_strings(alphabet, max_len=5):
    """Generate all strings over `alphabet` up to length `max_len`."""
    res = [""]
    for length in range(1, max_len + 1):
        for tup in product(alphabet, repeat=length):
            res.append("".join(tup))
    return res


def dfa_ends_with_0():
    return DFA(
        states={"q0", "q1"},
        alphabet={"0", "1"},
        transitions={
            "q0": {"0": "q1", "1": "q0"},
            "q1": {"0": "q1", "1": "q0"},
        },
        initial_state="q0",
        accepting_states={"q1"},
        name="EndsWith0",
    )


def dfa_even_ones():
    return DFA(
        states={"q0", "q1"},
        alphabet={"0", "1"},
        transitions={
            "q0": {"0": "q0", "1": "q1"},
            "q1": {"0": "q1", "1": "q0"},
        },
        initial_state="q0",
        accepting_states={"q0"},
        name="EvenOnes",
    )


def dfa_partial_only_01():
    """Partial DFA accepting only strings starting with '01' (missing transitions)."""
    return DFA(
        states={"s0", "s1", "s2"},
        alphabet={"0", "1"},
        transitions={
            "s0": {"0": "s1"},
            "s1": {"1": "s2"},
            "s2": {"0": "s2", "1": "s2"},
        },
        initial_state="s0",
        accepting_states={"s2"},
        name="StartsWith01",
    )


def dfa_empty_language():
    return DFA(
        states={"q0"},
        alphabet={"0", "1"},
        transitions={"q0": {"0": "q0", "1": "q0"}},
        initial_state="q0",
        accepting_states=set(),
        name="EmptyLang",
    )


def nfa_contains_01_with_eps():
    return NFA(
        states={"n0", "n1", "n2", "n3"},
        alphabet={"0", "1"},
        transitions={
            "n0": {"0": {"n0", "n1"}, "1": {"n0"}},
            "n1": {"1": {"n2"}},
            "n2": {EPSILON: {"n3"}},
            "n3": {"0": {"n3"}, "1": {"n3"}},
        },
        initial_state="n0",
        accepting_states={"n3"},
        name="Contains01",
    )


BINARY_STRINGS = all_strings(["0", "1"], max_len=5)


def test_union_nfa_and_product():
    a = dfa_ends_with_0()
    b = dfa_even_ones()
    res_nfa = union(a, b, method="nfa").result_automaton
    res_prod = union(a, b, method="product").result_automaton

    for s in BINARY_STRINGS:
        expected = s.endswith("0") or (s.count("1") % 2 == 0)
        assert res_nfa.accepts(s) == expected, f"NFA union failed on '{s}'"
        assert res_prod.accepts(s) == expected, f"Product union failed on '{s}'"


def test_intersection_complete_and_partial():
    a = dfa_partial_only_01()
    b = dfa_even_ones()
    res = intersection(a, b).result_automaton

    for s in BINARY_STRINGS:
        expected = s.startswith("01") and (s.count("1") % 2 == 0)
        assert res.accepts(s) == expected, f"Intersection failed on '{s}'"

    res_full = intersection(a, b, reachable_only=False).result_automaton
    for s in BINARY_STRINGS:
        assert res_full.accepts(s) == res.accepts(s)


def test_complement_partial_and_nfa():
    partial = dfa_partial_only_01()
    comp_partial = complement(partial).result_automaton
    assert isinstance(comp_partial, DFA)
    assert comp_partial.is_complete()

    for s in BINARY_STRINGS:
        assert comp_partial.accepts(s) == (not s.startswith("01")), f"Failed on '{s}'"

    nfa = nfa_contains_01_with_eps()
    comp_nfa = complement(nfa).result_automaton
    for s in BINARY_STRINGS:
        assert comp_nfa.accepts(s) == ("01" not in s), f"NFA complement failed on '{s}'"


def test_difference_including_different_alphabets():
    a = dfa_ends_with_0()
    b = dfa_even_ones()
    diff = difference(a, b).result_automaton

    for s in BINARY_STRINGS:
        expected = s.endswith("0") and not (s.count("1") % 2 == 0)
        assert diff.accepts(s) == expected, f"Difference failed on '{s}'"

    # Different alphabets: L1 over {0,1} (ends in 0), L2 over {0} (all 0s of length >= 1)
    only_zeros = DFA(
        states={"z0", "z1"},
        alphabet={"0"},
        transitions={"z0": {"0": "z1"}, "z1": {"0": "z1"}},
        initial_state="z0",
        accepting_states={"z1"},
        name="NonEmptyZeros",
    )
    diff_alpha = difference(a, only_zeros).result_automaton
    for s in BINARY_STRINGS:
        in_l1 = s.endswith("0")
        in_l2 = len(s) >= 1 and set(s) <= {"0"}
        assert diff_alpha.accepts(s) == (in_l1 and not in_l2), f"Cross-alpha diff failed on '{s}'"


def test_concatenation():
    # L1 = {0}, L2 = strings ending in 1
    l1 = DFA(
        states={"q0", "q1"},
        alphabet={"0", "1"},
        transitions={"q0": {"0": "q1"}},
        initial_state="q0",
        accepting_states={"q1"},
        name="Single0",
    )
    l2 = DFA(
        states={"q0", "q1"},
        alphabet={"0", "1"},
        transitions={"q0": {"0": "q0", "1": "q1"}, "q1": {"0": "q0", "1": "q1"}},
        initial_state="q0",
        accepting_states={"q1"},
        name="EndsIn1",
    )
    cat = concatenation(l1, l2).result_automaton
    for s in BINARY_STRINGS:
        expected = s.startswith("0") and s.endswith("1") and len(s) >= 2
        assert cat.accepts(s) == expected, f"Concatenation failed on '{s}'"


def test_kleene_star_and_plus():
    # L = {"01"}
    l_01 = DFA(
        states={"q0", "q1", "q2"},
        alphabet={"0", "1"},
        transitions={"q0": {"0": "q1"}, "q1": {"1": "q2"}},
        initial_state="q0",
        accepting_states={"q2"},
        name="Exact01",
    )
    star = kleene_star(l_01).result_automaton
    plus = kleene_plus(l_01).result_automaton

    assert star.accepts("") is True
    assert plus.accepts("") is False

    valid_star = {"", "01", "0101"}
    valid_plus = {"01", "0101"}
    for s in BINARY_STRINGS:
        assert star.accepts(s) == (s in valid_star), f"Star failed on '{s}'"
        assert plus.accepts(s) == (s in valid_plus), f"Plus failed on '{s}'"


def test_kleene_star_and_plus_on_empty_language():
    empty = dfa_empty_language()
    star = kleene_star(empty).result_automaton
    plus = kleene_plus(empty).result_automaton

    assert star.accepts("") is True
    assert star.accepts("0") is False
    assert plus.accepts("") is False
    assert plus.accepts("0") is False


def test_reversal():
    a = dfa_partial_only_01()  # strings starting with 01
    rev = reversal(a).result_automaton
    for s in BINARY_STRINGS:
        # Reversal of "starts with 01" is "ends with 10"
        expected = s.endswith("10")
        assert rev.accepts(s) == expected, f"Reversal failed on '{s}'"

    # Empty language reversal is empty
    empty_rev = reversal(dfa_empty_language()).result_automaton
    for s in ["", "0", "1", "01"]:
        assert empty_rev.accepts(s) is False

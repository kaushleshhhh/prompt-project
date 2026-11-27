"""Unit tests for DFA/NFA step-by-step simulation, validation, and regex compilation."""

from itertools import product
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from automata import (
    DFA,
    EPSILON,
    NFA,
    AutomatonValidationError,
    batch_test,
    regex_to_nfa,
    simulate_automaton,
)


def test_dfa_simulation_trace_and_missing_transition():
    dfa = DFA(
        states={"q0", "q1"},
        alphabet={"0", "1"},
        transitions={"q0": {"0": "q1"}},
        initial_state="q0",
        accepting_states={"q1"},
    )
    ok = simulate_automaton(dfa, "0")
    assert ok.accepted is True
    assert ok.accepting_path == [("q0", "0", "q1")]
    assert len(ok.steps) == 2

    miss = simulate_automaton(dfa, "10")
    assert miss.accepted is False
    assert miss.final_states == ()
    assert "implicit dead state" in miss.steps[1].note


def test_nfa_epsilon_closure_and_path_highlighting():
    nfa = NFA(
        states={"q0", "q1", "q2"},
        alphabet={"a", "b"},
        transitions={
            "q0": {EPSILON: {"q1"}},
            "q1": {"a": {"q1"}, EPSILON: {"q2"}},
            "q2": {"b": {"q2"}},
        },
        initial_state="q0",
        accepting_states={"q2"},
    )
    res_eps = simulate_automaton(nfa, "")
    assert res_eps.accepted is True
    assert set(res_eps.final_states) == {"q0", "q1", "q2"}
    assert res_eps.accepting_path == [("q0", EPSILON, "q1"), ("q1", EPSILON, "q2")]

    res_ab = simulate_automaton(nfa, "aab")
    assert res_ab.accepted is True
    assert res_ab.accepting_path is not None

    res_ba = simulate_automaton(nfa, "ba")
    assert res_ba.accepted is False


def test_invalid_symbol_error_handling():
    dfa = DFA(
        states={"q0"},
        alphabet={"0", "1"},
        transitions={"q0": {"0": "q0", "1": "q0"}},
        initial_state="q0",
        accepting_states={"q0"},
    )
    res = simulate_automaton(dfa, "02")
    assert res.error is not None
    assert res.status_label == "INVALID INPUT"

    with pytest.raises(AutomatonValidationError):
        dfa.accepts("02")


def test_validation_rejects_bad_definitions():
    with pytest.raises(AutomatonValidationError):
        DFA(
            states={"q0"},
            alphabet={"0"},
            transitions={},
            initial_state="missing",
            accepting_states=set(),
        )
    with pytest.raises(AutomatonValidationError):
        DFA(
            states={"q0"},
            alphabet={EPSILON, "0"},
            transitions={},
            initial_state="q0",
            accepting_states=set(),
        )
    with pytest.raises(AutomatonValidationError):
        NFA(
            states={"q0"},
            alphabet={"0"},
            transitions={"q0": {"0": {"bad_target"}}},
            initial_state="q0",
            accepting_states=set(),
        )


def test_regex_to_nfa_matches_python_re():
    patterns = [
        ("(0|1)*01", ["0", "1"]),
        ("a+b?", ["a", "b"]),
        ("(ab|ba)*", ["a", "b"]),
        ("ε|01", ["0", "1"]),
    ]
    for pattern, alpha in patterns:
        nfa = regex_to_nfa(pattern, extra_alphabet=alpha)
        py_pat = pattern.replace("ε", "")
        compiled = re.compile(f"^(?:{py_pat})$")
        test_inputs = [""] + [
            "".join(tup) for l in range(1, 5) for tup in product(alpha, repeat=l)
        ]
        for s in test_inputs:
            assert nfa.accepts(s) == bool(compiled.match(s)), f"{pattern} mismatch on '{s}'"


def test_batch_test_and_serialization():
    dfa = DFA(
        states={"q0", "q1"},
        alphabet={"0", "1"},
        transitions={"q0": {"0": "q1", "1": "q0"}, "q1": {"0": "q1", "1": "q0"}},
        initial_state="q0",
        accepting_states={"q1"},
        name="Ends0",
    )
    rows = batch_test(dfa, ["", "0", "01", "10"])
    assert [r.accepted for r in rows] == [False, True, False, True]
    restored = DFA.from_json(dfa.to_json())
    assert restored.states == dfa.states
    assert restored.transitions == dfa.transitions
    assert "Ends0" not in restored.to_csv()  # CSV contains table rows
    assert "->*,q" not in restored.to_csv()

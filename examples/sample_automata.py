"""Preloaded classic regular language examples (DFAs and NFAs)."""

from __future__ import annotations

from typing import Callable, Dict, List, Union

from automata import DFA, EPSILON, NFA

Automaton = Union[DFA, NFA]


def _ends_in_0() -> DFA:
    return DFA(
        states={"q0", "q1"},
        alphabet={"0", "1"},
        transitions={
            "q0": {"0": "q1", "1": "q0"},
            "q1": {"0": "q1", "1": "q0"},
        },
        initial_state="q0",
        accepting_states={"q1"},
        name="L1: Ends in 0",
        description="Strings over {0, 1} that end with the symbol '0'.",
    )


def _even_ones() -> DFA:
    return DFA(
        states={"p0", "p1"},
        alphabet={"0", "1"},
        transitions={
            "p0": {"0": "p0", "1": "p1"},
            "p1": {"0": "p1", "1": "p0"},
        },
        initial_state="p0",
        accepting_states={"p0"},
        name="L2: Even # of 1s",
        description="Strings over {0, 1} containing an even number of '1's (including ε).",
    )


def _contains_01_nfa() -> NFA:
    return NFA(
        states={"s0", "s1", "s2"},
        alphabet={"0", "1"},
        transitions={
            "s0": {"0": {"s0", "s1"}, "1": {"s0"}},
            "s1": {"1": {"s2"}},
            "s2": {"0": {"s2"}, "1": {"s2"}},
        },
        initial_state="s0",
        accepting_states={"s2"},
        name="Contains '01' (NFA)",
        description="NFA accepting strings over {0, 1} containing '01' as a substring.",
    )


def _even_zeros() -> DFA:
    return DFA(
        states={"z0", "z1"},
        alphabet={"0", "1"},
        transitions={
            "z0": {"0": "z1", "1": "z0"},
            "z1": {"0": "z0", "1": "z1"},
        },
        initial_state="z0",
        accepting_states={"z0"},
        name="Even # of 0s",
        description="Strings over {0, 1} containing an even number of '0's.",
    )


def _at_least_one_1() -> DFA:
    return DFA(
        states={"r0", "r1"},
        alphabet={"0", "1"},
        transitions={
            "r0": {"0": "r0", "1": "r1"},
            "r1": {"0": "r1", "1": "r1"},
        },
        initial_state="r0",
        accepting_states={"r1"},
        name="At least one 1",
        description="Strings over {0, 1} containing at least one '1'.",
    )


def _starts_with_01_partial() -> DFA:
    return DFA(
        states={"a0", "a1", "a2"},
        alphabet={"0", "1"},
        transitions={
            "a0": {"0": "a1"},
            "a1": {"1": "a2"},
            "a2": {"0": "a2", "1": "a2"},
        },
        initial_state="a0",
        accepting_states={"a2"},
        name="Starts with '01' (Partial DFA)",
        description="Partial DFA (missing transitions) accepting strings starting with '01'.",
    )


def _divisible_by_3() -> DFA:
    return DFA(
        states={"rem0", "rem1", "rem2"},
        alphabet={"0", "1"},
        transitions={
            "rem0": {"0": "rem0", "1": "rem1"},
            "rem1": {"0": "rem2", "1": "rem0"},
            "rem2": {"0": "rem1", "1": "rem2"},
        },
        initial_state="rem0",
        accepting_states={"rem0"},
        name="Binary mod 3 == 0",
        description="Binary strings whose numeric value is divisible by 3 (ε treated as 0).",
    )


def _eps_nfa_demo() -> NFA:
    return NFA(
        states={"e0", "e1", "e2", "e3"},
        alphabet={"0", "1"},
        transitions={
            "e0": {EPSILON: {"e1"}, "0": {"e0"}},
            "e1": {"1": {"e2"}},
            "e2": {EPSILON: {"e3"}},
            "e3": {"0": {"e3"}, "1": {"e3"}},
        },
        initial_state="e0",
        accepting_states={"e3"},
        name="0*1(0|1)* (ε-NFA)",
        description="ε-NFA with epsilon transitions demonstrating ε-closure execution.",
    )


PRESET_AUTOMATA: Dict[str, Callable[[], Automaton]] = {
    "L1: Ends in 0 (DFA)": _ends_in_0,
    "L2: Even # of 1s (DFA)": _even_ones,
    "Contains substring 01 (NFA)": _contains_01_nfa,
    "Even # of 0s (DFA)": _even_zeros,
    "At least one 1 (DFA)": _at_least_one_1,
    "Starts with 01 (Partial DFA)": _starts_with_01_partial,
    "Binary divisible by 3 (DFA)": _divisible_by_3,
    "0*1(0|1)* Demo (ε-NFA)": _eps_nfa_demo,
}


def list_preset_names() -> List[str]:
    """Return ordered list of preset automaton names."""
    return list(PRESET_AUTOMATA.keys())


def get_preset_automaton(key: str) -> Automaton:
    """Return a fresh instance of a preset automaton."""
    return PRESET_AUTOMATA[key]()

"""Transition table formatting and display helpers for DFAs and NFAs."""

from __future__ import annotations

from typing import List, Union

import pandas as pd
import streamlit as st

from automata import DFA, EPSILON, NFA

Automaton = Union[DFA, NFA]


def automaton_to_dataframe(automaton: Automaton) -> pd.DataFrame:
    """Convert a DFA or NFA transition function into a clean pandas DataFrame."""
    alpha = automaton.sorted_alphabet()
    cols = alpha + ([EPSILON] if isinstance(automaton, NFA) and automaton.has_epsilon_transitions() else [])

    rows: List[dict] = []
    for state in automaton.sorted_states():
        markers: List[str] = []
        if state == automaton.initial_state:
            markers.append("→")
        if state in automaton.accepting_states:
            markers.append("*")
        role = "".join(markers) if markers else "—"

        row = {"Role": role, "State": state}
        if isinstance(automaton, DFA):
            for sym in cols:
                row[sym] = automaton.transitions.get(state, {}).get(sym, "∅")
        else:
            for sym in cols:
                dsts = sorted(automaton.transitions.get(state, {}).get(sym, set()))
                row[sym] = "{" + ", ".join(dsts) + "}" if dsts else "∅"
        rows.append(row)

    return pd.DataFrame(rows)


def render_transition_table(automaton: Automaton, caption: str | None = None) -> None:
    """Render an automaton's transition table inside Streamlit."""
    df = automaton_to_dataframe(automaton)
    if caption:
        st.caption(caption)
    st.dataframe(df, use_container_width=True, hide_index=True)

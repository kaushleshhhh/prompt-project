"""Reusable dark-navy + electric-blue Streamlit UI components and styling."""

from __future__ import annotations

from typing import Optional, Union

import pandas as pd
import streamlit as st

from automata import DFA, NFA, SimulationResult
from .transition_table import render_transition_table
from .visualizer import automaton_to_dot, render_automaton_diagram

Automaton = Union[DFA, NFA]


def inject_custom_css() -> None:
    """Inject modern dark-navy, electric-blue theme CSS into the Streamlit page."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap');

        :root {
            --bg-navy: #070d1d;
            --card-navy: #0e172e;
            --card-border: rgba(56, 189, 248, 0.22);
            --accent-blue: #38bdf8;
            --accent-indigo: #6366f1;
            --text-primary: #f1f5f9;
            --text-muted: #94a3b8;
        }

        .stApp {
            background: radial-gradient(circle at top right, #0f2147 0%, #070d1d 55%, #050914 100%);
            color: var(--text-primary);
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        }

        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #091126 0%, #060b18 100%);
            border-right: 1px solid rgba(56, 189, 248, 0.18);
        }

        h1, h2, h3, h4 {
            font-family: 'Inter', sans-serif;
            letter-spacing: -0.02em;
            color: #f8fafc;
        }

        code, pre {
            font-family: 'JetBrains Mono', monospace;
        }

        .hero-banner {
            background: linear-gradient(135deg, rgba(14, 30, 64, 0.92) 0%, rgba(17, 46, 92, 0.72) 55%, rgba(30, 58, 138, 0.55) 100%);
            border: 1px solid rgba(56, 189, 248, 0.35);
            border-radius: 16px;
            padding: 1.75rem 2rem;
            margin-bottom: 1.25rem;
            box-shadow: 0 14px 36px rgba(2, 8, 23, 0.55);
        }

        .hero-badge {
            display: inline-block;
            padding: 0.25rem 0.75rem;
            border-radius: 999px;
            background: rgba(56, 189, 248, 0.15);
            border: 1px solid rgba(56, 189, 248, 0.45);
            color: #7dd3fc;
            font-size: 0.76rem;
            font-weight: 600;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            margin-bottom: 0.6rem;
        }

        .glass-card {
            background: linear-gradient(165deg, rgba(15, 25, 49, 0.92), rgba(10, 17, 36, 0.88));
            border: 1px solid rgba(56, 189, 248, 0.22);
            border-radius: 14px;
            padding: 1.15rem 1.3rem;
            margin-bottom: 0.9rem;
            box-shadow: 0 8px 24px rgba(2, 6, 23, 0.45);
        }

        .glass-card h4 {
            margin: 0 0 0.4rem 0;
            color: #7dd3fc;
            font-size: 1.02rem;
        }

        .glass-card p {
            margin: 0;
            color: #cbd5e1;
            font-size: 0.91rem;
            line-height: 1.5;
        }

        .verdict-accept {
            background: linear-gradient(135deg, rgba(6, 78, 59, 0.85), rgba(16, 185, 129, 0.22));
            border: 1px solid #10b981;
            border-radius: 12px;
            padding: 0.95rem 1.2rem;
            color: #d1fae5;
            font-weight: 600;
        }

        .verdict-reject {
            background: linear-gradient(135deg, rgba(76, 5, 25, 0.85), rgba(244, 63, 94, 0.22));
            border: 1px solid #f43f5e;
            border-radius: 12px;
            padding: 0.95rem 1.2rem;
            color: #ffe4e6;
            font-weight: 600;
        }

        .pill-tag {
            display: inline-block;
            padding: 0.18rem 0.58rem;
            margin-right: 0.35rem;
            margin-bottom: 0.25rem;
            border-radius: 8px;
            font-size: 0.78rem;
            font-weight: 600;
            background: rgba(56, 189, 248, 0.14);
            border: 1px solid rgba(56, 189, 248, 0.32);
            color: #bae6fd;
        }

        .stButton > button {
            border-radius: 10px;
            font-weight: 600;
            border: 1px solid rgba(56, 189, 248, 0.35);
            transition: all 0.18s ease;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_automaton_metrics(automaton: Automaton) -> None:
    """Display formal 5-tuple summary metrics for an automaton."""
    is_dfa = isinstance(automaton, DFA)
    kind_label = (
        ("Complete DFA" if automaton.is_complete() else "Partial DFA")
        if is_dfa
        else ("ε-NFA" if automaton.has_epsilon_transitions() else "NFA")
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Model Type", kind_label)
    c2.metric("States |Q|", len(automaton.states))
    c3.metric("Initial q₀", automaton.initial_state)
    c4.metric("Accepting |F|", len(automaton.accepting_states))

    alpha_str = ", ".join(automaton.sorted_alphabet()) or "∅"
    acc_str = ", ".join(sorted(automaton.accepting_states)) or "∅"
    st.markdown(
        f'<span class="pill-tag">Σ = {{{alpha_str}}}</span>'
        f'<span class="pill-tag">F = {{{acc_str}}}</span>',
        unsafe_allow_html=True,
    )


def render_automaton_panel(
    automaton: Automaton,
    title: Optional[str] = None,
    renderer: str = "graphviz",
    show_downloads: bool = True,
    key_prefix: str = "panel",
) -> None:
    """Render a complete card with metrics, diagram, transition table, and export buttons."""
    if title:
        st.subheader(title)
    if automaton.description:
        st.caption(automaton.description)

    render_automaton_metrics(automaton)

    tab_diag, tab_table, tab_dot = st.tabs(["State Diagram", "Transition Table", "DOT / JSON"])
    with tab_diag:
        render_automaton_diagram(automaton, renderer=renderer, key_suffix=key_prefix)
    with tab_table:
        render_transition_table(automaton)
    with tab_dot:
        st.code(automaton_to_dot(automaton), language="dot")

    if show_downloads:
        d1, d2 = st.columns(2)
        safe_name = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in automaton.name).strip("_") or "automaton"
        d1.download_button(
            "Download JSON",
            data=automaton.to_json(),
            file_name=f"{safe_name}.json",
            mime="application/json",
            key=f"{key_prefix}_json_dl",
            use_container_width=True,
        )
        d2.download_button(
            "Download CSV Table",
            data=automaton.to_csv(),
            file_name=f"{safe_name}_transitions.csv",
            mime="text/csv",
            key=f"{key_prefix}_csv_dl",
            use_container_width=True,
        )


def render_simulation_trace(
    automaton: Automaton,
    result: SimulationResult,
    renderer: str = "graphviz",
    key_prefix: str = "sim",
) -> None:
    """Display interactive verdict, step scrubber, highlighted diagram, and trace table."""
    if result.error is not None:
        st.error(f"Input validation error: {result.error}")
        return

    display_str = "ε (empty string)" if result.input_string == "" else f'"{result.input_string}"'
    final_str = "{" + ", ".join(result.final_states) + "}" if result.final_states else "∅ (dead)"

    if result.accepted:
        st.markdown(
            f'<div class="verdict-accept">✅ ACCEPTED — String {display_str} ended in {final_str} '
            f'(intersects F = {{{", ".join(sorted(automaton.accepting_states))}}}).</div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f'<div class="verdict-reject">❌ REJECTED — String {display_str} ended in {final_str} '
            f'(does not reach F = {{{", ".join(sorted(automaton.accepting_states)) or "∅"}}}).</div>',
            unsafe_allow_html=True,
        )

    if result.accepting_path:
        path_txt = "  →  ".join(f"{u} —[{sym}]→ {v}" for (u, sym, v) in result.accepting_path)
        st.info(f"**Accepting Execution Path:** {path_txt}")

    if not result.steps:
        return

    st.markdown("#### Step-by-Step Execution Inspector")
    max_step = len(result.steps) - 1
    if max_step == 0:
        selected_idx = 0
        st.caption("Step 0 (initial configuration / ε-closure)")
    else:
        selected_idx = st.slider(
            "Scrub execution step",
            min_value=0,
            max_value=max_step,
            value=max_step,
            key=f"{key_prefix}_step_slider",
        )

    current_step = result.steps[selected_idx]
    is_final_step = selected_idx == max_step
    highlight_verdict = result.accepted if is_final_step else None

    st.info(f"**Step {current_step.step_index}:** {current_step.note}")

    col_diag, col_tbl = st.columns([1.35, 1.0])
    with col_diag:
        render_automaton_diagram(
            automaton,
            active_states=current_step.to_states,
            active_edges=current_step.active_edges,
            accepting_highlight=highlight_verdict,
            renderer=renderer,
            key_suffix=f"{key_prefix}_step_{selected_idx}",
        )
    with col_tbl:
        rows = []
        for s in result.steps:
            rows.append(
                {
                    "Step": s.step_index,
                    "Symbol": "Start / ε" if s.symbol is None else s.symbol,
                    "From": "{" + ", ".join(s.from_states) + "}" if s.from_states else "—",
                    "To": "{" + ", ".join(s.to_states) + "}" if s.to_states else "∅",
                    "Transition Note": s.note,
                }
            )
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

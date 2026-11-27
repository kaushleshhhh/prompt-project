"""Graphviz DOT generator and Matplotlib fallback diagram renderer for DFAs/NFAs."""

from __future__ import annotations

import math
from typing import Dict, Iterable, List, Optional, Set, Tuple, Union

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
import streamlit as st

from automata import DFA, EPSILON, NFA

try:
    import graphviz  # type: ignore

    HAS_GRAPHVIZ_PKG = True
except ImportError:
    graphviz = None
    HAS_GRAPHVIZ_PKG = False

Automaton = Union[DFA, NFA]


def _escape_dot(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def _collect_grouped_edges(automaton: Automaton) -> Dict[Tuple[str, str], List[str]]:
    """Group parallel edges (src, dst) -> sorted list of labels."""
    grouped: Dict[Tuple[str, str], List[str]] = {}
    if isinstance(automaton, DFA):
        for src in automaton.sorted_states():
            for sym, dst in sorted(automaton.transitions.get(src, {}).items()):
                grouped.setdefault((src, dst), []).append(sym)
    else:
        for src in automaton.sorted_states():
            for sym, dsts in sorted(automaton.transitions.get(src, {}).items()):
                for dst in sorted(dsts):
                    grouped.setdefault((src, dst), []).append(sym)
    return grouped


def automaton_to_dot(
    automaton: Automaton,
    active_states: Optional[Iterable[str]] = None,
    active_edges: Optional[Iterable[Tuple[str, str, str]]] = None,
    accepting_highlight: Optional[bool] = None,
    rankdir: str = "LR",
) -> str:
    """Build a styled Graphviz DOT graph for any DFA or NFA.

    - Invisible start node points to the initial state.
    - Accepting states use `doublecircle`.
    - Parallel transitions between the same pair of states are merged cleanly.
    - Epsilon transitions are rendered in dashed violet/cyan for instant clarity.
    """
    active_set = set(active_states or ())
    active_edge_set = set(active_edges or ())
    active_pairs = {(u, v) for (u, _sym, v) in active_edge_set}

    lines: List[str] = [
        "digraph Automaton {",
        f'  rankdir={rankdir};',
        '  bgcolor="transparent";',
        '  pad="0.2";',
        '  nodesep="0.55";',
        '  ranksep="0.7";',
        '  node [fontname="Inter, Segoe UI, sans-serif", fontsize=12, fontcolor="#e2e8f0", style="filled", color="#38bdf8", fillcolor="#13223e", penwidth=1.8];',
        '  edge [fontname="Inter, Segoe UI, sans-serif", fontsize=11, fontcolor="#bae6fd", color="#60a5fa", penwidth=1.6, arrowsize=0.8];',
        '  __start__ [shape=point, width=0.01, height=0.01, label="", style=invis];',
    ]

    for state in automaton.sorted_states():
        is_accepting = state in automaton.accepting_states
        is_active = state in active_set
        shape = "doublecircle" if is_accepting else "circle"

        if is_active and accepting_highlight is True:
            fill = "#064e3b"
            border = "#10b981"
            pen = "2.8"
        elif is_active and accepting_highlight is False:
            fill = "#4c0519"
            border = "#f43f5e"
            pen = "2.8"
        elif is_active:
            fill = "#451a03"
            border = "#f59e0b"
            pen = "2.8"
        elif is_accepting:
            fill = "#0f2942"
            border = "#38bdf8"
            pen = "2.0"
        else:
            fill = "#13223e"
            border = "#3b82f6"
            pen = "1.7"

        lines.append(
            f'  "{_escape_dot(state)}" [shape={shape}, fillcolor="{fill}", color="{border}", penwidth={pen}];'
        )

    # Initial state incoming arrow from invisible start node
    lines.append(
        f'  __start__ -> "{_escape_dot(automaton.initial_state)}" '
        f'[color="#38bdf8", penwidth=2.2, arrowhead=vee];'
    )

    grouped = _collect_grouped_edges(automaton)
    for (src, dst), labels in grouped.items():
        # Order epsilon first if present, then sorted symbols
        unique_labels = sorted(set(labels), key=lambda s: (0 if s == EPSILON else 1, s))
        label_str = ", ".join(unique_labels)
        has_eps = EPSILON in unique_labels
        is_edge_active = (src, dst) in active_pairs or any(
            (src, lbl, dst) in active_edge_set for lbl in unique_labels
        )

        if is_edge_active:
            color = "#10b981" if accepting_highlight is True else "#f59e0b"
            penwidth = "2.7"
            fontcolor = "#fde68a" if accepting_highlight is not True else "#6ee7b7"
        elif has_eps and len(unique_labels) == 1:
            color = "#c084fc"
            penwidth = "1.7"
            fontcolor = "#e9d5ff"
        else:
            color = "#60a5fa"
            penwidth = "1.6"
            fontcolor = "#bae6fd"

        style_attr = ', style="dashed"' if (has_eps and len(unique_labels) == 1) else ""
        lines.append(
            f'  "{_escape_dot(src)}" -> "{_escape_dot(dst)}" '
            f'[label=" {_escape_dot(label_str)} ", color="{color}", fontcolor="{fontcolor}", penwidth={penwidth}{style_attr}];'
        )

    lines.append("}")
    return "\n".join(lines)


def _render_matplotlib_fallback(
    automaton: Automaton,
    active_states: Optional[Iterable[str]] = None,
    active_edges: Optional[Iterable[Tuple[str, str, str]]] = None,
) -> plt.Figure:
    """Graceful pure-Python Matplotlib fallback diagram if Graphviz rendering is unavailable."""
    states = automaton.sorted_states()
    n = len(states)
    active_set = set(active_states or ())
    active_pairs = {(u, v) for (u, _s, v) in (active_edges or ())}

    fig, ax = plt.subplots(figsize=(7.5, 4.2), facecolor="#0b132b")
    ax.set_facecolor("#0b132b")

    positions: Dict[str, Tuple[float, float]] = {}
    if n == 1:
        positions[states[0]] = (0.0, 0.0)
    else:
        radius = 1.8
        for idx, state in enumerate(states):
            angle = math.pi - (2 * math.pi * idx / n)
            positions[state] = (radius * math.cos(angle), radius * math.sin(angle))

    # Draw edges
    grouped = _collect_grouped_edges(automaton)
    for (src, dst), labels in grouped.items():
        x1, y1 = positions[src]
        x2, y2 = positions[dst]
        label_str = ", ".join(sorted(set(labels)))
        is_act = (src, dst) in active_pairs
        color = "#f59e0b" if is_act else ("#c084fc" if labels == [EPSILON] else "#60a5fa")

        if src == dst:
            # Self-loop above node
            loop = FancyArrowPatch(
                (x1 - 0.12, y1 + 0.24),
                (x1 + 0.12, y1 + 0.24),
                connectionstyle="arc3,rad=-1.8",
                arrowstyle="-|>",
                mutation_scale=13,
                linewidth=1.8,
                color=color,
            )
            ax.add_patch(loop)
            ax.text(x1, y1 + 0.56, label_str, color="#e2e8f0", fontsize=9, ha="center")
        else:
            rad = 0.22 if (dst, src) in grouped else 0.08
            arrow = FancyArrowPatch(
                (x1, y1),
                (x2, y2),
                connectionstyle=f"arc3,rad={rad}",
                arrowstyle="-|>",
                mutation_scale=14,
                shrinkA=22,
                shrinkB=22,
                linewidth=2.0 if is_act else 1.5,
                linestyle="--" if labels == [EPSILON] else "-",
                color=color,
            )
            ax.add_patch(arrow)
            mx = (x1 + x2) / 2 - rad * (y2 - y1) * 0.45
            my = (y1 + y2) / 2 + rad * (x2 - x1) * 0.45
            ax.text(
                mx,
                my,
                label_str,
                color="#bae6fd",
                fontsize=9,
                ha="center",
                va="center",
                bbox=dict(boxstyle="round,pad=0.18", fc="#0f172a", ec="none", alpha=0.85),
            )

    # Initial state arrow
    ix, iy = positions[automaton.initial_state]
    ax.annotate(
        "",
        xy=(ix - 0.26, iy),
        xytext=(ix - 0.72, iy),
        arrowprops=dict(arrowstyle="-|>", color="#38bdf8", lw=2.2),
    )

    # Draw state nodes
    for state in states:
        x, y = positions[state]
        is_acc = state in automaton.accepting_states
        is_act = state in active_set
        fc = "#451a03" if is_act else "#13223e"
        ec = "#f59e0b" if is_act else "#38bdf8"
        circ = plt.Circle((x, y), 0.27, facecolor=fc, edgecolor=ec, linewidth=2.2, zorder=4)
        ax.add_patch(circ)
        if is_acc:
            inner = plt.Circle((x, y), 0.21, facecolor="none", edgecolor=ec, linewidth=1.4, zorder=5)
            ax.add_patch(inner)
        ax.text(x, y, state, color="#f8fafc", fontsize=9.5, fontweight="bold", ha="center", va="center", zorder=6)

    ax.set_xlim(-2.7, 2.7)
    ax.set_ylim(-2.5, 2.5)
    ax.set_aspect("equal")
    ax.axis("off")
    plt.tight_layout()
    return fig


def render_automaton_diagram(
    automaton: Automaton,
    active_states: Optional[Iterable[str]] = None,
    active_edges: Optional[Iterable[Tuple[str, str, str]]] = None,
    accepting_highlight: Optional[bool] = None,
    renderer: str = "graphviz",
    key_suffix: str = "",
) -> None:
    """Render an automaton state diagram using Graphviz with a graceful Matplotlib fallback."""
    if renderer == "matplotlib":
        fig = _render_matplotlib_fallback(automaton, active_states, active_edges)
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)
        return

    dot_source = automaton_to_dot(
        automaton,
        active_states=active_states,
        active_edges=active_edges,
        accepting_highlight=accepting_highlight,
    )
    try:
        if HAS_GRAPHVIZ_PKG and graphviz is not None:
            graph = graphviz.Source(dot_source)
            st.graphviz_chart(graph, use_container_width=True)
        else:
            st.graphviz_chart(dot_source, use_container_width=True)
    except Exception:
        fig = _render_matplotlib_fallback(automaton, active_states, active_edges)
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

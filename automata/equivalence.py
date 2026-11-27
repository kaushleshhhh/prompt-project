"""DFA equivalence checking using product construction and reachability."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple, Union

from .conversion import ensure_complete_dfa
from .dfa import DFA
from .nfa import NFA

Automaton = Union[DFA, NFA]


@dataclass
class EquivalenceResult:
    """Result of checking whether L(A) == L(B)."""

    equivalent: bool
    counterexample: Optional[str]
    counterexample_tokens: List[str] = field(default_factory=list)
    witness_accepts_a: Optional[bool] = None
    witness_accepts_b: Optional[bool] = None
    visited_pairs: List[Tuple[str, str]] = field(default_factory=list)
    distinguishable_pair: Optional[Tuple[str, str]] = None
    steps_log: List[str] = field(default_factory=list)
    summary: str = ""


def check_equivalence(auto_a: Automaton, auto_b: Automaton) -> EquivalenceResult:
    """Check whether L(A) == L(B) using product-automaton BFS for distinguishable states.

    Both automata are converted to complete DFAs over Σ = Σ_A ∪ Σ_B. We then explore
    reachable state pairs (q1, q2) from (q0_A, q0_B). If any reachable pair satisfies
    (q1 ∈ F_A) != (q2 ∈ F_B), the shortest BFS path to that pair is a counterexample.
    """
    combined_alphabet = sorted(auto_a.alphabet | auto_b.alphabet)
    dfa_a = ensure_complete_dfa(auto_a, target_alphabet=combined_alphabet)
    dfa_b = ensure_complete_dfa(auto_b, target_alphabet=combined_alphabet)

    start_pair = (dfa_a.initial_state, dfa_b.initial_state)
    parent: Dict[Tuple[str, str], Optional[Tuple[Tuple[str, str], str]]] = {start_pair: None}
    queue: deque[Tuple[str, str]] = deque([start_pair])
    visited_order: List[Tuple[str, str]] = []

    steps_log: List[str] = [
        f"Unified alphabet Σ = {{{', '.join(combined_alphabet)}}}.",
        f"Converted '{auto_a.name}' ({len(dfa_a.states)} states) and '{auto_b.name}' "
        f"({len(dfa_b.states)} states) to complete DFAs.",
        f"Starting product BFS from initial pair {start_pair}.",
    ]

    while queue:
        q1, q2 = queue.popleft()
        visited_order.append((q1, q2))

        in_fa = q1 in dfa_a.accepting_states
        in_fb = q2 in dfa_b.accepting_states
        if in_fa != in_fb:
            # Reconstruct shortest distinguishing string
            tokens: List[str] = []
            curr: Optional[Tuple[str, str]] = (q1, q2)
            while curr is not None and parent[curr] is not None:
                prev_pair, sym = parent[curr]  # type: ignore[misc]
                tokens.append(sym)
                curr = prev_pair
            tokens.reverse()

            sep = " " if any(len(s) > 1 for s in combined_alphabet) else ""
            counterexample = sep.join(tokens)
            display_cex = counterexample if counterexample else "ε (empty string)"
            steps_log.append(
                f"Found distinguishable reachable pair ({q1}, {q2}): "
                f"{auto_a.name} {'accepts' if in_fa else 'rejects'}, "
                f"{auto_b.name} {'accepts' if in_fb else 'rejects'} "
                f"on input '{display_cex}'."
            )
            return EquivalenceResult(
                equivalent=False,
                counterexample=counterexample,
                counterexample_tokens=tokens,
                witness_accepts_a=in_fa,
                witness_accepts_b=in_fb,
                visited_pairs=visited_order,
                distinguishable_pair=(q1, q2),
                steps_log=steps_log,
                summary=(
                    f"NOT EQUIVALENT — shortest counterexample: {display_cex} "
                    f"(accepted by {auto_a.name if in_fa else auto_b.name}, "
                    f"rejected by {auto_b.name if in_fa else auto_a.name})."
                ),
            )

        for sym in combined_alphabet:
            nxt_pair = (dfa_a.transitions[q1][sym], dfa_b.transitions[q2][sym])
            if nxt_pair not in parent:
                parent[nxt_pair] = ((q1, q2), sym)
                queue.append(nxt_pair)

    steps_log.append(
        f"Explored all {len(visited_order)} reachable product state(s); "
        "every reachable pair agrees on acceptance."
    )
    return EquivalenceResult(
        equivalent=True,
        counterexample=None,
        counterexample_tokens=[],
        visited_pairs=visited_order,
        distinguishable_pair=None,
        steps_log=steps_log,
        summary=(
            f"EQUIVALENT — L({auto_a.name}) = L({auto_b.name}) "
            f"(verified across {len(visited_order)} reachable product states)."
        ),
    )

"""Conversions between DFA and NFA (subset construction and DFA completion)."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Dict, FrozenSet, Iterable, List, Optional, Set, Tuple, Union

from .dfa import DFA
from .models import unique_state_name
from .nfa import NFA

Automaton = Union[DFA, NFA]


@dataclass
class SubsetConstructionResult:
    """Result of NFA-to-DFA subset construction with step-by-step trace."""

    dfa: DFA
    subset_to_name: Dict[FrozenSet[str], str]
    name_to_subset: Dict[str, FrozenSet[str]]
    steps_log: List[str] = field(default_factory=list)


def dfa_to_nfa(dfa: DFA) -> NFA:
    """Convert a DFA into an equivalent NFA without epsilon transitions."""
    nfa_transitions: Dict[str, Dict[str, Set[str]]] = {}
    for q in dfa.states:
        nfa_transitions[q] = {}
        for sym, dst in dfa.transitions.get(q, {}).items():
            nfa_transitions[q][sym] = {dst}

    return NFA(
        states=set(dfa.states),
        alphabet=set(dfa.alphabet),
        transitions=nfa_transitions,
        initial_state=dfa.initial_state,
        accepting_states=set(dfa.accepting_states),
        name=f"{dfa.name} (NFA)",
        description=dfa.description,
    )


def ensure_nfa(automaton: Automaton) -> NFA:
    """Return an NFA equivalent to `automaton` (copying if already an NFA)."""
    if isinstance(automaton, NFA):
        return automaton.copy()
    return dfa_to_nfa(automaton)


def _format_subset_name(subset: FrozenSet[str], existing: Set[str]) -> str:
    """Generate a readable, collision-free DFA state name for an NFA state subset."""
    if not subset:
        return unique_state_name("∅", existing)
    base = "{" + ",".join(sorted(subset)) + "}"
    return unique_state_name(base, existing)


def nfa_to_dfa(nfa: NFA, keep_dead_state: bool = True) -> SubsetConstructionResult:
    """Convert an NFA (including ε-NFA) to an equivalent DFA via subset construction."""
    alphabet = nfa.sorted_alphabet()
    start_subset = frozenset(nfa.epsilon_closure({nfa.initial_state}))

    used_names: Set[str] = set()
    subset_to_name: Dict[FrozenSet[str], str] = {}
    name_to_subset: Dict[str, FrozenSet[str]] = {}
    dfa_transitions: Dict[str, Dict[str, str]] = {}
    steps_log: List[str] = []

    def get_or_create_name(subset: FrozenSet[str]) -> Tuple[str, bool]:
        if subset in subset_to_name:
            return subset_to_name[subset], False
        name = _format_subset_name(subset, used_names)
        used_names.add(name)
        subset_to_name[subset] = name
        name_to_subset[name] = subset
        dfa_transitions[name] = {}
        return name, True

    start_name, _ = get_or_create_name(start_subset)
    steps_log.append(
        f"Start state: ε-closure({{{nfa.initial_state}}}) = {start_name}"
    )

    queue: deque[FrozenSet[str]] = deque([start_subset])
    visited: Set[FrozenSet[str]] = {start_subset}

    while queue:
        curr_subset = queue.popleft()
        curr_name = subset_to_name[curr_subset]

        for sym in alphabet:
            moved = nfa.move(curr_subset, sym)
            next_subset = frozenset(nfa.epsilon_closure(moved))

            if not next_subset and not keep_dead_state:
                steps_log.append(
                    f"δ_D({curr_name}, {sym}) = ∅ (omitted in partial DFA)"
                )
                continue

            next_name, is_new = get_or_create_name(next_subset)
            dfa_transitions[curr_name][sym] = next_name
            steps_log.append(
                f"δ_D({curr_name}, {sym}) = ε-closure(move({curr_name}, {sym})) = {next_name}"
                + (" [new state]" if is_new else "")
            )

            if next_subset not in visited:
                visited.add(next_subset)
                queue.append(next_subset)

    accepting_states = {
        name
        for name, subset in name_to_subset.items()
        if subset & nfa.accepting_states
    }

    dfa = DFA(
        states=set(name_to_subset.keys()),
        alphabet=set(alphabet),
        transitions=dfa_transitions,
        initial_state=start_name,
        accepting_states=accepting_states,
        name=f"DFA({nfa.name})",
        description=f"Subset construction of {nfa.name}",
    )

    return SubsetConstructionResult(
        dfa=dfa,
        subset_to_name=subset_to_name,
        name_to_subset=name_to_subset,
        steps_log=steps_log,
    )


def ensure_complete_dfa(
    automaton: Automaton,
    target_alphabet: Optional[Iterable[str]] = None,
    dead_state_base: str = "DEAD",
) -> DFA:
    """Convert any DFA or NFA to a complete DFA over `target_alphabet`."""
    if isinstance(automaton, NFA):
        dfa = nfa_to_dfa(automaton, keep_dead_state=True).dfa
    else:
        dfa = automaton.copy()

    return dfa.complete(target_alphabet=target_alphabet, dead_state_base=dead_state_base)

"""DFA minimization using partition refinement (Moore / Hopcroft equivalence classes)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Set, Tuple, Union

from .conversion import ensure_complete_dfa
from .dfa import DFA
from .models import unique_state_name
from .nfa import NFA

Automaton = Union[DFA, NFA]


@dataclass
class MinimizationResult:
    """Result of DFA minimization including equivalence classes and partition history."""

    original_dfa: DFA
    minimized_dfa: DFA
    equivalence_classes: List[List[str]]
    state_mapping: Dict[str, str]
    partition_history: List[List[List[str]]] = field(default_factory=list)
    steps_log: List[str] = field(default_factory=list)


def _name_equivalence_class(block: List[str], existing: Set[str], index: int) -> str:
    """Choose a clean, collision-free name for a minimized equivalence class."""
    if len(block) == 1 and "{" not in block[0]:
        candidate = block[0]
    elif all("{" not in s for s in block) and sum(len(s) for s in block) <= 18:
        candidate = "{" + ",".join(block) + "}"
    else:
        candidate = f"M{index}"
    return unique_state_name(candidate, existing)


def minimize_dfa(automaton: Automaton) -> MinimizationResult:
    """Minimize a DFA (or NFA converted to complete DFA) via partition refinement."""
    complete_dfa = ensure_complete_dfa(automaton)
    reachable_dfa = complete_dfa.remove_unreachable()
    # Ensure completeness after removing unreachable states (completeness is invariant,
    # but calling complete() guards against any unusual input)
    working = reachable_dfa.complete()

    steps_log: List[str] = [
        f"Prepared complete reachable DFA with {len(working.states)} state(s): {working.sorted_states()}."
    ]

    acc = sorted(working.accepting_states)
    non_acc = sorted(working.states - working.accepting_states)

    partition: List[List[str]] = []
    if acc:
        partition.append(acc)
    if non_acc:
        partition.append(non_acc)

    partition_history: List[List[List[str]]] = [[list(b) for b in partition]]
    steps_log.append(f"Initial 0-equivalence partition P0 (F vs Q\\F): {partition}")

    alphabet = working.sorted_alphabet()
    iteration = 1

    while True:
        state_to_block: Dict[str, int] = {}
        for idx, block in enumerate(partition):
            for state in block:
                state_to_block[state] = idx

        new_partition: List[List[str]] = []
        changed = False

        for block in partition:
            if len(block) <= 1:
                new_partition.append(list(block))
                continue

            buckets: Dict[Tuple[int, ...], List[str]] = {}
            for state in block:
                sig = tuple(state_to_block[working.transitions[state][sym]] for sym in alphabet)
                buckets.setdefault(sig, []).append(state)

            if len(buckets) > 1:
                changed = True
            for group in buckets.values():
                new_partition.append(sorted(group))

        # Keep deterministic ordering with initial state's block first
        new_partition.sort(key=lambda blk: (0 if working.initial_state in blk else 1, blk[0]))
        if not changed:
            steps_log.append(
                f"Partition stabilized at P{iteration - 1}; no further splits possible."
            )
            break

        partition = new_partition
        partition_history.append([list(b) for b in partition])
        steps_log.append(f"Refined partition P{iteration}: {partition}")
        iteration += 1

    # Construct minimized DFA from final equivalence classes
    used_names: Set[str] = set()
    block_names: List[str] = []
    state_mapping: Dict[str, str] = {}

    for idx, block in enumerate(partition):
        name = _name_equivalence_class(block, used_names, idx)
        used_names.add(name)
        block_names.append(name)
        for state in block:
            state_mapping[state] = name

    min_transitions: Dict[str, Dict[str, str]] = {}
    min_accepting: Set[str] = set()
    for idx, block in enumerate(partition):
        rep = block[0]
        src_name = block_names[idx]
        min_transitions[src_name] = {}
        for sym in alphabet:
            dst_rep = working.transitions[rep][sym]
            min_transitions[src_name][sym] = state_mapping[dst_rep]
        if rep in working.accepting_states:
            min_accepting.add(src_name)

    min_dfa = DFA(
        states=set(block_names),
        alphabet=set(alphabet),
        transitions=min_transitions,
        initial_state=state_mapping[working.initial_state],
        accepting_states=min_accepting,
        name=f"Min({automaton.name})",
        description=f"Minimized DFA of {automaton.name} ({len(block_names)} states)",
    )

    steps_log.append(
        f"Constructed minimal DFA with {len(min_dfa.states)} state(s) "
        f"(reduced from {len(complete_dfa.states)})."
    )

    return MinimizationResult(
        original_dfa=working,
        minimized_dfa=min_dfa,
        equivalence_classes=partition,
        state_mapping=state_mapping,
        partition_history=partition_history,
        steps_log=steps_log,
    )

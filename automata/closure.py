"""Regular language closure operations on DFAs and NFAs.

Implements all 8 fundamental closure constructions:
1. Union (L1 ∪ L2) — ε-NFA or product DFA
2. Intersection (L1 ∩ L2) — product DFA
3. Complement (L1') — complete DFA accepting-state inversion
4. Difference (L1 - L2) — L1 ∩ L2' via complete product DFA
5. Concatenation (L1 · L2) — ε-NFA linking F1 to q0_2
6. Kleene Star (L*) — ε-NFA with new initial+accepting state and ε-loops
7. Kleene Plus (L+) — ε-NFA requiring at least one pass through L
8. Reversal (L^R) — reversed transitions with new start -> F and accepting {q0}
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple, Union

from .conversion import ensure_complete_dfa, ensure_nfa
from .dfa import DFA
from .models import EPSILON, unique_state_name
from .nfa import NFA

Automaton = Union[DFA, NFA]


@dataclass
class ClosureResult:
    """Structured result returned by every closure operation."""

    operation: str
    result_automaton: Automaton
    operand_a: Automaton
    operand_b: Optional[Automaton] = None
    steps_log: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


def _rename_nfa_disjoint(
    nfa: NFA,
    prefix: str,
    reserved: Set[str],
) -> Tuple[NFA, Dict[str, str]]:
    """Create a copy of `nfa` whose state names are disjoint from `reserved`."""
    mapping: Dict[str, str] = {}
    used = set(reserved)
    for q in nfa.sorted_states():
        new_name = unique_state_name(f"{prefix}_{q}", used)
        mapping[q] = new_name
        used.add(new_name)

    new_transitions: Dict[str, Dict[str, Set[str]]] = {}
    for src, sym_map in nfa.transitions.items():
        new_src = mapping[src]
        new_transitions[new_src] = {}
        for sym, dsts in sym_map.items():
            new_transitions[new_src][sym] = {mapping[d] for d in dsts}

    renamed = NFA(
        states=set(mapping.values()),
        alphabet=set(nfa.alphabet),
        transitions=new_transitions,
        initial_state=mapping[nfa.initial_state],
        accepting_states={mapping[f] for f in nfa.accepting_states},
        name=nfa.name,
        description=nfa.description,
    )
    return renamed, mapping


def _product_dfa(
    dfa_a: DFA,
    dfa_b: DFA,
    mode: str,
    op_name: str,
    reachable_only: bool = True,
) -> Tuple[DFA, Dict[Tuple[str, str], str], List[str]]:
    """Construct a product DFA from two complete DFAs over identical alphabets.

    mode:
      - 'intersection': (q1, q2) ∈ F iff q1 ∈ F1 and q2 ∈ F2
      - 'union':        (q1, q2) ∈ F iff q1 ∈ F1 or  q2 ∈ F2
      - 'difference':   (q1, q2) ∈ F iff q1 ∈ F1 and q2 ∉ F2
    """
    alphabet = sorted(dfa_a.alphabet | dfa_b.alphabet)
    a_comp = dfa_a.complete(target_alphabet=alphabet)
    b_comp = dfa_b.complete(target_alphabet=alphabet)

    used_names: Set[str] = set()
    pair_to_name: Dict[Tuple[str, str], str] = {}

    def get_pair_name(p: Tuple[str, str]) -> str:
        if p not in pair_to_name:
            name = unique_state_name(f"({p[0]},{p[1]})", used_names)
            used_names.add(name)
            pair_to_name[p] = name
        return pair_to_name[p]

    start_pair = (a_comp.initial_state, b_comp.initial_state)
    start_name = get_pair_name(start_pair)
    transitions: Dict[str, Dict[str, str]] = {}
    steps_log: List[str] = [
        f"Aligned alphabet Σ = {{{', '.join(alphabet)}}}.",
        f"Start product state: {start_name}.",
    ]

    if reachable_only:
        queue: deque[Tuple[str, str]] = deque([start_pair])
        visited: Set[Tuple[str, str]] = {start_pair}
        pairs_order: List[Tuple[str, str]] = []
        while queue:
            q1, q2 = queue.popleft()
            pairs_order.append((q1, q2))
            src_name = get_pair_name((q1, q2))
            transitions[src_name] = {}
            for sym in alphabet:
                nxt_pair = (a_comp.transitions[q1][sym], b_comp.transitions[q2][sym])
                dst_name = get_pair_name(nxt_pair)
                transitions[src_name][sym] = dst_name
                if nxt_pair not in visited:
                    visited.add(nxt_pair)
                    queue.append(nxt_pair)
        steps_log.append(
            f"Generated {len(pairs_order)} reachable product state(s) from {start_name}."
        )
    else:
        pairs_order = []
        for q1 in a_comp.sorted_states():
            for q2 in b_comp.sorted_states():
                pairs_order.append((q1, q2))
                src_name = get_pair_name((q1, q2))
                transitions[src_name] = {}
                for sym in alphabet:
                    nxt_pair = (a_comp.transitions[q1][sym], b_comp.transitions[q2][sym])
                    transitions[src_name][sym] = get_pair_name(nxt_pair)
        steps_log.append(
            f"Generated full Cartesian product of {len(pairs_order)} state(s) "
            f"(|Q1|×|Q2| = {len(a_comp.states)}×{len(b_comp.states)})."
        )

    accepting: Set[str] = set()
    for q1, q2 in pairs_order:
        in_a = q1 in a_comp.accepting_states
        in_b = q2 in b_comp.accepting_states
        if mode == "intersection":
            is_acc = in_a and in_b
        elif mode == "union":
            is_acc = in_a or in_b
        elif mode == "difference":
            is_acc = in_a and not in_b
        else:
            raise ValueError(f"Unknown product mode: {mode}")
        if is_acc:
            accepting.add(pair_to_name[(q1, q2)])

    steps_log.append(
        f"Accepting states ({len(accepting)}): {{{', '.join(sorted(accepting)) or '∅'}}}."
    )

    product = DFA(
        states=set(pair_to_name.values()),
        alphabet=set(alphabet),
        transitions=transitions,
        initial_state=start_name,
        accepting_states=accepting,
        name=op_name,
        description=f"Product DFA ({mode}) of {dfa_a.name} and {dfa_b.name}",
    )
    return product, pair_to_name, steps_log


# ---------------------------------------------------------------------------
# 1. UNION (L1 ∪ L2)
# ---------------------------------------------------------------------------

def union(
    auto_a: Automaton,
    auto_b: Automaton,
    method: str = "nfa",
    reachable_only: bool = True,
) -> ClosureResult:
    """Construct an automaton accepting L(A) ∪ L(B).

    method='nfa' builds an ε-NFA with a fresh initial state branching via ε to q0_A and q0_B.
    method='product' builds a complete product DFA accepting when q1 ∈ F1 or q2 ∈ F2.
    """
    if method == "product":
        alphabet = auto_a.alphabet | auto_b.alphabet
        dfa_a = ensure_complete_dfa(auto_a, target_alphabet=alphabet)
        dfa_b = ensure_complete_dfa(auto_b, target_alphabet=alphabet)
        product, pair_map, steps = _product_dfa(
            dfa_a,
            dfa_b,
            mode="union",
            op_name=f"{auto_a.name} ∪ {auto_b.name}",
            reachable_only=reachable_only,
        )
        return ClosureResult(
            operation="Union (L1 ∪ L2)",
            result_automaton=product,
            operand_a=auto_a,
            operand_b=auto_b,
            steps_log=steps,
            metadata={"method": "product", "pair_map": {str(k): v for k, v in pair_map.items()}},
        )

    # Default: ε-NFA construction
    nfa_a = ensure_nfa(auto_a)
    nfa_b = ensure_nfa(auto_b)
    renamed_a, map_a = _rename_nfa_disjoint(nfa_a, "A", {"q_start"})
    renamed_b, map_b = _rename_nfa_disjoint(
        nfa_b, "B", {"q_start"} | renamed_a.states
    )
    start_state = unique_state_name("q_start", renamed_a.states | renamed_b.states)

    transitions: Dict[str, Dict[str, Set[str]]] = {start_state: {EPSILON: {renamed_a.initial_state, renamed_b.initial_state}}}
    for src, sym_map in renamed_a.transitions.items():
        transitions[src] = {sym: set(dsts) for sym, dsts in sym_map.items()}
    for src, sym_map in renamed_b.transitions.items():
        transitions[src] = {sym: set(dsts) for sym, dsts in sym_map.items()}

    all_states = {start_state} | renamed_a.states | renamed_b.states
    accepting = renamed_a.accepting_states | renamed_b.accepting_states
    alphabet = renamed_a.alphabet | renamed_b.alphabet

    result = NFA(
        states=all_states,
        alphabet=alphabet,
        transitions=transitions,
        initial_state=start_state,
        accepting_states=accepting,
        name=f"{auto_a.name} ∪ {auto_b.name}",
        description=f"ε-NFA union of {auto_a.name} and {auto_b.name}",
    )

    steps = [
        f"Disjointly renamed states of A ({len(renamed_a.states)}) and B ({len(renamed_b.states)}).",
        f"Created new initial state '{start_state}'.",
        f"Added ε-transitions: {start_state} —ε→ {renamed_a.initial_state} and {start_state} —ε→ {renamed_b.initial_state}.",
        f"Combined accepting states F = F_A ∪ F_B = {{{', '.join(sorted(accepting)) or '∅'}}}.",
    ]
    return ClosureResult(
        operation="Union (L1 ∪ L2)",
        result_automaton=result,
        operand_a=auto_a,
        operand_b=auto_b,
        steps_log=steps,
        metadata={"method": "nfa", "map_a": map_a, "map_b": map_b, "start_state": start_state},
    )


# ---------------------------------------------------------------------------
# 2. INTERSECTION (L1 ∩ L2)
# ---------------------------------------------------------------------------

def intersection(
    auto_a: Automaton,
    auto_b: Automaton,
    reachable_only: bool = True,
) -> ClosureResult:
    """Construct the product DFA accepting L(A) ∩ L(B)."""
    alphabet = auto_a.alphabet | auto_b.alphabet
    dfa_a = ensure_complete_dfa(auto_a, target_alphabet=alphabet)
    dfa_b = ensure_complete_dfa(auto_b, target_alphabet=alphabet)

    product, pair_map, steps = _product_dfa(
        dfa_a,
        dfa_b,
        mode="intersection",
        op_name=f"{auto_a.name} ∩ {auto_b.name}",
        reachable_only=reachable_only,
    )
    return ClosureResult(
        operation="Intersection (L1 ∩ L2)",
        result_automaton=product,
        operand_a=auto_a,
        operand_b=auto_b,
        steps_log=steps,
        metadata={"pair_map": {str(k): v for k, v in pair_map.items()}},
    )


# ---------------------------------------------------------------------------
# 3. COMPLEMENT (L1')
# ---------------------------------------------------------------------------

def complement(auto_a: Automaton) -> ClosureResult:
    """Construct the complement DFA accepting Σ* \\ L(A).

    Converts NFAs via subset construction and completes partial DFAs with a dead
    state before inverting accepting and non-accepting states.
    """
    steps: List[str] = []
    if isinstance(auto_a, NFA):
        steps.append(
            f"Converted NFA '{auto_a.name}' to a complete DFA using subset construction."
        )
    elif not auto_a.is_complete():
        steps.append(
            f"Completed partial DFA '{auto_a.name}' by adding a non-accepting DEAD state for missing transitions."
        )
    else:
        steps.append(f"'{auto_a.name}' is already a complete DFA.")

    complete_dfa = ensure_complete_dfa(auto_a)
    dead_added = len(complete_dfa.states) > (
        len(auto_a.states) if isinstance(auto_a, DFA) else 0
    )

    new_accepting = complete_dfa.states - complete_dfa.accepting_states
    comp_dfa = DFA(
        states=set(complete_dfa.states),
        alphabet=set(complete_dfa.alphabet),
        transitions={q: dict(m) for q, m in complete_dfa.transitions.items()},
        initial_state=complete_dfa.initial_state,
        accepting_states=new_accepting,
        name=f"({auto_a.name})'",
        description=f"Complement of {auto_a.name} over Σ = {{{', '.join(complete_dfa.sorted_alphabet())}}}",
    )

    steps.append(
        f"Inverted accepting states: F' = Q \\ F = {{{', '.join(sorted(new_accepting)) or '∅'}}}."
    )
    return ClosureResult(
        operation="Complement (L1')",
        result_automaton=comp_dfa,
        operand_a=auto_a,
        operand_b=None,
        steps_log=steps,
        metadata={"completed_before_flip": complete_dfa, "dead_state_added": dead_added},
    )


# ---------------------------------------------------------------------------
# 4. DIFFERENCE (L1 - L2)
# ---------------------------------------------------------------------------

def difference(
    auto_a: Automaton,
    auto_b: Automaton,
    reachable_only: bool = True,
) -> ClosureResult:
    """Construct the product DFA accepting L1 - L2 = L1 ∩ L2'."""
    alphabet = auto_a.alphabet | auto_b.alphabet
    dfa_a = ensure_complete_dfa(auto_a, target_alphabet=alphabet)
    # Crucial: complete B over the combined alphabet BEFORE complementing so symbols
    # outside Σ_B still enter B's dead state (and thus become accepted in L2')!
    dfa_b_complete = ensure_complete_dfa(auto_b, target_alphabet=alphabet)
    dfa_b_comp = complement(dfa_b_complete).result_automaton
    assert isinstance(dfa_b_comp, DFA)

    product, pair_map, steps = _product_dfa(
        dfa_a,
        dfa_b_comp,
        mode="intersection",
        op_name=f"{auto_a.name} - {auto_b.name}",
        reachable_only=reachable_only,
    )
    full_steps = [
        f"Aligned both automata to complete DFAs over Σ = {{{', '.join(sorted(alphabet))}}}.",
        f"Computed complement L2' by flipping accepting states of complete DFA({auto_b.name}).",
        "Took product DFA L1 ∩ L2' where (q1, q2) is accepting iff q1 ∈ F1 and q2 ∉ F2.",
    ] + steps

    return ClosureResult(
        operation="Difference (L1 - L2)",
        result_automaton=product,
        operand_a=auto_a,
        operand_b=auto_b,
        steps_log=full_steps,
        metadata={
            "b_complement": dfa_b_comp,
            "pair_map": {str(k): v for k, v in pair_map.items()},
        },
    )


# ---------------------------------------------------------------------------
# 5. CONCATENATION (L1 · L2)
# ---------------------------------------------------------------------------

def concatenation(auto_a: Automaton, auto_b: Automaton) -> ClosureResult:
    """Build an ε-NFA accepting L1 · L2 by connecting F1 to q0_2 via ε-transitions."""
    nfa_a = ensure_nfa(auto_a)
    nfa_b = ensure_nfa(auto_b)
    renamed_a, map_a = _rename_nfa_disjoint(nfa_a, "A", set())
    renamed_b, map_b = _rename_nfa_disjoint(nfa_b, "B", renamed_a.states)

    transitions: Dict[str, Dict[str, Set[str]]] = {}
    for src, sym_map in renamed_a.transitions.items():
        transitions[src] = {sym: set(dsts) for sym, dsts in sym_map.items()}
    for src, sym_map in renamed_b.transitions.items():
        transitions[src] = {sym: set(dsts) for sym, dsts in sym_map.items()}

    added_edges: List[str] = []
    for f_state in sorted(renamed_a.accepting_states):
        transitions.setdefault(f_state, {}).setdefault(EPSILON, set()).add(
            renamed_b.initial_state
        )
        added_edges.append(f"{f_state} —ε→ {renamed_b.initial_state}")

    result = NFA(
        states=renamed_a.states | renamed_b.states,
        alphabet=renamed_a.alphabet | renamed_b.alphabet,
        transitions=transitions,
        initial_state=renamed_a.initial_state,
        accepting_states=set(renamed_b.accepting_states),
        name=f"{auto_a.name} · {auto_b.name}",
        description=f"Concatenation ε-NFA of {auto_a.name} followed by {auto_b.name}",
    )

    steps = [
        f"Disjointly renamed states of A and B ({len(result.states)} total states).",
        f"Set initial state to A's initial state '{renamed_a.initial_state}'.",
        (
            f"Connected every accepting state of A to B's start state '{renamed_b.initial_state}' via ε: "
            + (", ".join(added_edges) if added_edges else "none (F_A is empty, so L1·L2 = ∅)")
        ),
        f"Set accepting states exclusively to F_B = {{{', '.join(sorted(renamed_b.accepting_states)) or '∅'}}}.",
    ]
    return ClosureResult(
        operation="Concatenation (L1 · L2)",
        result_automaton=result,
        operand_a=auto_a,
        operand_b=auto_b,
        steps_log=steps,
        metadata={"map_a": map_a, "map_b": map_b, "added_epsilon_edges": added_edges},
    )


# ---------------------------------------------------------------------------
# 6. KLEENE STAR (L*)
# ---------------------------------------------------------------------------

def kleene_star(auto_a: Automaton) -> ClosureResult:
    """Build an ε-NFA accepting L(A)* (zero or more repetitions of L(A))."""
    nfa_a = ensure_nfa(auto_a)
    new_start = unique_state_name("q_star", nfa_a.states)

    transitions: Dict[str, Dict[str, Set[str]]] = {
        new_start: {EPSILON: {nfa_a.initial_state}}
    }
    for src, sym_map in nfa_a.transitions.items():
        transitions[src] = {sym: set(dsts) for sym, dsts in sym_map.items()}

    loop_edges: List[str] = []
    for f_state in sorted(nfa_a.accepting_states):
        transitions.setdefault(f_state, {}).setdefault(EPSILON, set()).add(
            nfa_a.initial_state
        )
        loop_edges.append(f"{f_state} —ε→ {nfa_a.initial_state}")

    new_accepting = set(nfa_a.accepting_states) | {new_start}
    result = NFA(
        states=set(nfa_a.states) | {new_start},
        alphabet=set(nfa_a.alphabet),
        transitions=transitions,
        initial_state=new_start,
        accepting_states=new_accepting,
        name=f"({auto_a.name})*",
        description=f"Kleene Star ε-NFA of {auto_a.name}",
    )

    steps = [
        f"Added new initial AND accepting state '{new_start}' so ε (0 repetitions) is accepted immediately.",
        f"Added ε-transition {new_start} —ε→ {nfa_a.initial_state} to enter {auto_a.name}.",
        (
            "Added loop-back ε-transitions from each old accepting state to "
            f"{nfa_a.initial_state}: " + (", ".join(loop_edges) if loop_edges else "none (F_A is empty; L* = {ε})")
        ),
    ]
    return ClosureResult(
        operation="Kleene Star (L*)",
        result_automaton=result,
        operand_a=auto_a,
        operand_b=None,
        steps_log=steps,
        metadata={"new_start": new_start, "loop_edges": loop_edges},
    )


# ---------------------------------------------------------------------------
# 7. KLEENE PLUS (L+)
# ---------------------------------------------------------------------------

def kleene_plus(auto_a: Automaton) -> ClosureResult:
    """Build an ε-NFA accepting L(A)+ (one or more repetitions of L(A))."""
    nfa_a = ensure_nfa(auto_a)
    transitions: Dict[str, Dict[str, Set[str]]] = {
        src: {sym: set(dsts) for sym, dsts in sym_map.items()}
        for src, sym_map in nfa_a.transitions.items()
    }

    loop_edges: List[str] = []
    for f_state in sorted(nfa_a.accepting_states):
        transitions.setdefault(f_state, {}).setdefault(EPSILON, set()).add(
            nfa_a.initial_state
        )
        loop_edges.append(f"{f_state} —ε→ {nfa_a.initial_state}")

    result = NFA(
        states=set(nfa_a.states),
        alphabet=set(nfa_a.alphabet),
        transitions=transitions,
        initial_state=nfa_a.initial_state,
        accepting_states=set(nfa_a.accepting_states),
        name=f"({auto_a.name})+",
        description=f"Kleene Plus ε-NFA of {auto_a.name}",
    )

    steps = [
        f"Kept '{nfa_a.initial_state}' as the initial state (without making it accepting unless it already was), requiring ≥ 1 pass through L.",
        (
            f"Added loop-back ε-transitions from F to '{nfa_a.initial_state}': "
            + (", ".join(loop_edges) if loop_edges else "none (F_A is empty; L+ = ∅)")
        ),
    ]
    return ClosureResult(
        operation="Kleene Plus (L+)",
        result_automaton=result,
        operand_a=auto_a,
        operand_b=None,
        steps_log=steps,
        metadata={"loop_edges": loop_edges},
    )


# ---------------------------------------------------------------------------
# 8. REVERSAL (L^R)
# ---------------------------------------------------------------------------

def reversal(auto_a: Automaton) -> ClosureResult:
    """Build an ε-NFA accepting L(A)^R = { w^R | w ∈ L(A) }."""
    nfa_a = ensure_nfa(auto_a)
    new_start = unique_state_name("q_rev", nfa_a.states)

    transitions: Dict[str, Dict[str, Set[str]]] = {q: {} for q in nfa_a.states}
    transitions[new_start] = {}

    reversed_count = 0
    for src, sym_map in nfa_a.transitions.items():
        for sym, dsts in sym_map.items():
            for dst in dsts:
                transitions[dst].setdefault(sym, set()).add(src)
                reversed_count += 1

    start_edges: List[str] = []
    for f_state in sorted(nfa_a.accepting_states):
        transitions[new_start].setdefault(EPSILON, set()).add(f_state)
        start_edges.append(f"{new_start} —ε→ {f_state}")

    result = NFA(
        states=set(nfa_a.states) | {new_start},
        alphabet=set(nfa_a.alphabet),
        transitions=transitions,
        initial_state=new_start,
        accepting_states={nfa_a.initial_state},
        name=f"({auto_a.name})^R",
        description=f"Reversal ε-NFA of {auto_a.name}",
    )

    steps = [
        f"Reversed all {reversed_count} transition arrow(s) (u —a→ v becomes v —a→ u).",
        f"Created new initial state '{new_start}' with ε-transitions to all old accepting states: "
        + (", ".join(start_edges) if start_edges else "none (F_A is empty; L^R = ∅)"),
        f"Set the sole accepting state to the original initial state {{{nfa_a.initial_state}}}.",
    ]
    return ClosureResult(
        operation="Reversal (L^R)",
        result_automaton=result,
        operand_a=auto_a,
        operand_b=None,
        steps_log=steps,
        metadata={"new_start": new_start, "reversed_edges": reversed_count},
    )

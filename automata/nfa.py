"""Nondeterministic Finite Automaton (NFA / ε-NFA) model, ε-closure, and simulation."""

from __future__ import annotations

import csv
import io
import json
from collections import deque
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from .models import (
    EPSILON,
    AutomatonValidationError,
    SimulationResult,
    SimulationStep,
    normalize_symbol,
    parse_input_symbols,
)


@dataclass
class NFA:
    """Nondeterministic Finite Automaton with optional epsilon transitions: N = (Q, Σ, δ, q0, F)."""

    states: Set[str]
    alphabet: Set[str]
    transitions: Dict[str, Dict[str, Set[str]]]
    initial_state: str
    accepting_states: Set[str]
    name: str = "NFA"
    description: str = ""

    def __post_init__(self) -> None:
        self.states = {str(s).strip() for s in self.states if str(s).strip()}
        self.alphabet = {
            normalize_symbol(str(a))
            for a in self.alphabet
            if str(a).strip() and normalize_symbol(str(a)) != EPSILON
        }
        self.initial_state = str(self.initial_state).strip()
        self.accepting_states = {str(s).strip() for s in self.accepting_states if str(s).strip()}

        normalized: Dict[str, Dict[str, Set[str]]] = {q: {} for q in self.states}
        for src, sym_map in self.transitions.items():
            src_s = str(src).strip()
            if src_s not in normalized:
                normalized[src_s] = {}
            for sym, dsts in sym_map.items():
                sym_s = normalize_symbol(str(sym))
                if isinstance(dsts, str):
                    dst_set = {dsts.strip()} if dsts.strip() else set()
                else:
                    dst_set = {str(d).strip() for d in dsts if str(d).strip()}
                if dst_set:
                    normalized[src_s].setdefault(sym_s, set()).update(dst_set)
        self.transitions = normalized
        self.validate()

    def validate(self) -> None:
        """Validate NFA structural invariants."""
        if not self.states:
            raise AutomatonValidationError("NFA must contain at least one state.")
        if EPSILON in self.alphabet:
            raise AutomatonValidationError(
                "Epsilon (ε) is reserved for epsilon transitions and must not be in the input alphabet."
            )
        if self.initial_state not in self.states:
            raise AutomatonValidationError(
                f"Initial state '{self.initial_state}' is not in states {sorted(self.states)}."
            )
        unknown_acc = self.accepting_states - self.states
        if unknown_acc:
            raise AutomatonValidationError(
                f"Accepting state(s) {sorted(unknown_acc)} are not in states."
            )
        for src, sym_map in self.transitions.items():
            if src not in self.states:
                raise AutomatonValidationError(
                    f"Transition source state '{src}' is not in states."
                )
            for sym, dsts in sym_map.items():
                if sym != EPSILON and sym not in self.alphabet:
                    raise AutomatonValidationError(
                        f"Transition symbol '{sym}' from '{src}' is not in alphabet {sorted(self.alphabet)}."
                    )
                unknown_dst = set(dsts) - self.states
                if unknown_dst:
                    raise AutomatonValidationError(
                        f"Transition target(s) {sorted(unknown_dst)} from ({src}, {sym}) are not in states."
                    )

    def sorted_states(self) -> List[str]:
        """Return states sorted deterministically with initial state first."""
        others = sorted(s for s in self.states if s != self.initial_state)
        return [self.initial_state] + others

    def sorted_alphabet(self) -> List[str]:
        """Return input alphabet symbols sorted deterministically."""
        return sorted(self.alphabet)

    def has_epsilon_transitions(self) -> bool:
        """Return True if any state has an epsilon transition."""
        return any(EPSILON in self.transitions.get(q, {}) and self.transitions[q][EPSILON] for q in self.states)

    def is_deterministic(self) -> bool:
        """Return True if this NFA has no epsilon transitions and at most 1 target per (state, symbol)."""
        if self.has_epsilon_transitions():
            return False
        for q in self.states:
            for sym, dsts in self.transitions.get(q, {}).items():
                if len(dsts) > 1:
                    return False
        return True

    def epsilon_closure(self, start_states: Iterable[str]) -> Set[str]:
        """Compute ε-closure(S): all states reachable from S using zero or more ε-transitions."""
        closure: Set[str] = {s for s in start_states if s in self.states}
        queue = deque(closure)
        while queue:
            curr = queue.popleft()
            for nxt in self.transitions.get(curr, {}).get(EPSILON, set()):
                if nxt not in closure:
                    closure.add(nxt)
                    queue.append(nxt)
        return closure

    def epsilon_edges_in_closure(self, start_states: Iterable[str]) -> List[Tuple[str, str, str]]:
        """Return the epsilon edges traversed while computing ε-closure(start_states)."""
        visited: Set[str] = {s for s in start_states if s in self.states}
        queue = deque(visited)
        edges: List[Tuple[str, str, str]] = []
        while queue:
            curr = queue.popleft()
            for nxt in sorted(self.transitions.get(curr, {}).get(EPSILON, set())):
                edges.append((curr, EPSILON, nxt))
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append(nxt)
        return edges

    def move(self, current_states: Iterable[str], symbol: str) -> Set[str]:
        """Return all states reachable by a single transition on `symbol` from `current_states`."""
        result: Set[str] = set()
        for q in current_states:
            result.update(self.transitions.get(q, {}).get(symbol, set()))
        return result

    def accepts(self, input_string: str) -> bool:
        """Return True iff the NFA accepts `input_string`."""
        res = self.simulate(input_string)
        if res.error is not None:
            raise AutomatonValidationError(res.error)
        return res.accepted

    def _find_concrete_accepting_path(self, tokens: List[str]) -> Optional[List[Tuple[str, str, str]]]:
        """Find one valid concrete path (including ε-edges) from q0 to an accepting state."""
        # BFS over (state, token_index) -> parent edge
        start = (self.initial_state, 0)
        parent: Dict[Tuple[str, int], Optional[Tuple[Tuple[str, int], Tuple[str, str, str]]]] = {
            start: None
        }
        queue = deque([start])
        target_len = len(tokens)

        goal: Optional[Tuple[str, int]] = None
        while queue:
            state, idx = queue.popleft()
            if idx == target_len and state in self.accepting_states:
                goal = (state, idx)
                break

            # Epsilon moves (token index stays the same)
            for nxt in sorted(self.transitions.get(state, {}).get(EPSILON, set())):
                nxt_node = (nxt, idx)
                if nxt_node not in parent:
                    parent[nxt_node] = ((state, idx), (state, EPSILON, nxt))
                    queue.append(nxt_node)

            # Symbol moves
            if idx < target_len:
                sym = tokens[idx]
                for nxt in sorted(self.transitions.get(state, {}).get(sym, set())):
                    nxt_node = (nxt, idx + 1)
                    if nxt_node not in parent:
                        parent[nxt_node] = ((state, idx), (state, sym, nxt))
                        queue.append(nxt_node)

        if goal is None:
            return None

        path: List[Tuple[str, str, str]] = []
        cursor: Optional[Tuple[str, int]] = goal
        while cursor is not None and parent[cursor] is not None:
            prev_node, edge = parent[cursor]  # type: ignore[misc]
            path.append(edge)
            cursor = prev_node
        path.reverse()
        return path

    def simulate(self, input_string: str) -> SimulationResult:
        """Execute the NFA with ε-closures step-by-step and return a detailed trace."""
        try:
            tokens = parse_input_symbols(input_string, self.alphabet)
        except AutomatonValidationError as exc:
            return SimulationResult(
                accepted=False,
                input_string=input_string,
                tokens=[],
                steps=[],
                final_states=(),
                error=str(exc),
            )

        init_closure = self.epsilon_closure({self.initial_state})
        init_eps_edges = self.epsilon_edges_in_closure({self.initial_state})
        init_note = f"Initial ε-closure({{{self.initial_state}}}) = {{{', '.join(sorted(init_closure))}}}"

        steps: List[SimulationStep] = [
            SimulationStep(
                step_index=0,
                symbol=None,
                from_states=(),
                direct_states=(self.initial_state,),
                to_states=tuple(sorted(init_closure)),
                active_edges=tuple(init_eps_edges),
                note=init_note,
            )
        ]

        current = init_closure
        for idx, sym in enumerate(tokens, start=1):
            direct = self.move(current, sym)
            direct_edges: List[Tuple[str, str, str]] = []
            for src in sorted(current):
                for dst in sorted(self.transitions.get(src, {}).get(sym, set())):
                    direct_edges.append((src, sym, dst))
            after_eps = self.epsilon_closure(direct)
            eps_edges = self.epsilon_edges_in_closure(direct)
            all_edges = direct_edges + eps_edges

            if not after_eps:
                note = f"No transitions on '{sym}' from {{{', '.join(sorted(current))}}} -> dead branch (∅)."
            elif after_eps != direct:
                note = (
                    f"Move on '{sym}' -> {{{', '.join(sorted(direct))}}}; "
                    f"ε-closure -> {{{', '.join(sorted(after_eps))}}}"
                )
            else:
                note = f"δ({{{', '.join(sorted(current))}}}, {sym}) = {{{', '.join(sorted(after_eps))}}}"

            steps.append(
                SimulationStep(
                    step_index=idx,
                    symbol=sym,
                    from_states=tuple(sorted(current)),
                    direct_states=tuple(sorted(direct)),
                    to_states=tuple(sorted(after_eps)),
                    active_edges=tuple(all_edges),
                    note=note,
                )
            )
            current = after_eps

        accepted = bool(current & self.accepting_states)
        accepting_path = self._find_concrete_accepting_path(tokens) if accepted else None

        return SimulationResult(
            accepted=accepted,
            input_string=input_string,
            tokens=tokens,
            steps=steps,
            final_states=tuple(sorted(current)),
            accepting_path=accepting_path,
            error=None,
        )

    def copy(self) -> NFA:
        """Return a deep copy of this NFA."""
        return NFA(
            states=set(self.states),
            alphabet=set(self.alphabet),
            transitions={
                q: {sym: set(dsts) for sym, dsts in sym_map.items()}
                for q, sym_map in self.transitions.items()
            },
            initial_state=self.initial_state,
            accepting_states=set(self.accepting_states),
            name=self.name,
            description=self.description,
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize NFA to a JSON-compatible dictionary."""
        return {
            "type": "NFA",
            "name": self.name,
            "description": self.description,
            "states": self.sorted_states(),
            "alphabet": self.sorted_alphabet(),
            "initial_state": self.initial_state,
            "accepting_states": sorted(self.accepting_states),
            "transitions": {
                q: {
                    sym: sorted(dsts)
                    for sym, dsts in sorted(self.transitions.get(q, {}).items())
                }
                for q in self.sorted_states()
            },
        }

    def to_json(self, indent: int = 2) -> str:
        """Serialize NFA as formatted JSON."""
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)

    def to_csv(self) -> str:
        """Export the NFA transition table as CSV."""
        buf = io.StringIO()
        writer = csv.writer(buf)
        cols = self.sorted_alphabet() + ([EPSILON] if self.has_epsilon_transitions() else [])
        writer.writerow(["Role", "State"] + cols)
        for q in self.sorted_states():
            roles = []
            if q == self.initial_state:
                roles.append("->")
            if q in self.accepting_states:
                roles.append("*")
            row = ["".join(roles), q]
            for sym in cols:
                dsts = sorted(self.transitions.get(q, {}).get(sym, set()))
                row.append("{" + ", ".join(dsts) + "}" if dsts else "∅")
            writer.writerow(row)
        return buf.getvalue()

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> NFA:
        """Deserialize an NFA from a dictionary."""
        return cls(
            states=set(data["states"]),
            alphabet=set(data["alphabet"]),
            transitions={
                src: {sym: set(dsts) for sym, dsts in sym_map.items()}
                for src, sym_map in data.get("transitions", {}).items()
            },
            initial_state=data["initial_state"],
            accepting_states=set(data.get("accepting_states", [])),
            name=data.get("name", "NFA"),
            description=data.get("description", ""),
        )

    @classmethod
    def from_json(cls, raw_json: str) -> NFA:
        """Deserialize an NFA from JSON text."""
        return cls.from_dict(json.loads(raw_json))

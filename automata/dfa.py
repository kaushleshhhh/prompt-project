"""Deterministic Finite Automaton (DFA) model, validation, simulation, and random generator."""

from __future__ import annotations

import csv
import io
import json
import random
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from .models import (
    EPSILON,
    AutomatonValidationError,
    SimulationResult,
    SimulationStep,
    parse_input_symbols,
    unique_state_name,
)


@dataclass
class DFA:
    """Deterministic Finite Automaton: M = (Q, Σ, δ, q0, F).

    Missing transitions in `transitions` are treated as implicit rejection
    (equivalent to transitioning to a non-accepting dead/trap state). Use
    `complete()` to materialize an explicit dead state when completeness is needed.
    """

    states: Set[str]
    alphabet: Set[str]
    transitions: Dict[str, Dict[str, str]]
    initial_state: str
    accepting_states: Set[str]
    name: str = "DFA"
    description: str = ""

    def __post_init__(self) -> None:
        self.states = {str(s).strip() for s in self.states if str(s).strip()}
        self.alphabet = {str(a).strip() for a in self.alphabet if str(a).strip()}
        self.initial_state = str(self.initial_state).strip()
        self.accepting_states = {str(s).strip() for s in self.accepting_states if str(s).strip()}

        normalized_transitions: Dict[str, Dict[str, str]] = {q: {} for q in self.states}
        for src, sym_map in self.transitions.items():
            src_s = str(src).strip()
            if src_s not in normalized_transitions:
                normalized_transitions[src_s] = {}
            for sym, dst in sym_map.items():
                sym_s = str(sym).strip()
                dst_s = str(dst).strip()
                if dst_s:
                    normalized_transitions[src_s][sym_s] = dst_s
        self.transitions = normalized_transitions
        self.validate()

    def validate(self) -> None:
        """Validate DFA structural invariants and raise helpful errors on violations."""
        if not self.states:
            raise AutomatonValidationError("DFA must contain at least one state.")
        if EPSILON in self.alphabet:
            raise AutomatonValidationError(
                "A DFA cannot contain epsilon (ε) in its alphabet. Use an NFA instead."
            )
        if self.initial_state not in self.states:
            raise AutomatonValidationError(
                f"Initial state '{self.initial_state}' is not in states {sorted(self.states)}."
            )
        unknown_accepting = self.accepting_states - self.states
        if unknown_accepting:
            raise AutomatonValidationError(
                f"Accepting state(s) {sorted(unknown_accepting)} are not in states."
            )
        for src, sym_map in self.transitions.items():
            if src not in self.states:
                raise AutomatonValidationError(
                    f"Transition source state '{src}' is not in states."
                )
            for sym, dst in sym_map.items():
                if sym == EPSILON:
                    raise AutomatonValidationError(
                        f"DFA transition from '{src}' cannot use epsilon (ε)."
                    )
                if sym not in self.alphabet:
                    raise AutomatonValidationError(
                        f"Transition symbol '{sym}' from '{src}' is not in alphabet {sorted(self.alphabet)}."
                    )
                if dst not in self.states:
                    raise AutomatonValidationError(
                        f"Transition target '{dst}' from ({src}, {sym}) is not in states."
                    )

    def sorted_states(self) -> List[str]:
        """Return states sorted deterministically with initial state first."""
        others = sorted(s for s in self.states if s != self.initial_state)
        return [self.initial_state] + others

    def sorted_alphabet(self) -> List[str]:
        """Return alphabet symbols in deterministic sorted order."""
        return sorted(self.alphabet)

    def step(self, state: str, symbol: str) -> Optional[str]:
        """Return the next state for `(state, symbol)`, or None if transition is missing."""
        return self.transitions.get(state, {}).get(symbol)

    def is_complete(self) -> bool:
        """Return True iff δ(q, a) is defined for every q ∈ Q and a ∈ Σ."""
        for q in self.states:
            row = self.transitions.get(q, {})
            for a in self.alphabet:
                if a not in row:
                    return False
        return True

    def reachable_states(self) -> Set[str]:
        """Return the set of states reachable from the initial state."""
        visited: Set[str] = {self.initial_state}
        queue = deque([self.initial_state])
        while queue:
            curr = queue.popleft()
            for sym in self.alphabet:
                nxt = self.step(curr, sym)
                if nxt is not None and nxt not in visited:
                    visited.add(nxt)
                    queue.append(nxt)
        return visited

    def remove_unreachable(self) -> DFA:
        """Return an equivalent DFA with all unreachable states removed."""
        reach = self.reachable_states()
        new_transitions = {
            q: {sym: dst for sym, dst in self.transitions.get(q, {}).items() if dst in reach}
            for q in reach
        }
        return DFA(
            states=set(reach),
            alphabet=set(self.alphabet),
            transitions=new_transitions,
            initial_state=self.initial_state,
            accepting_states=self.accepting_states & reach,
            name=self.name,
            description=self.description,
        )

    def complete(
        self,
        target_alphabet: Optional[Iterable[str]] = None,
        dead_state_base: str = "DEAD",
    ) -> DFA:
        """Return a complete DFA over `target_alphabet` (defaults to `self.alphabet`).

        Any missing transition `(q, a)` is routed to a unique non-accepting dead state.
        If the DFA is already complete over `target_alphabet`, no dead state is added.
        """
        new_alpha = set(self.alphabet)
        if target_alphabet is not None:
            new_alpha |= {str(a).strip() for a in target_alphabet if str(a).strip()}

        needs_dead = any(
            sym not in self.transitions.get(q, {})
            for q in self.states
            for sym in new_alpha
        )

        new_states = set(self.states)
        new_transitions: Dict[str, Dict[str, str]] = {
            q: dict(self.transitions.get(q, {})) for q in self.states
        }

        if needs_dead:
            dead_state = unique_state_name(dead_state_base, new_states)
            new_states.add(dead_state)
            new_transitions[dead_state] = {sym: dead_state for sym in new_alpha}
            for q in self.states:
                for sym in new_alpha:
                    if sym not in new_transitions[q]:
                        new_transitions[q][sym] = dead_state

        return DFA(
            states=new_states,
            alphabet=new_alpha,
            transitions=new_transitions,
            initial_state=self.initial_state,
            accepting_states=set(self.accepting_states),
            name=self.name,
            description=self.description,
        )

    def accepts(self, input_string: str) -> bool:
        """Return True iff the DFA accepts `input_string`."""
        res = self.simulate(input_string)
        if res.error is not None:
            raise AutomatonValidationError(res.error)
        return res.accepted

    def simulate(self, input_string: str) -> SimulationResult:
        """Execute the DFA step-by-step on `input_string` and return full trace."""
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

        current: Optional[str] = self.initial_state
        steps: List[SimulationStep] = [
            SimulationStep(
                step_index=0,
                symbol=None,
                from_states=(),
                direct_states=(self.initial_state,),
                to_states=(self.initial_state,),
                active_edges=(),
                note=f"Start at initial state {self.initial_state}",
            )
        ]
        path_edges: List[Tuple[str, str, str]] = []

        for idx, sym in enumerate(tokens, start=1):
            if current is None:
                steps.append(
                    SimulationStep(
                        step_index=idx,
                        symbol=sym,
                        from_states=(),
                        direct_states=(),
                        to_states=(),
                        active_edges=(),
                        note=f"Already trapped in implicit dead state; symbol '{sym}' stays trapped.",
                    )
                )
                continue

            nxt = self.step(current, sym)
            if nxt is None:
                steps.append(
                    SimulationStep(
                        step_index=idx,
                        symbol=sym,
                        from_states=(current,),
                        direct_states=(),
                        to_states=(),
                        active_edges=(),
                        note=f"No transition δ({current}, {sym}) defined -> enters implicit dead state.",
                    )
                )
                current = None
            else:
                edge = (current, sym, nxt)
                path_edges.append(edge)
                steps.append(
                    SimulationStep(
                        step_index=idx,
                        symbol=sym,
                        from_states=(current,),
                        direct_states=(nxt,),
                        to_states=(nxt,),
                        active_edges=(edge,),
                        note=f"δ({current}, {sym}) = {nxt}",
                    )
                )
                current = nxt

        accepted = current is not None and current in self.accepting_states
        final_tuple = (current,) if current is not None else ()
        return SimulationResult(
            accepted=accepted,
            input_string=input_string,
            tokens=tokens,
            steps=steps,
            final_states=final_tuple,
            accepting_path=path_edges if accepted else None,
            error=None,
        )

    def copy(self) -> DFA:
        """Return a deep copy of this DFA."""
        return DFA(
            states=set(self.states),
            alphabet=set(self.alphabet),
            transitions={q: dict(m) for q, m in self.transitions.items()},
            initial_state=self.initial_state,
            accepting_states=set(self.accepting_states),
            name=self.name,
            description=self.description,
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize DFA to a JSON-compatible dictionary."""
        return {
            "type": "DFA",
            "name": self.name,
            "description": self.description,
            "states": self.sorted_states(),
            "alphabet": self.sorted_alphabet(),
            "initial_state": self.initial_state,
            "accepting_states": sorted(self.accepting_states),
            "transitions": {
                q: dict(self.transitions.get(q, {})) for q in self.sorted_states()
            },
        }

    def to_json(self, indent: int = 2) -> str:
        """Serialize DFA as formatted JSON."""
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)

    def to_csv(self) -> str:
        """Export the DFA transition table as CSV."""
        buf = io.StringIO()
        writer = csv.writer(buf)
        alpha = self.sorted_alphabet()
        writer.writerow(["Role", "State"] + alpha)
        for q in self.sorted_states():
            roles = []
            if q == self.initial_state:
                roles.append("->")
            if q in self.accepting_states:
                roles.append("*")
            row = ["".join(roles), q]
            for sym in alpha:
                row.append(self.transitions.get(q, {}).get(sym, "∅"))
            writer.writerow(row)
        return buf.getvalue()

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> DFA:
        """Deserialize a DFA from a dictionary."""
        return cls(
            states=set(data["states"]),
            alphabet=set(data["alphabet"]),
            transitions=data.get("transitions", {}),
            initial_state=data["initial_state"],
            accepting_states=set(data.get("accepting_states", [])),
            name=data.get("name", "DFA"),
            description=data.get("description", ""),
        )

    @classmethod
    def from_json(cls, raw_json: str) -> DFA:
        """Deserialize a DFA from JSON text."""
        return cls.from_dict(json.loads(raw_json))


def generate_random_dfa(
    num_states: int = 4,
    alphabet: Sequence[str] = ("0", "1"),
    accepting_prob: float = 0.4,
    complete: bool = True,
    missing_prob: float = 0.15,
    seed: Optional[int] = None,
    name: str = "Random DFA",
) -> DFA:
    """Generate a random valid DFA with reachable states and configurable completeness."""
    if num_states < 1:
        raise AutomatonValidationError("num_states must be at least 1.")
    alpha_list = [str(a).strip() for a in alphabet if str(a).strip()]
    if not alpha_list:
        raise AutomatonValidationError("Alphabet must contain at least one symbol.")

    rng = random.Random(seed)
    states = [f"q{i}" for i in range(num_states)]
    transitions: Dict[str, Dict[str, str]] = {q: {} for q in states}

    # Ensure every state is reachable from q0 by forming a spanning tree first
    for i in range(1, num_states):
        parent = states[rng.randrange(0, i)]
        sym = rng.choice(alpha_list)
        if sym not in transitions[parent]:
            transitions[parent][sym] = states[i]
        else:
            # Find an unused symbol on some earlier state
            placed = False
            for candidate in states[:i]:
                unused = [s for s in alpha_list if s not in transitions[candidate]]
                if unused:
                    transitions[candidate][rng.choice(unused)] = states[i]
                    placed = True
                    break
            if not placed:
                transitions[parent][sym] = states[i]

    for q in states:
        for sym in alpha_list:
            if sym in transitions[q]:
                continue
            if complete or rng.random() > missing_prob:
                transitions[q][sym] = rng.choice(states)

    accepting = {q for q in states if rng.random() < accepting_prob}
    if not accepting and num_states > 0:
        accepting.add(rng.choice(states))

    return DFA(
        states=set(states),
        alphabet=set(alpha_list),
        transitions=transitions,
        initial_state="q0",
        accepting_states=accepting,
        name=name,
        description=f"Randomly generated {'complete' if complete else 'partial'} DFA with {num_states} states.",
    )

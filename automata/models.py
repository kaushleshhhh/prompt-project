"""Shared constants, validation helpers, and simulation data models."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, List, Optional, Sequence, Set, Tuple

EPSILON = "ε"
EPSILON_ALIASES = frozenset({"ε", "eps", "epsilon", "lambda", "λ", ""})


class AutomatonValidationError(ValueError):
    """Raised when an automaton definition or input string fails validation."""


def normalize_symbol(symbol: str) -> str:
    """Normalize epsilon aliases to the canonical epsilon symbol, else strip."""
    cleaned = symbol.strip()
    if cleaned.lower() in EPSILON_ALIASES or cleaned in EPSILON_ALIASES:
        return EPSILON
    return cleaned


def format_epsilon(symbol: str) -> str:
    """Return a clean display representation for transition labels."""
    return EPSILON if symbol == EPSILON else symbol


def unique_state_name(base: str, existing: Set[str]) -> str:
    """Generate a state name derived from `base` that is not in `existing`."""
    if base not in existing:
        return base
    counter = 1
    while f"{base}_{counter}" in existing:
        counter += 1
    return f"{base}_{counter}"


def parse_input_symbols(
    input_string: str,
    alphabet: Iterable[str],
    allow_whitespace_tokens: bool = True,
) -> List[str]:
    """Tokenize an input string against an automaton alphabet.

    Supports both standard single-character alphabets (e.g. "0101") and
    multi-character alphabet symbols (e.g. "ab cd" or greedy longest-match).
    """
    alpha_list = sorted(set(alphabet), key=len, reverse=True)
    if not input_string:
        return []

    # Strip explicit epsilon representation if entered alone as empty string marker
    if input_string in {"ε", "eps", "epsilon", "λ"} and input_string not in alpha_list:
        return []

    if not alpha_list:
        raise AutomatonValidationError(
            f"Alphabet is empty; cannot parse non-empty input '{input_string}'."
        )

    all_single_char = all(len(sym) == 1 for sym in alpha_list)
    if all_single_char:
        tokens = list(input_string)
        invalid = [ch for ch in tokens if ch not in alpha_list]
        if invalid:
            raise AutomatonValidationError(
                f"Symbol(s) {sorted(set(invalid))} not in alphabet {sorted(alpha_list)}."
            )
        return tokens

    # If multi-character symbols exist and user separated tokens by spaces
    if allow_whitespace_tokens and " " in input_string.strip() and " " not in alpha_list:
        parts = [p for p in input_string.strip().split() if p]
        invalid = [p for p in parts if p not in alpha_list]
        if not invalid:
            return parts

    # Greedy longest-match tokenization
    tokens: List[str] = []
    idx = 0
    while idx < len(input_string):
        matched: Optional[str] = None
        for sym in alpha_list:
            if input_string.startswith(sym, idx):
                matched = sym
                break
        if matched is None:
            raise AutomatonValidationError(
                f"Unexpected symbol starting at '{input_string[idx:]}' "
                f"(valid alphabet: {sorted(alpha_list)})."
            )
        tokens.append(matched)
        idx += len(matched)
    return tokens


@dataclass(frozen=True)
class SimulationStep:
    """Represents a single step during automaton execution on an input string."""

    step_index: int
    symbol: Optional[str]  # None for initial state / initial epsilon-closure
    from_states: Tuple[str, ...]
    direct_states: Tuple[str, ...]
    to_states: Tuple[str, ...]
    active_edges: Tuple[Tuple[str, str, str], ...] = ()  # (src, symbol, dst)
    note: str = ""


@dataclass
class SimulationResult:
    """Complete execution trace and acceptance verdict for an input string."""

    accepted: bool
    input_string: str
    tokens: List[str]
    steps: List[SimulationStep] = field(default_factory=list)
    final_states: Tuple[str, ...] = ()
    accepting_path: Optional[List[Tuple[str, str, str]]] = None
    error: Optional[str] = None

    @property
    def status_label(self) -> str:
        """Human-readable status label."""
        if self.error is not None:
            return "INVALID INPUT"
        return "ACCEPTED" if self.accepted else "REJECTED"

"""Core automata theory engine for regular language closure operations."""

from .models import (
    EPSILON,
    EPSILON_ALIASES,
    AutomatonValidationError,
    SimulationResult,
    SimulationStep,
    format_epsilon,
    normalize_symbol,
    parse_input_symbols,
    unique_state_name,
)
from .dfa import DFA, generate_random_dfa
from .nfa import NFA
from .conversion import (
    SubsetConstructionResult,
    dfa_to_nfa,
    ensure_complete_dfa,
    ensure_nfa,
    nfa_to_dfa,
)
from .closure import (
    ClosureResult,
    complement,
    concatenation,
    difference,
    intersection,
    kleene_plus,
    kleene_star,
    reversal,
    union,
)
from .minimization import MinimizationResult, minimize_dfa
from .equivalence import EquivalenceResult, check_equivalence
from .simulator import (
    BatchTestResult,
    batch_test,
    regex_to_nfa,
    simulate_automaton,
    test_regex_matches,
)

__all__ = [
    "EPSILON",
    "EPSILON_ALIASES",
    "AutomatonValidationError",
    "SimulationResult",
    "SimulationStep",
    "format_epsilon",
    "normalize_symbol",
    "parse_input_symbols",
    "unique_state_name",
    "DFA",
    "NFA",
    "generate_random_dfa",
    "SubsetConstructionResult",
    "dfa_to_nfa",
    "ensure_complete_dfa",
    "ensure_nfa",
    "nfa_to_dfa",
    "ClosureResult",
    "union",
    "intersection",
    "complement",
    "difference",
    "concatenation",
    "kleene_star",
    "kleene_plus",
    "reversal",
    "MinimizationResult",
    "minimize_dfa",
    "EquivalenceResult",
    "check_equivalence",
    "BatchTestResult",
    "batch_test",
    "regex_to_nfa",
    "simulate_automaton",
    "test_regex_matches",
]

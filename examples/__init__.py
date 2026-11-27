"""Preloaded sample automata and educational content."""

from .sample_automata import PRESET_AUTOMATA, get_preset_automaton, list_preset_names
from .educational_content import CLOSURE_LESSONS, QUIZ_BANK

__all__ = [
    "PRESET_AUTOMATA",
    "get_preset_automaton",
    "list_preset_names",
    "CLOSURE_LESSONS",
    "QUIZ_BANK",
]

"""Unified simulation engine, batch string tester, and regex-to-NFA compiler."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Set, Tuple, Union

from .dfa import DFA
from .models import EPSILON, AutomatonValidationError, SimulationResult
from .nfa import NFA

Automaton = Union[DFA, NFA]


@dataclass
class BatchTestResult:
    """Summary row for batch testing an input string against an automaton."""

    input_string: str
    display_input: str
    accepted: bool
    final_states: str
    step_count: int
    error: Optional[str] = None


def simulate_automaton(automaton: Automaton, input_string: str) -> SimulationResult:
    """Run `input_string` through a DFA or NFA and return a unified SimulationResult."""
    return automaton.simulate(input_string)


def batch_test(automaton: Automaton, strings: Iterable[str]) -> List[BatchTestResult]:
    """Evaluate a collection of strings on `automaton` and return structured results."""
    results: List[BatchTestResult] = []
    for s in strings:
        res = automaton.simulate(s)
        display = "ε" if s == "" else s
        if res.error is not None:
            results.append(
                BatchTestResult(
                    input_string=s,
                    display_input=display,
                    accepted=False,
                    final_states="Error",
                    step_count=0,
                    error=res.error,
                )
            )
        else:
            final_str = "{" + ", ".join(res.final_states) + "}" if res.final_states else "∅"
            results.append(
                BatchTestResult(
                    input_string=s,
                    display_input=display,
                    accepted=res.accepted,
                    final_states=final_str,
                    step_count=max(0, len(res.steps) - 1),
                    error=None,
                )
            )
    return results


# ---------------------------------------------------------------------------
# Regular Expression -> ε-NFA (Thompson's Construction)
# Supports: literals, ε/λ, union '|', concatenation, '*', '+', '?', '()'
# ---------------------------------------------------------------------------

_CONCAT = "\u0001"  # Internal explicit concatenation operator


def _tokenize_regex(pattern: str) -> List[Tuple[str, str]]:
    """Tokenize a regular expression into (kind, value) tokens."""
    if not pattern:
        return [("EPS", EPSILON)]
    tokens: List[Tuple[str, str]] = []
    i = 0
    while i < len(pattern):
        ch = pattern[i]
        if ch == "\\":
            if i + 1 >= len(pattern):
                raise AutomatonValidationError("Trailing escape '\\' in regular expression.")
            tokens.append(("LIT", pattern[i + 1]))
            i += 2
        elif ch in {"(", ")", "|", "*", "+", "?"}:
            tokens.append(("OP", ch))
            i += 1
        elif ch in {"ε", "λ"}:
            tokens.append(("EPS", EPSILON))
            i += 1
        elif ch.isspace():
            i += 1
        else:
            tokens.append(("LIT", ch))
            i += 1
    if not tokens:
        return [("EPS", EPSILON)]
    return tokens


def _insert_concat(tokens: List[Tuple[str, str]]) -> List[Tuple[str, str]]:
    """Insert explicit concatenation operators where juxtaposition implies concatenation."""
    out: List[Tuple[str, str]] = []
    can_end_expr = {"LIT", "EPS"}
    end_ops = {")", "*", "+", "?"}
    start_ops = {"("}

    for idx, tok in enumerate(tokens):
        out.append(tok)
        if idx + 1 >= len(tokens):
            continue
        nxt = tokens[idx + 1]
        left_ends = tok[0] in can_end_expr or (tok[0] == "OP" and tok[1] in end_ops)
        right_starts = nxt[0] in can_end_expr or (nxt[0] == "OP" and nxt[1] in start_ops)
        if left_ends and right_starts:
            out.append(("OP", _CONCAT))
    return out


def _to_postfix(tokens: List[Tuple[str, str]]) -> List[Tuple[str, str]]:
    """Convert infix regex tokens to postfix (Reverse Polish) notation."""
    precedence = {"|": 1, _CONCAT: 2, "*": 3, "+": 3, "?": 3}
    unary_ops = {"*", "+", "?"}
    output: List[Tuple[str, str]] = []
    stack: List[Tuple[str, str]] = []

    for tok in tokens:
        kind, val = tok
        if kind in {"LIT", "EPS"}:
            output.append(tok)
        elif val == "(":
            stack.append(tok)
        elif val == ")":
            found_open = False
            while stack:
                top = stack.pop()
                if top[1] == "(":
                    found_open = True
                    break
                output.append(top)
            if not found_open:
                raise AutomatonValidationError("Unmatched ')' in regular expression.")
        elif val in unary_ops:
            output.append(tok)
        else:
            while stack and stack[-1][1] != "(" and precedence.get(stack[-1][1], 0) >= precedence[val]:
                output.append(stack.pop())
            stack.append(tok)

    while stack:
        top = stack.pop()
        if top[1] == "(":
            raise AutomatonValidationError("Unmatched '(' in regular expression.")
        output.append(top)
    return output


def regex_to_nfa(
    pattern: str,
    extra_alphabet: Optional[Iterable[str]] = None,
    name: Optional[str] = None,
) -> NFA:
    """Compile a regular expression into an equivalent ε-NFA via Thompson's construction."""
    tokens = _insert_concat(_tokenize_regex(pattern))
    postfix = _to_postfix(tokens)

    state_counter = 0
    transitions: Dict[str, Dict[str, Set[str]]] = {}
    alphabet: Set[str] = set()
    if extra_alphabet:
        alphabet.update(str(a).strip() for a in extra_alphabet if str(a).strip() and a != EPSILON)

    def new_state() -> str:
        nonlocal state_counter
        s = f"r{state_counter}"
        state_counter += 1
        transitions[s] = {}
        return s

    def add_edge(src: str, sym: str, dst: str) -> None:
        transitions.setdefault(src, {}).setdefault(sym, set()).add(dst)

    # Stack stores fragments as (start_state, end_state)
    frag_stack: List[Tuple[str, str]] = []

    for kind, val in postfix:
        if kind == "LIT":
            alphabet.add(val)
            s, e = new_state(), new_state()
            add_edge(s, val, e)
            frag_stack.append((s, e))
        elif kind == "EPS":
            s, e = new_state(), new_state()
            add_edge(s, EPSILON, e)
            frag_stack.append((s, e))
        elif val == _CONCAT:
            if len(frag_stack) < 2:
                raise AutomatonValidationError("Invalid concatenation in regular expression.")
            s2, e2 = frag_stack.pop()
            s1, e1 = frag_stack.pop()
            add_edge(e1, EPSILON, s2)
            frag_stack.append((s1, e2))
        elif val == "|":
            if len(frag_stack) < 2:
                raise AutomatonValidationError("Operator '|' requires an expression on both sides.")
            s2, e2 = frag_stack.pop()
            s1, e1 = frag_stack.pop()
            s, e = new_state(), new_state()
            add_edge(s, EPSILON, s1)
            add_edge(s, EPSILON, s2)
            add_edge(e1, EPSILON, e)
            add_edge(e2, EPSILON, e)
            frag_stack.append((s, e))
        elif val == "*":
            if not frag_stack:
                raise AutomatonValidationError("Operator '*' has no preceding expression.")
            s1, e1 = frag_stack.pop()
            s, e = new_state(), new_state()
            add_edge(s, EPSILON, s1)
            add_edge(s, EPSILON, e)
            add_edge(e1, EPSILON, s1)
            add_edge(e1, EPSILON, e)
            frag_stack.append((s, e))
        elif val == "+":
            if not frag_stack:
                raise AutomatonValidationError("Operator '+' has no preceding expression.")
            s1, e1 = frag_stack.pop()
            s, e = new_state(), new_state()
            add_edge(s, EPSILON, s1)
            add_edge(e1, EPSILON, s1)
            add_edge(e1, EPSILON, e)
            frag_stack.append((s, e))
        elif val == "?":
            if not frag_stack:
                raise AutomatonValidationError("Operator '?' has no preceding expression.")
            s1, e1 = frag_stack.pop()
            s, e = new_state(), new_state()
            add_edge(s, EPSILON, s1)
            add_edge(s, EPSILON, e)
            add_edge(e1, EPSILON, e)
            frag_stack.append((s, e))

    if len(frag_stack) != 1:
        raise AutomatonValidationError(f"Malformed regular expression: '{pattern}'.")

    start_state, accept_state = frag_stack[0]
    return NFA(
        states=set(transitions.keys()),
        alphabet=alphabet,
        transitions=transitions,
        initial_state=start_state,
        accepting_states={accept_state},
        name=name or f"Regex({pattern or 'ε'})",
        description=f"Thompson ε-NFA compiled from regular expression '{pattern or 'ε'}'",
    )


def test_regex_matches(
    pattern: str,
    strings: Iterable[str],
    alphabet: Optional[Iterable[str]] = None,
) -> Tuple[NFA, List[BatchTestResult]]:
    """Compile `pattern` to an ε-NFA and test a batch of input strings."""
    nfa = regex_to_nfa(pattern, extra_alphabet=alphabet)
    return nfa, batch_test(nfa, strings)

# Regular Language Closure Operations Simulator

An interactive, academically rigorous **Automata Theory** web application built with **Python 3.11+**, **Streamlit**, and **Graphviz** (with Matplotlib fallback) that demonstrates the closure properties of regular languages through interactive DFA/NFA construction, step-by-step simulation, formal proofs, and visual state-transition diagrams.

---

## Key Features

### 1. Interactive Automata Builder
- Create custom **DFAs**, **NFAs**, and **ε-NFAs** with arbitrary state names and alphabets.
- Interactive transition table editor (`st.data_editor`) with strict validation and helpful error messages.
- **One-click Preloaded Examples**:
  - `L1`: Strings over `{0, 1}` ending in `0`
  - `L2`: Strings over `{0, 1}` containing an even number of `1`s
  - Strings containing substring `01` (NFA)
  - Strings with an even number of `0`s
  - Strings with at least one `1`
  - Partial DFA (`Starts with 01`), Binary divisible by 3, and `ε-NFA` demo
- **Advanced Tools**: Random valid DFA generator, Thompson's Regex-to-ε-NFA compiler, NFA → DFA subset construction, DFA completion with a `DEAD` state, partition-refinement DFA minimization, and JSON/CSV export & import.

### 2. All 8 Regular Language Closure Operations
1. **Union ($L_1 \cup L_2$)** — ε-NFA branching or Product DFA construction
2. **Intersection ($L_1 \cap L_2$)** — Complete Product DFA with $(q_1, q_2) \in F_1 \times F_2$
3. **Complement ($L_1'$)** — Subset construction + DFA completion + accepting-state inversion
4. **Difference ($L_1 - L_2$)** — Alphabet-aligned $L_1 \cap \overline{L_2}$ product DFA
5. **Concatenation ($L_1 \cdot L_2$)** — ε-NFA linking $F_1 \xrightarrow{\varepsilon} q_{0,2}$
6. **Kleene Star ($L^*$)** — Fresh initial+accepting state $q_{\text{star}}$ and ε-loops for $0+$ repetitions
7. **Kleene Plus ($L^+$)** — One or more repetitions (contrasted directly with $L^*$)
8. **Reversal ($L^R$)** — Reversed edges with new ε-start state to $F$ and accepting $\{q_0\}$

### 3. Step-by-Step String Simulator & Equivalence Checker
- Interactive step scrubber highlighting active states, active edges, `ε`-closures, and concrete accepting paths.
- Batch string tester across custom lists or generated $\Sigma^*$ strings.
- **Equivalence Checking**: Product-automaton BFS returning either a proof of equality or the shortest counterexample string.

### 4. Educational Learning Center & Quiz
- Simple definitions, LaTeX notation, analogies, construction steps, worked examples, exam points, common mistakes, closure proofs, and a graded 10-question quiz.

---

## Project Architecture

```text
regular-language-simulator/
├── app.py                     # Multi-page Streamlit dashboard
├── requirements.txt           # Python dependencies
├── README.md                  # Documentation
├── automata/
│   ├── __init__.py
│   ├── models.py              # Constants (ε), validation errors, simulation trace models
│   ├── dfa.py                 # DFA class, completion, JSON/CSV export, random DFA generator
│   ├── nfa.py                 # NFA/ε-NFA class, ε-closure BFS, path reconstruction
│   ├── conversion.py          # Subset construction (NFA -> DFA) & completion
│   ├── closure.py             # All 8 regular language closure operations
│   ├── minimization.py        # Partition refinement DFA minimization
│   ├── equivalence.py         # Product-BFS equivalence & shortest counterexample finder
│   └── simulator.py           # Unified simulator, batch tester, & Thompson regex compiler
├── components/
│   ├── __init__.py
│   ├── visualizer.py          # Graphviz DOT generator + Matplotlib fallback renderer
│   ├── transition_table.py    # DataFrame formatting & transition table UI
│   └── ui_components.py       # Dark-navy CSS theme, metric cards, & trace inspector
├── examples/
│   ├── __init__.py
│   ├── sample_automata.py     # Preloaded classic DFAs & NFAs
│   └── educational_content.py # Structured lessons & 10-question quiz bank
├── tests/
│   ├── test_closure.py        # Exhaustive tests for all 8 closure operations
│   ├── test_conversion.py     # Subset construction, minimization, equivalence, random DFA
│   └── test_simulator.py      # Simulation traces, regex compiler, validation, & export
└── assets/
```

---

## Installation & Execution

```bash
cd regular-language-simulator
pip install -r requirements.txt
streamlit run app.py
```

Run the automated test suite:

```bash
pytest tests -v
```

---

## Mathematical Concepts Covered

- **5-Tuple Definition**: $M = (Q, \Sigma, \delta, q_0, F)$
- **$\varepsilon$-Closure**: $\text{ECLOSE}(S)$ computed via BFS over $\varepsilon$-transitions
- **Subset Construction**: Determinizing an NFA over $2^Q$ reachable state subsets
- **Why Completeness Is Required for Complement**: Partial DFAs reject missing transitions implicitly; completing with a trap `DEAD` state ensures those strings become accepted after inverting $F$
- **Myhill–Nerode / Partition Refinement**: Merging indistinguishable DFA states
- **Product Construction**: Deciding $L_1 \cap L_2$, $L_1 - L_2$, and $L_1 \stackrel{?}{=} L_2$

---

## Screenshots

- *Home Dashboard* — Dark-navy educational overview with one-click preset loaders and 8 closure cards
- *Automata Builder* — Interactive transition table editor, Graphviz state diagram, and live transformations
- *Closure Operations* — Guided 6-step closure workflow with construction logs and string comparison
- *String Simulator* — Step-by-step execution scrubber highlighting active states and $\varepsilon$-transitions

"""Regular Language Closure Operations Simulator — Streamlit Web Application."""

from __future__ import annotations

from itertools import product
import json
from typing import Dict, List, Optional, Set, Tuple, Union

import pandas as pd
import streamlit as st

from automata import (
    DFA,
    EPSILON,
    NFA,
    AutomatonValidationError,
    ClosureResult,
    batch_test,
    check_equivalence,
    complement,
    concatenation,
    difference,
    generate_random_dfa,
    intersection,
    kleene_plus,
    kleene_star,
    minimize_dfa,
    nfa_to_dfa,
    normalize_symbol,
    regex_to_nfa,
    reversal,
    simulate_automaton,
    union,
)
from components import (
    automaton_to_dataframe,
    inject_custom_css,
    render_automaton_diagram,
    render_automaton_metrics,
    render_automaton_panel,
    render_simulation_trace,
    render_transition_table,
)
from examples import CLOSURE_LESSONS, QUIZ_BANK, get_preset_automaton, list_preset_names

Automaton = Union[DFA, NFA]

st.set_page_config(
    page_title="Regular Language Closure Operations Simulator",
    page_icon="🔄",
    layout="wide",
    initial_sidebar_state="expanded",
)

NAV_PAGES = [
    "1. Home Dashboard",
    "2. Automata Builder",
    "3. Closure Operations",
    "4. String Simulator",
    "5. Automata Comparison",
    "6. Learning Center",
    "7. Quiz & Practice",
    "8. About Project",
]

OPERATION_OPTIONS = {
    "Union (L1 ∪ L2)": "union",
    "Intersection (L1 ∩ L2)": "intersection",
    "Complement (L1')": "complement",
    "Difference (L1 - L2)": "difference",
    "Concatenation (L1 · L2)": "concatenation",
    "Kleene Star (L*)": "kleene_star",
    "Kleene Plus (L+)": "kleene_plus",
    "Reversal (L^R)": "reversal",
}


def _init_session_state() -> None:
    if "automaton_a" not in st.session_state:
        st.session_state.automaton_a = get_preset_automaton("L1: Ends in 0 (DFA)")
    if "automaton_b" not in st.session_state:
        st.session_state.automaton_b = get_preset_automaton("L2: Even # of 1s (DFA)")
    if "closure_result" not in st.session_state:
        st.session_state.closure_result = None
    if "nav_page" not in st.session_state:
        st.session_state.nav_page = NAV_PAGES[0]
    if "slot_versions" not in st.session_state:
        st.session_state.slot_versions = {"A": 0, "B": 0}
    if "selected_lesson" not in st.session_state:
        st.session_state.selected_lesson = "union"
    if "selected_op_label" not in st.session_state:
        st.session_state.selected_op_label = "Union (L1 ∪ L2)"


def _set_slot(slot: str, automaton: Automaton) -> None:
    key = "automaton_a" if slot == "A" else "automaton_b"
    st.session_state[key] = automaton
    st.session_state.slot_versions[slot] += 1


def _get_slot(slot: str) -> Automaton:
    return st.session_state.automaton_a if slot == "A" else st.session_state.automaton_b


def _automaton_badge(auto: Automaton) -> str:
    kind = "DFA" if isinstance(auto, DFA) else ("ε-NFA" if auto.has_epsilon_transitions() else "NFA")
    return f"{auto.name} [{kind}, {len(auto.states)} states]"


def _navigate_to(page: str, lesson_key: Optional[str] = None, op_label: Optional[str] = None) -> None:
    st.session_state.nav_page = page
    if lesson_key is not None:
        st.session_state.selected_lesson = lesson_key
    if op_label is not None:
        st.session_state.selected_op_label = op_label


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

def render_sidebar() -> Tuple[str, str]:
    with st.sidebar:
        st.markdown("## 🔄 Automata Lab")
        st.caption("Regular Language Closure Simulator")

        selected_page = st.radio(
            "Navigation",
            NAV_PAGES,
            key="nav_page",
            label_visibility="collapsed",
        )

        st.divider()
        st.markdown("#### Active Workspace")
        st.markdown(f"**Slot A:** `{_automaton_badge(st.session_state.automaton_a)}`")
        st.markdown(f"**Slot B:** `{_automaton_badge(st.session_state.automaton_b)}`")
        if st.session_state.closure_result is not None:
            res: ClosureResult = st.session_state.closure_result
            st.markdown(f"**Last Result:** `{_automaton_badge(res.result_automaton)}`")

        st.divider()
        renderer_choice = st.selectbox(
            "Diagram Renderer",
            ["Graphviz (Recommended)", "Matplotlib Fallback"],
            index=0,
            help="Graphviz renders clean DOT state diagrams; Matplotlib provides an offline fallback.",
        )
        renderer = "graphviz" if renderer_choice.startswith("Graphviz") else "matplotlib"

    return selected_page, renderer


# ---------------------------------------------------------------------------
# Page 1: Home Dashboard
# ---------------------------------------------------------------------------

def page_home(renderer: str) -> None:
    st.markdown(
        """
        <div class="hero-banner">
            <div class="hero-badge">Automata Theory &amp; Formal Languages</div>
            <h1 style="margin:0 0 0.45rem 0;">Regular Language Closure Operations Simulator</h1>
            <p style="margin:0;color:#cbd5e1;font-size:1.02rem;line-height:1.55;">
                Build DFAs, NFAs, and ε-NFAs interactively, execute all 8 regular language closure
                constructions with rigorous mathematical proofs, inspect step-by-step string acceptance,
                and verify equivalence &amp; minimization in real time.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_intro, col_quick = st.columns([1.35, 1.0])
    with col_intro:
        st.markdown(
            """
            <div class="glass-card">
                <h4>What are Regular Languages?</h4>
                <p>
                    A language <strong>L ⊆ Σ*</strong> is <strong>regular</strong> if it is recognized by
                    a Deterministic Finite Automaton (DFA) or Nondeterministic Finite Automaton (NFA / ε-NFA)
                    defined as the 5-tuple <strong>M = (Q, Σ, δ, q₀, F)</strong>, or equivalently described by a
                    regular expression. Regular languages are closed under boolean, algebraic, and structural
                    operations—meaning applying any closure operation to regular languages always yields another
                    regular language.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_quick:
        st.markdown(
            """
            <div class="glass-card">
                <h4>Quick-Start Example Pairs</h4>
                <p>Load classic textbook automata into Slots A and B with one click, then jump straight into Closure Operations.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        q1, q2 = st.columns(2)
        if q1.button("Load L1 (Ends 0) & L2 (Even 1s)", use_container_width=True):
            _set_slot("A", get_preset_automaton("L1: Ends in 0 (DFA)"))
            _set_slot("B", get_preset_automaton("L2: Even # of 1s (DFA)"))
            st.success("Loaded L1 and L2 into Slots A & B!")
        if q2.button("Load 'Contains 01' & 'Even 0s'", use_container_width=True):
            _set_slot("A", get_preset_automaton("Contains substring 01 (NFA)"))
            _set_slot("B", get_preset_automaton("Even # of 0s (DFA)"))
            st.success("Loaded NFA & DFA into Slots A & B!")

        if st.button("Open Closure Operations Lab →", type="primary", use_container_width=True):
            _navigate_to("3. Closure Operations")
            st.rerun()

    st.subheader("All 8 Regular Language Closure Operations")
    op_items = [
        ("Union (L1 ∪ L2)", "union", "ε-NFA branching or Product DFA accepting L1 or L2."),
        ("Intersection (L1 ∩ L2)", "intersection", "Product DFA accepting strings in both L1 and L2."),
        ("Complement (L1')", "complement", "Complete DFA with inverted accepting states Q \\ F."),
        ("Difference (L1 - L2)", "difference", "Product construction for L1 ∩ L2'."),
        ("Concatenation (L1 · L2)", "concatenation", "ε-NFA linking F1 to q0_2 via ε-transitions."),
        ("Kleene Star (L*)", "kleene_star", "Zero or more repetitions with ε acceptance."),
        ("Kleene Plus (L+)", "kleene_plus", "One or more repetitions (no forced ε bypass)."),
        ("Reversal (L^R)", "reversal", "Reversed edges with new ε-start to old accepting states."),
    ]
    cols = st.columns(4)
    for idx, (label, key, desc) in enumerate(op_items):
        with cols[idx % 4]:
            st.markdown(
                f"""
                <div class="glass-card" style="min-height:132px;">
                    <h4>{label}</h4>
                    <p>{desc}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button(f"Simulate {label.split(' ')[0]}", key=f"home_op_{key}", use_container_width=True):
                _navigate_to("3. Closure Operations", lesson_key=key, op_label=label)
                st.rerun()

    st.subheader("Interactive Feature Modules")
    f1, f2, f3, f4 = st.columns(4)
    with f1:
        st.markdown('<div class="glass-card"><h4>🛠️ Automata Builder</h4><p>Custom states, alphabets, transition editor, JSON/CSV export, random DFA generator, &amp; Regex compiler.</p></div>', unsafe_allow_html=True)
    with f2:
        st.markdown('<div class="glass-card"><h4>🔬 Step-by-Step Simulator</h4><p>Trace DFA and ε-NFA execution token by token with ε-closure expansion and highlighted paths.</p></div>', unsafe_allow_html=True)
    with f3:
        st.markdown('<div class="glass-card"><h4>⚖️ Minimization &amp; Equivalence</h4><p>Subset construction, dead-state completion, partition refinement minimization, &amp; shortest counterexamples.</p></div>', unsafe_allow_html=True)
    with f4:
        st.markdown('<div class="glass-card"><h4>🎓 Learning &amp; Quiz</h4><p>Formal proofs, analogies, exam tips, common pitfalls, and a 10-question interactive quiz.</p></div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Page 2: Automata Builder
# ---------------------------------------------------------------------------

def _build_editor_df(auto: Automaton, states: List[str], alphabet: List[str], model_type: str) -> pd.DataFrame:
    cols = list(alphabet) + ([EPSILON] if model_type == "NFA" else [])
    rows = []
    for q in states:
        row: Dict[str, str] = {"State": q}
        if isinstance(auto, DFA):
            for sym in cols:
                if sym == EPSILON:
                    row[sym] = ""
                else:
                    row[sym] = auto.transitions.get(q, {}).get(sym, "")
        else:
            for sym in cols:
                dsts = sorted(auto.transitions.get(q, {}).get(sym, set()))
                row[sym] = ", ".join(dsts)
        rows.append(row)
    return pd.DataFrame(rows)


def page_builder(renderer: str) -> None:
    st.title("🛠️ Interactive Automata Builder")
    st.caption("Construct custom DFAs or NFAs, load presets, generate random DFAs, compile regexes, or minimize/convert automata.")

    slot = st.radio(
        "Target Automaton Slot",
        ["A", "B"],
        horizontal=True,
        format_func=lambda s: f"Automaton {s} ({_automaton_badge(_get_slot(s))})",
    )
    current = _get_slot(slot)
    ver = st.session_state.slot_versions[slot]

    # Top Quick Loaders: Presets, Random DFA, Regex Compiler, JSON Upload
    with st.expander("Quick Loaders: Presets, Random DFA, Regex Compiler, or JSON Import", expanded=False):
        t_preset, t_rand, t_regex, t_json = st.tabs(
            ["Load Preset", "Random DFA Generator", "Regex → ε-NFA", "Import JSON"]
        )
        with t_preset:
            p_name = st.selectbox("Choose a classic example", list_preset_names(), key=f"preset_pick_{slot}")
            if st.button(f"Load Preset into Slot {slot}", key=f"load_preset_btn_{slot}", type="primary"):
                _set_slot(slot, get_preset_automaton(p_name))
                st.success(f"Loaded '{p_name}' into Automaton {slot}.")
                st.rerun()

        with t_rand:
            rc1, rc2, rc3, rc4 = st.columns(4)
            r_states = rc1.number_input("States", min_value=2, max_value=8, value=4, key=f"rand_n_{slot}")
            r_alpha = rc2.text_input("Alphabet", value="0, 1", key=f"rand_a_{slot}")
            r_prob = rc3.slider("Accepting Prob", 0.1, 0.9, 0.4, key=f"rand_p_{slot}")
            r_seed = rc4.number_input("Seed (0=random)", min_value=0, max_value=99999, value=42, key=f"rand_s_{slot}")
            r_complete = st.checkbox("Complete DFA (no missing transitions)", value=True, key=f"rand_c_{slot}")
            if st.button(f"Generate Random DFA → Slot {slot}", key=f"gen_rand_{slot}", type="primary"):
                alpha_list = [a.strip() for a in r_alpha.split(",") if a.strip()]
                try:
                    rnd = generate_random_dfa(
                        num_states=int(r_states),
                        alphabet=alpha_list,
                        accepting_prob=float(r_prob),
                        complete=r_complete,
                        seed=None if r_seed == 0 else int(r_seed),
                        name=f"Random DFA #{r_seed}" if r_seed else "Random DFA",
                    )
                    _set_slot(slot, rnd)
                    st.success(f"Generated random DFA into Automaton {slot}!")
                    st.rerun()
                except AutomatonValidationError as exc:
                    st.error(str(exc))

        with t_regex:
            rx_pat = st.text_input("Regular Expression (use |, *, +, ?, (), ε)", value="(0|1)*01", key=f"rx_in_{slot}")
            rx_extra = st.text_input("Optional Extra Alphabet Symbols", value="0, 1", key=f"rx_ex_{slot}")
            if st.button(f"Compile Regex → ε-NFA into Slot {slot}", key=f"rx_btn_{slot}", type="primary"):
                try:
                    extras = [x.strip() for x in rx_extra.split(",") if x.strip()]
                    nfa = regex_to_nfa(rx_pat, extra_alphabet=extras)
                    _set_slot(slot, nfa)
                    st.success(f"Compiled '{rx_pat}' into ε-NFA in Slot {slot}.")
                    st.rerun()
                except AutomatonValidationError as exc:
                    st.error(str(exc))

        with t_json:
            uploaded = st.file_uploader("Upload Automaton JSON", type=["json"], key=f"json_up_{slot}")
            if uploaded is not None and st.button(f"Import JSON into Slot {slot}", key=f"json_imp_{slot}"):
                try:
                    data = json.loads(uploaded.read().decode("utf-8"))
                    auto_obj: Automaton = (
                        DFA.from_dict(data) if data.get("type", "DFA").upper() == "DFA" else NFA.from_dict(data)
                    )
                    _set_slot(slot, auto_obj)
                    st.success(f"Imported '{auto_obj.name}' into Slot {slot}.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Invalid JSON automaton file: {exc}")

    # Main Builder Form
    col_form, col_preview = st.columns([1.15, 1.0])

    with col_form:
        st.subheader(f"Edit Automaton {slot}")
        default_type = "DFA" if isinstance(current, DFA) else "NFA"
        model_type = st.radio(
            "Automaton Type",
            ["DFA", "NFA"],
            index=0 if default_type == "DFA" else 1,
            horizontal=True,
            key=f"type_{slot}_{ver}",
        )
        m_name = st.text_input("Automaton Name", value=current.name, key=f"name_{slot}_{ver}")
        m_desc = st.text_input("Description", value=current.description, key=f"desc_{slot}_{ver}")

        c_st, c_al = st.columns(2)
        states_raw = c_st.text_input(
            "States (comma-separated)",
            value=", ".join(current.sorted_states()),
            key=f"states_{slot}_{ver}",
        )
        alpha_raw = c_al.text_input(
            "Alphabet Symbols (comma-separated)",
            value=", ".join(current.sorted_alphabet()),
            key=f"alpha_{slot}_{ver}",
        )

        parsed_states = list(dict.fromkeys(s.strip() for s in states_raw.split(",") if s.strip()))
        parsed_alpha = list(
            dict.fromkeys(
                normalize_symbol(a)
                for a in alpha_raw.split(",")
                if a.strip() and normalize_symbol(a) != EPSILON
            )
        )

        if not parsed_states:
            st.error("Please enter at least one valid state name.")
            return
        if not parsed_alpha:
            st.error("Please enter at least one valid alphabet symbol.")
            return

        init_idx = parsed_states.index(current.initial_state) if current.initial_state in parsed_states else 0
        c_init, c_acc = st.columns(2)
        init_state = c_init.selectbox(
            "Initial State (q₀)",
            parsed_states,
            index=init_idx,
            key=f"init_{slot}_{ver}",
        )
        default_acc = [s for s in parsed_states if s in current.accepting_states]
        acc_states = c_acc.multiselect(
            "Accepting / Final States (F)",
            parsed_states,
            default=default_acc,
            key=f"acc_{slot}_{ver}",
        )

        st.markdown("#### Transition Table Editor")
        if model_type == "DFA":
            st.caption("Enter a single destination state name per cell (leave blank or ∅ for missing transition).")
        else:
            st.caption("Enter comma-separated target states per cell (e.g. `q0, q1`). Use the `ε` column for epsilon transitions.")

        base_df = _build_editor_df(current, parsed_states, parsed_alpha, model_type)
        edited_df = st.data_editor(
            base_df,
            use_container_width=True,
            hide_index=True,
            disabled=["State"],
            key=f"editor_{slot}_{ver}_{model_type}_{','.join(parsed_states)}_{','.join(parsed_alpha)}",
        )

        if st.button(f"Apply & Validate Automaton {slot}", type="primary", use_container_width=True):
            try:
                if model_type == "DFA":
                    dfa_trans: Dict[str, Dict[str, str]] = {q: {} for q in parsed_states}
                    for _, row in edited_df.iterrows():
                        src = str(row["State"]).strip()
                        for sym in parsed_alpha:
                            raw_val = str(row[sym]).strip() if pd.notna(row[sym]) else ""
                            if raw_val and raw_val != "∅":
                                if "," in raw_val:
                                    raise AutomatonValidationError(
                                        f"DFA cell ({src}, {sym}) has multiple targets '{raw_val}'. Switch to NFA or provide a single target."
                                    )
                                dfa_trans[src][sym] = raw_val
                    new_auto: Automaton = DFA(
                        states=set(parsed_states),
                        alphabet=set(parsed_alpha),
                        transitions=dfa_trans,
                        initial_state=init_state,
                        accepting_states=set(acc_states),
                        name=m_name.strip() or f"DFA {slot}",
                        description=m_desc.strip(),
                    )
                else:
                    nfa_trans: Dict[str, Dict[str, Set[str]]] = {q: {} for q in parsed_states}
                    cols = parsed_alpha + [EPSILON]
                    for _, row in edited_df.iterrows():
                        src = str(row["State"]).strip()
                        for sym in cols:
                            raw_val = str(row[sym]).strip() if pd.notna(row[sym]) else ""
                            if raw_val and raw_val != "∅":
                                targets = {t.strip() for t in raw_val.replace("{", "").replace("}", "").split(",") if t.strip()}
                                if targets:
                                    nfa_trans[src][sym] = targets
                    new_auto = NFA(
                        states=set(parsed_states),
                        alphabet=set(parsed_alpha),
                        transitions=nfa_trans,
                        initial_state=init_state,
                        accepting_states=set(acc_states),
                        name=m_name.strip() or f"NFA {slot}",
                        description=m_desc.strip(),
                    )
                _set_slot(slot, new_auto)
                st.success(f"Validated and saved '{new_auto.name}' into Automaton {slot}!")
                st.rerun()
            except AutomatonValidationError as exc:
                st.error(f"Validation Error: {exc}")

    with col_preview:
        render_automaton_panel(
            current,
            title=f"Live Preview: Automaton {slot}",
            renderer=renderer,
            key_prefix=f"builder_preview_{slot}",
        )

        st.markdown("#### Structural Transformations")
        b1, b2, b3 = st.columns(3)
        if isinstance(current, NFA):
            if b1.button("NFA → DFA", use_container_width=True, help="Subset construction"):
                sub = nfa_to_dfa(current)
                _set_slot(slot, sub.dfa)
                st.session_state[f"transform_log_{slot}"] = sub.steps_log
                st.rerun()
        else:
            if not current.is_complete():
                if b1.button("Complete DFA", use_container_width=True, help="Add dead state"):
                    _set_slot(slot, current.complete())
                    st.session_state[f"transform_log_{slot}"] = [
                        "Added DEAD state and routed all missing transitions to it."
                    ]
                    st.rerun()
            else:
                b1.button("Already Complete", disabled=True, use_container_width=True)

        if b2.button("Minimize DFA", use_container_width=True, help="Partition refinement"):
            min_res = minimize_dfa(current)
            _set_slot(slot, min_res.minimized_dfa)
            st.session_state[f"transform_log_{slot}"] = min_res.steps_log
            st.rerun()

        if b3.button("Copy A ↔ B", use_container_width=True):
            other = "B" if slot == "A" else "A"
            _set_slot(other, current.copy())
            st.success(f"Copied Slot {slot} to Slot {other}.")

        if f"transform_log_{slot}" in st.session_state:
            with st.expander("Last Transformation Log", expanded=True):
                for line in st.session_state[f"transform_log_{slot}"]:
                    st.markdown(f"- {line}")

    st.divider()
    st.subheader(f"Quick String Tester on Automaton {slot}")
    test_str = st.text_input(
        "Enter test string (leave empty for ε)",
        value="",
        key=f"builder_test_str_{slot}",
    )
    sim_res = simulate_automaton(current, test_str)
    render_simulation_trace(current, sim_res, renderer=renderer, key_prefix=f"builder_sim_{slot}")


# ---------------------------------------------------------------------------
# Page 3: Closure Operations
# ---------------------------------------------------------------------------

def _pick_automaton_source(label: str, default_source: str, key: str) -> Automaton:
    preset_names = list_preset_names()
    options = [
        f"Active Slot A — {_automaton_badge(st.session_state.automaton_a)}",
        f"Active Slot B — {_automaton_badge(st.session_state.automaton_b)}",
    ]
    if st.session_state.closure_result is not None:
        options.append(
            f"Last Closure Result — {_automaton_badge(st.session_state.closure_result.result_automaton)}"
        )
    options += [f"Preset: {p}" for p in preset_names]

    default_idx = 0 if default_source == "A" else (1 if len(options) > 1 else 0)
    choice = st.selectbox(label, options, index=default_idx, key=key)
    if choice.startswith("Active Slot A"):
        return st.session_state.automaton_a
    if choice.startswith("Active Slot B"):
        return st.session_state.automaton_b
    if choice.startswith("Last Closure Result") and st.session_state.closure_result is not None:
        return st.session_state.closure_result.result_automaton
    preset_key = choice.replace("Preset: ", "", 1)
    return get_preset_automaton(preset_key)


def page_closure(renderer: str) -> None:
    st.title("🔄 Regular Language Closure Operations")
    st.caption("Follow the 6-step workflow below to construct, visualize, understand, and test closure automata.")

    # Step 3 choice first determines whether Step 2 needs Automaton B
    st.markdown("### Step 1–3: Configure Operands & Operation")
    c_op, c_a, c_b = st.columns([1.0, 1.0, 1.0])

    with c_op:
        op_labels = list(OPERATION_OPTIONS.keys())
        default_op_idx = (
            op_labels.index(st.session_state.selected_op_label)
            if st.session_state.selected_op_label in op_labels
            else 0
        )
        op_label = st.selectbox(
            "Step 3: Select Closure Operation",
            op_labels,
            index=default_op_idx,
            key="closure_op_select",
        )
        op_key = OPERATION_OPTIONS[op_label]
        lesson = CLOSURE_LESSONS[op_key]

        union_method = "nfa"
        reachable_only = True
        if op_key == "union":
            union_method_lbl = st.radio(
                "Union Construction Method",
                ["ε-NFA Construction", "Product DFA Construction"],
                horizontal=False,
            )
            union_method = "nfa" if union_method_lbl.startswith("ε-NFA") else "product"
        if op_key in {"intersection", "difference"} or (op_key == "union" and union_method == "product"):
            reachable_only = st.checkbox("Include only reachable product states", value=True)

    with c_a:
        auto_a = _pick_automaton_source("Step 1: Select Automaton A", "A", "closure_src_a")
        st.caption(f"Selected A: `{_automaton_badge(auto_a)}`")

    with c_b:
        if lesson.arity == 2:
            auto_b: Optional[Automaton] = _pick_automaton_source("Step 2: Select Automaton B", "B", "closure_src_b")
            st.caption(f"Selected B: `{_automaton_badge(auto_b)}`")
        else:
            auto_b = None
            st.info(f"**{op_label}** is a unary operation—only Automaton A is required.")

    st.markdown("### Step 4: Execute Operation")
    if st.button("⚡ Execute Operation", type="primary", use_container_width=True):
        try:
            if op_key == "union":
                assert auto_b is not None
                res = union(auto_a, auto_b, method=union_method, reachable_only=reachable_only)
            elif op_key == "intersection":
                assert auto_b is not None
                res = intersection(auto_a, auto_b, reachable_only=reachable_only)
            elif op_key == "complement":
                res = complement(auto_a)
            elif op_key == "difference":
                assert auto_b is not None
                res = difference(auto_a, auto_b, reachable_only=reachable_only)
            elif op_key == "concatenation":
                assert auto_b is not None
                res = concatenation(auto_a, auto_b)
            elif op_key == "kleene_star":
                res = kleene_star(auto_a)
            elif op_key == "kleene_plus":
                res = kleene_plus(auto_a)
            elif op_key == "reversal":
                res = reversal(auto_a)
            else:
                raise ValueError(f"Unknown operation: {op_key}")
            st.session_state.closure_result = res
            st.session_state.selected_op_label = op_label
            st.session_state.selected_lesson = op_key
        except AutomatonValidationError as exc:
            st.error(f"Could not execute operation: {exc}")

    # Step 5 & 6: Display Results
    res: Optional[ClosureResult] = st.session_state.closure_result
    if res is None:
        st.info("Select your operands and click **Execute Operation** above to inspect the constructed automaton.")
        return

    st.divider()
    st.markdown(f"### Step 5: Resulting Automaton — {res.operation}")

    save_c1, save_c2, _ = st.columns([1, 1, 2])
    if save_c1.button("Save Result → Slot A", use_container_width=True):
        _set_slot("A", res.result_automaton.copy())
        st.success("Saved result to Automaton Slot A (ready for chained operations!).")
    if save_c2.button("Save Result → Slot B", use_container_width=True):
        _set_slot("B", res.result_automaton.copy())
        st.success("Saved result to Automaton Slot B.")

    col_res, col_math = st.columns([1.35, 1.0])
    with col_res:
        render_automaton_panel(
            res.result_automaton,
            title=res.result_automaton.name,
            renderer=renderer,
            key_prefix="closure_res_panel",
        )

    with col_math:
        op_lesson_key = next((k for lbl, k in OPERATION_OPTIONS.items() if lbl == res.operation), op_key)
        res_lesson = CLOSURE_LESSONS[op_lesson_key]

        st.markdown("#### Mathematical Principle")
        st.latex(res_lesson.notation)
        st.markdown(f"**Definition:** {res_lesson.simple_definition}")
        st.markdown(f"**Why Closed:** {res_lesson.why_closed}")

        st.markdown("#### Construction Log (Exact Steps Applied)")
        for step in res.steps_log:
            st.markdown(f"- {step}")

        if op_lesson_key == "complement":
            dead_added = res.metadata.get("dead_state_added", False)
            st.warning(
                "**Why DFA Completeness Matters:** "
                + (
                    "A DEAD state was materialized for missing transitions before flipping accepting states, "
                    "ensuring previously crashed strings are now accepted."
                    if dead_added
                    else "Your DFA was already complete (or converted via subset construction), so every (state, symbol) pair was well-defined before inverting F."
                )
            )
        elif op_lesson_key == "kleene_star":
            st.info(
                "**Why ε is Accepted:** The new initial state is itself in F, so on empty input ε "
                "the machine immediately halts in an accepting state (0 repetitions)."
            )
        elif op_lesson_key == "kleene_plus":
            st.info(
                "**Kleene Plus vs Kleene Star:** L+ requires ≥ 1 pass through L, whereas L* allows 0 passes. "
                "Thus ε ∈ L+ iff ε ∈ L, while ε ∈ L* always."
            )

    # Operand mini-previews
    with st.expander("View Input Operands (A & B)", expanded=False):
        if res.operand_b is not None:
            oa, ob = st.columns(2)
            with oa:
                render_automaton_panel(res.operand_a, title=f"Operand A: {res.operand_a.name}", renderer=renderer, show_downloads=False, key_prefix="op_a_prev")
            with ob:
                render_automaton_panel(res.operand_b, title=f"Operand B: {res.operand_b.name}", renderer=renderer, show_downloads=False, key_prefix="op_b_prev")
        else:
            render_automaton_panel(res.operand_a, title=f"Operand A: {res.operand_a.name}", renderer=renderer, show_downloads=False, key_prefix="op_a_only_prev")

    st.divider()
    st.markdown("### Step 6: Test Custom Strings Against Result & Operands")
    test_input = st.text_input(
        "Enter input string to test (leave empty for ε)",
        value="010",
        key="closure_test_input",
    )

    sim_res = simulate_automaton(res.result_automaton, test_input)
    sim_a = simulate_automaton(res.operand_a, test_input)
    if res.operand_b is not None:
        sim_b = simulate_automaton(res.operand_b, test_input)
        m1, m2, m3 = st.columns(3)
        m1.metric(f"A: {res.operand_a.name}", sim_a.status_label)
        m2.metric(f"B: {res.operand_b.name}", sim_b.status_label)
        m3.metric(f"Result: {res.result_automaton.name}", sim_res.status_label)
    else:
        m1, m2 = st.columns(2)
        m1.metric(f"A: {res.operand_a.name}", sim_a.status_label)
        m2.metric(f"Result: {res.result_automaton.name}", sim_res.status_label)

    render_simulation_trace(
        res.result_automaton,
        sim_res,
        renderer=renderer,
        key_prefix="closure_step_sim",
    )


# ---------------------------------------------------------------------------
# Page 4: String Simulator
# ---------------------------------------------------------------------------

def page_simulator(renderer: str) -> None:
    st.title("🔬 Interactive String Simulator & Regex Tester")
    st.caption("Run single-string step-by-step traces, batch tests across many strings, or compile regular expressions.")

    targets: Dict[str, Automaton] = {
        f"Automaton A: {st.session_state.automaton_a.name}": st.session_state.automaton_a,
        f"Automaton B: {st.session_state.automaton_b.name}": st.session_state.automaton_b,
    }
    if st.session_state.closure_result is not None:
        r_auto = st.session_state.closure_result.result_automaton
        targets[f"Last Closure Result: {r_auto.name}"] = r_auto

    selected_target_name = st.selectbox("Select Automaton to Simulate", list(targets.keys()))
    target_auto = targets[selected_target_name]

    tab_single, tab_batch, tab_regex = st.tabs(
        ["Step-by-Step Single String", "Batch String Tester", "Regular Expression Lab"]
    )

    with tab_single:
        s_in = st.text_input(
            "Input string (empty = ε)",
            value="0101",
            key="sim_single_input",
        )
        res = simulate_automaton(target_auto, s_in)
        render_simulation_trace(target_auto, res, renderer=renderer, key_prefix="sim_page")

    with tab_batch:
        c_left, c_right = st.columns([1.2, 1.0])
        with c_left:
            raw_lines = st.text_area(
                "Enter one string per line (use empty line or 'ε' for empty string)",
                value="\n0\n1\n00\n01\n10\n11\n010\n110\n0101",
                height=180,
            )
        with c_right:
            max_len = st.slider("Or auto-generate all strings up to length", 1, 4, 3)
            use_generated = st.checkbox("Use auto-generated Σ* strings", value=False)

        if use_generated:
            alpha = target_auto.sorted_alphabet()
            test_strings = [""]
            for l in range(1, max_len + 1):
                for tup in product(alpha, repeat=l):
                    sep = " " if any(len(a) > 1 for a in alpha) else ""
                    test_strings.append(sep.join(tup))
        else:
            test_strings = []
            for line in raw_lines.splitlines():
                cleaned = line.strip()
                test_strings.append("" if cleaned in {"", "ε", "eps", "λ"} else cleaned)

        batch_rows = batch_test(target_auto, test_strings)
        df_batch = pd.DataFrame(
            [
                {
                    "Input": r.display_input,
                    "Result": "❌ ERROR" if r.error else ("✅ ACCEPTED" if r.accepted else "❌ REJECTED"),
                    "Final State(s)": r.final_states,
                    "Steps": r.step_count,
                    "Error": r.error or "",
                }
                for r in batch_rows
            ]
        )
        st.dataframe(df_batch, use_container_width=True, hide_index=True)

    with tab_regex:
        st.markdown("Compile any regular expression into an **ε-NFA** (Thompson's construction), test strings, and check equivalence against the selected automaton.")
        rx = st.text_input("Regular Expression (`|`, `*`, `+`, `?`, `()`, `ε`)", value="(0|1)*0")
        rx_test = st.text_input("Test String on Regex", value="110")
        try:
            rx_nfa = regex_to_nfa(rx, extra_alphabet=target_auto.alphabet)
            col_rx1, col_rx2 = st.columns([1.2, 1.0])
            with col_rx1:
                render_automaton_panel(rx_nfa, title=f"Compiled ε-NFA for /{rx}/", renderer=renderer, key_prefix="rx_panel")
            with col_rx2:
                rx_sim = simulate_automaton(rx_nfa, rx_test)
                render_simulation_trace(rx_nfa, rx_sim, renderer=renderer, key_prefix="rx_sim")
                if st.button(f"Check Equivalence with '{target_auto.name}'", use_container_width=True):
                    eq = check_equivalence(rx_nfa, target_auto)
                    if eq.equivalent:
                        st.success(eq.summary)
                    else:
                        st.warning(eq.summary)
        except AutomatonValidationError as exc:
            st.error(f"Regex syntax error: {exc}")


# ---------------------------------------------------------------------------
# Page 5: Automata Comparison & Equivalence
# ---------------------------------------------------------------------------

def page_comparison(renderer: str) -> None:
    st.title("⚖️ Visual Automata Comparison & Equivalence")
    st.caption("Compare Automaton A, Automaton B, and the Resulting Automaton side-by-side, and prove or refute language equivalence.")

    auto_a = st.session_state.automaton_a
    auto_b = st.session_state.automaton_b
    res_obj: Optional[ClosureResult] = st.session_state.closure_result

    # Summary comparison table
    items: List[Tuple[str, Automaton]] = [("Automaton A", auto_a), ("Automaton B", auto_b)]
    if res_obj is not None:
        items.append((f"Result ({res_obj.operation})", res_obj.result_automaton))

    comp_rows = []
    for role, a in items:
        comp_rows.append(
            {
                "Role": role,
                "Name": a.name,
                "Type": "DFA" if isinstance(a, DFA) else ("ε-NFA" if a.has_epsilon_transitions() else "NFA"),
                "|Q| States": len(a.states),
                "Initial State": a.initial_state,
                "Accepting States": "{" + ", ".join(sorted(a.accepting_states)) + "}",
                "Alphabet Σ": "{" + ", ".join(a.sorted_alphabet()) + "}",
            }
        )
    st.dataframe(pd.DataFrame(comp_rows), use_container_width=True, hide_index=True)

    # Side-by-side visual panels
    cols = st.columns(len(items))
    for idx, (role, auto) in enumerate(items):
        with cols[idx]:
            render_automaton_panel(
                auto,
                title=role,
                renderer=renderer,
                key_prefix=f"cmp_panel_{idx}",
            )

    st.divider()
    st.subheader("Equivalence Checker (Product BFS & Distinguishable States)")
    st.caption("Tests whether L(A) = L(B) by searching reachable product states (q1, q2) for any pair where (q1 ∈ F_A) ≠ (q2 ∈ F_B).")

    if st.button("🔍 Check Equivalence: L(Automaton A) ≟ L(Automaton B)", type="primary", use_container_width=True):
        eq_res = check_equivalence(auto_a, auto_b)
        if eq_res.equivalent:
            st.success(eq_res.summary)
        else:
            st.error(eq_res.summary)
        with st.expander("Equivalence Verification Trace", expanded=True):
            for step in eq_res.steps_log:
                st.markdown(f"- {step}")
            st.markdown(f"**Reachable Product Pairs Explored ({len(eq_res.visited_pairs)}):** `{eq_res.visited_pairs}`")


# ---------------------------------------------------------------------------
# Page 6: Learning Center
# ---------------------------------------------------------------------------

def page_learning_center() -> None:
    st.title("🎓 Educational Learning Center")
    st.caption("Master every regular language closure property with formal definitions, analogies, worked examples, and exam tips.")

    lesson_keys = list(CLOSURE_LESSONS.keys())
    lesson_titles = {k: f"{CLOSURE_LESSONS[k].title}" for k in lesson_keys}
    default_idx = lesson_keys.index(st.session_state.selected_lesson) if st.session_state.selected_lesson in lesson_keys else 0

    chosen_key = st.selectbox(
        "Choose a Closure Operation Lesson",
        lesson_keys,
        index=default_idx,
        format_func=lambda k: f"{CLOSURE_LESSONS[k].title} ({k.replace('_', ' ').title()})",
    )
    st.session_state.selected_lesson = chosen_key
    lesson = CLOSURE_LESSONS[chosen_key]

    st.markdown(f"## {lesson.title}")
    st.latex(lesson.notation)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(
            f'<div class="glass-card"><h4>Simple Definition</h4><p>{lesson.simple_definition}</p></div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="glass-card"><h4>Real-Life Analogy</h4><p>{lesson.analogy}</p></div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="glass-card"><h4>Why Regular Languages Are Closed</h4><p>{lesson.why_closed}</p></div>',
            unsafe_allow_html=True,
        )

    with c2:
        st.markdown('<div class="glass-card"><h4>Step-by-Step Construction</h4></div>', unsafe_allow_html=True)
        for i, step in enumerate(lesson.construction_steps, start=1):
            st.markdown(f"**{i}.** {step}")

        st.markdown(
            f'<div class="glass-card" style="margin-top:0.8rem;"><h4>Worked Example</h4><p>{lesson.worked_example}</p></div>',
            unsafe_allow_html=True,
        )

    e1, e2 = st.columns(2)
    with e1:
        st.success("**Important Exam Points**\n" + "\n".join(f"- {pt}" for pt in lesson.exam_points))
    with e2:
        st.warning("**Common Mistakes to Avoid**\n" + "\n".join(f"- {m}" for m in lesson.common_mistakes))

    # Mini knowledge check matching this lesson's topic if available
    matching_qs = [q for q in QUIZ_BANK if lesson.title.split()[0].lower() in q.topic.lower()]
    if matching_qs:
        q = matching_qs[0]
        st.divider()
        st.markdown("#### Quick Check for This Topic")
        ans = st.radio(q.question, q.options, index=None, key=f"learn_q_{q.id}")
        if ans is not None:
            if q.options.index(ans) == q.correct_index:
                st.success(f"Correct! {q.explanation}")
            else:
                st.error(f"Not quite. {q.explanation}")


# ---------------------------------------------------------------------------
# Page 7: Quiz & Practice
# ---------------------------------------------------------------------------

def page_quiz() -> None:
    st.title("📝 Automata Theory Quiz & Practice")
    st.caption("Test your understanding of closure properties, DFA completeness, NFA constructions, and equivalence.")

    with st.form("closure_quiz_form"):
        answers: Dict[str, Optional[int]] = {}
        for idx, q in enumerate(QUIZ_BANK, start=1):
            st.markdown(f"**Q{idx} ({q.topic}):** {q.question}")
            choice = st.radio(
                f"Select answer for Q{idx}",
                q.options,
                index=None,
                key=f"quiz_{q.id}",
                label_visibility="collapsed",
            )
            answers[q.id] = q.options.index(choice) if choice is not None else None
            st.markdown("---")

        submitted = st.form_submit_button("Grade Quiz", type="primary", use_container_width=True)

    if submitted:
        score = 0
        total = len(QUIZ_BANK)
        for q in QUIZ_BANK:
            if answers[q.id] == q.correct_index:
                score += 1

        pct = int(round(100 * score / total))
        st.progress(score / total)
        if pct >= 80:
            st.success(f"Excellent! You scored **{score}/{total} ({pct}%)**.")
        elif pct >= 50:
            st.info(f"Good effort! You scored **{score}/{total} ({pct}%)**. Review the explanations below.")
        else:
            st.warning(f"You scored **{score}/{total} ({pct}%)**. Visit the Learning Center and retry!")

        for idx, q in enumerate(QUIZ_BANK, start=1):
            picked = answers[q.id]
            if picked == q.correct_index:
                st.success(f"**Q{idx} — Correct:** {q.explanation}")
            else:
                correct_txt = q.options[q.correct_index]
                st.error(
                    f"**Q{idx} — Incorrect** (Correct answer: *{correct_txt}*)\n\n{q.explanation}"
                )


# ---------------------------------------------------------------------------
# Page 8: About Project
# ---------------------------------------------------------------------------

def page_about() -> None:
    st.title("ℹ️ About the Project")
    st.markdown(
        """
        <div class="glass-card">
            <h4>Regular Language Closure Operations Simulator</h4>
            <p>
                An academic software engineering and Automata Theory educational platform demonstrating
                how finite automata constructively prove that the class of regular languages is closed
                under Union, Intersection, Complement, Difference, Concatenation, Kleene Star,
                Kleene Plus, and Reversal.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(
            """
            #### Architecture & Modules
            - `automata/models.py`: Shared symbols (`ε`), validation exceptions, tokenization, and execution trace dataclasses.
            - `automata/dfa.py`: DFA model, validation, implicit/explicit dead states, completion, JSON/CSV serialization, and random DFA generator.
            - `automata/nfa.py`: NFA & ε-NFA model, `ε`-closure BFS, move sets, and concrete accepting-path reconstruction.
            - `automata/conversion.py`: Subset construction (NFA → DFA) and alphabet-aligned DFA completion.
            - `automata/closure.py`: All 8 closure constructions with collision-free state renaming.
            - `automata/minimization.py`: Partition refinement DFA minimization.
            - `automata/equivalence.py`: Product-BFS equivalence verification with shortest counterexamples.
            - `automata/simulator.py`: Unified trace engine, batch tester, and Thompson's regex-to-NFA compiler.
            """
        )
    with c2:
        st.markdown(
            """
            #### Professor Demo Walkthrough
            1. Open **Home Dashboard** and load the classic `L1 (Ends in 0)` and `L2 (Even # of 1s)` pair.
            2. Visit **Closure Operations**, run **Intersection**, inspect the `(q1, q2)` product states, and test `'110'` vs `'10'`.
            3. Run **Complement** on `Starts with 01 (Partial DFA)` to demonstrate why materializing the `DEAD` state is essential.
            4. Run **Kleene Star** and **Kleene Plus** on the same machine to visually contrast `ε` acceptance.
            5. Use **Automata Builder** to minimize a DFA or convert an NFA via subset construction, then prove language equality in **Automata Comparison**.
            """
        )


# ---------------------------------------------------------------------------
# Main Entrypoint
# ---------------------------------------------------------------------------

def main() -> None:
    _init_session_state()
    inject_custom_css()
    page, renderer = render_sidebar()

    if page == NAV_PAGES[0]:
        page_home(renderer)
    elif page == NAV_PAGES[1]:
        page_builder(renderer)
    elif page == NAV_PAGES[2]:
        page_closure(renderer)
    elif page == NAV_PAGES[3]:
        page_simulator(renderer)
    elif page == NAV_PAGES[4]:
        page_comparison(renderer)
    elif page == NAV_PAGES[5]:
        page_learning_center()
    elif page == NAV_PAGES[6]:
        page_quiz()
    elif page == NAV_PAGES[7]:
        page_about()


if __name__ == "__main__":
    main()

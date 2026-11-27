"""Comprehensive educational lessons and quiz questions for all 8 closure operations."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class ClosureLesson:
    """Structured pedagogical explanation for a regular language closure operation."""

    key: str
    title: str
    notation: str
    arity: int  # 1 for unary, 2 for binary
    simple_definition: str
    analogy: str
    construction_steps: List[str]
    worked_example: str
    exam_points: List[str]
    common_mistakes: List[str]
    why_closed: str


@dataclass(frozen=True)
class QuizQuestion:
    """Multiple-choice Automata Theory quiz question with explanation."""

    id: str
    topic: str
    question: str
    options: List[str]
    correct_index: int
    explanation: str


CLOSURE_LESSONS: Dict[str, ClosureLesson] = {
    "union": ClosureLesson(
        key="union",
        title="Union",
        notation=r"L_1 \cup L_2 = \{ w \mid w \in L_1 \text{ or } w \in L_2 \}",
        arity=2,
        simple_definition=(
            "The union of two regular languages L1 and L2 contains every string that "
            "belongs to L1, L2, or both."
        ),
        analogy=(
            "Think of a building with two valid keycard scanners at the entrance: "
            "if your badge opens Door A OR Door B, you are allowed inside."
        ),
        construction_steps=[
            "Rename states of A and B so their state sets Q1 and Q2 are disjoint.",
            "Create a brand-new initial state q_start.",
            "Add ε-transitions q_start —ε→ q0_A and q_start —ε→ q0_B.",
            "Keep all transitions of A and B unchanged.",
            "Set the accepting states to F = F1 ∪ F2 (or use Product DFA with F = {(q1,q2) | q1∈F1 or q2∈F2}).",
        ],
        worked_example=(
            "Let L1 = strings ending in 0 and L2 = strings with an even number of 1s. "
            "String '10' ends in 0 (in L1) so it is accepted via the top ε-branch; "
            "'11' has 2 ones (in L2) so it is accepted via the bottom ε-branch; "
            "'1' is in neither language and is rejected."
        ),
        exam_points=[
            "Both ε-NFA construction (O(|Q1|+|Q2|) states) and DFA product construction (O(|Q1|·|Q2|) states) prove closure.",
            "In product construction for union, a state (q1, q2) is accepting if q1 ∈ F1 OR q2 ∈ F2.",
            "Union is commutative and associative: L1 ∪ L2 = L2 ∪ L1.",
        ],
        common_mistakes=[
            "Forgetting to make state names disjoint before merging two automata.",
            "Connecting old initial state directly without a new start state—which fails if q0_A or q0_B has incoming edges!",
            "Requiring both q1 ∈ F1 AND q2 ∈ F2 in product construction (that is intersection, not union).",
        ],
        why_closed=(
            "Because we can explicitly construct a valid finite automaton (either an ε-NFA "
            "with a branching ε-start or a finite product DFA) that recognizes L1 ∪ L2, "
            "the resulting language is guaranteed to be regular."
        ),
    ),
    "intersection": ClosureLesson(
        key="intersection",
        title="Intersection",
        notation=r"L_1 \cap L_2 = \{ w \mid w \in L_1 \text{ and } w \in L_2 \}",
        arity=2,
        simple_definition=(
            "The intersection of L1 and L2 contains only the strings that satisfy "
            "BOTH language specifications simultaneously."
        ),
        analogy=(
            "Imagine two security checkpoints in parallel on the same input tape: "
            "both Guard A and Guard B read every symbol simultaneously, and you pass "
            "only if both guards give a thumbs-up at the end."
        ),
        construction_steps=[
            "Convert A and B into complete DFAs over the unified alphabet Σ = Σ1 ∪ Σ2.",
            "Create product states Q = Q1 × Q2 written as pairs (q1, q2).",
            "Set the initial state to (q0_1, q0_2).",
            "Define δ((q1, q2), a) = (δ1(q1, a), δ2(q2, a)) for every symbol a ∈ Σ.",
            "Set accepting states F = { (q1, q2) | q1 ∈ F1 AND q2 ∈ F2 }.",
        ],
        worked_example=(
            "Let L1 = strings ending in 0 and L2 = strings with an even number of 1s. "
            "String '110' ends in 0 AND has two 1s, so product state lands in (q1, p0) ∈ F1×F2 → ACCEPTED. "
            "String '10' ends in 0 (q1 ∈ F1) but has one 1 (p1 ∉ F2) → REJECTED."
        ),
        exam_points=[
            "Product DFA has at most |Q1| × |Q2| states (often fewer reachable states).",
            "Alternatively proved via De Morgan's Law: L1 ∩ L2 = (L1' ∪ L2')', since regular languages are closed under union and complement.",
            "Both input DFAs should be complete over Σ1 ∪ Σ2 so missing transitions don't break pair tracking.",
        ],
        common_mistakes=[
            "Trying to intersect two NFAs directly using product states without handling ε-transitions properly (converting to complete DFAs first is clean and safe).",
            "Using OR instead of AND for accepting states.",
            "Forgetting dead states when one DFA is partial.",
        ],
        why_closed=(
            "The Cartesian product Q1 × Q2 of two finite sets is still finite, and "
            "tracking both DFA states in parallel requires only finite memory—producing a valid DFA for L1 ∩ L2."
        ),
    ),
    "complement": ClosureLesson(
        key="complement",
        title="Complement",
        notation=r"\overline{L} = L' = \Sigma^* \setminus L = \{ w \in \Sigma^* \mid w \notin L \}",
        arity=1,
        simple_definition=(
            "The complement of a language L over alphabet Σ contains every string over Σ "
            "that is NOT accepted by L."
        ),
        analogy=(
            "Like inverting a photo negative or flipping every 'Pass' stamp to 'Fail' "
            "and every 'Fail' stamp to 'Pass'—provided every possible path actually reaches a stamp!"
        ),
        construction_steps=[
            "If the input is an NFA, first convert it to an equivalent DFA via subset construction.",
            "Ensure the DFA is COMPLETE: if any transition δ(q, a) is missing, add a non-accepting DEAD state and route missing transitions to it.",
            "Keep states Q, alphabet Σ, transitions δ, and initial state q0 identical.",
            "Flip accepting and non-accepting states: F' = Q \\ F.",
        ],
        worked_example=(
            "For L1 = strings over {0,1} ending in 0 (states q0 non-accepting, q1 accepting): "
            "flipping F = {q1} to F' = {q0} yields strings that do NOT end in 0 (i.e., ε or strings ending in 1)."
        ),
        exam_points=[
            "DFA completeness is MANDATORY! In a partial DFA, missing transitions implicitly reject; flipping states without materializing the DEAD state fails to accept rejected-by-crash strings.",
            "Never complement an NFA by simply flipping its accepting states! An NFA can have multiple paths for the same string (one accepting, one non-accepting).",
            "Double complement returns the original language: (L')' = L.",
        ],
        common_mistakes=[
            "Flipping accepting states on an NFA directly (WRONG because acceptance is existential: ∃ accepting path, not ∀).",
            "Flipping states on a partial DFA without adding a dead state first.",
            "Forgetting that ε ∈ Σ* is included in L' whenever ε ∉ L.",
        ],
        why_closed=(
            "Every regular language has a complete DFA. Inverting F to Q \\ F on a complete DFA "
            "produces another complete DFA that accepts a string iff the original DFA ended in Q \\ F."
        ),
    ),
    "difference": ClosureLesson(
        key="difference",
        title="Set Difference",
        notation=r"L_1 - L_2 = L_1 \setminus L_2 = L_1 \cap \overline{L_2}",
        arity=2,
        simple_definition=(
            "The difference L1 - L2 contains all strings that are in L1 but NOT in L2."
        ),
        analogy=(
            "Filtering an email inbox: show every message that matches Filter A (important) "
            "AND does NOT match Filter B (already archived)."
        ),
        construction_steps=[
            "Align both L1 and L2 to complete DFAs over the unified alphabet Σ = Σ1 ∪ Σ2.",
            "Take the complement of the complete DFA for L2 to obtain L2'.",
            "Construct the product DFA of L1 and L2' (equivalent to accepting (q1, q2) iff q1 ∈ F1 and q2 ∉ F2).",
        ],
        worked_example=(
            "If L1 = ends in 0 and L2 = even number of 1s, then L1 - L2 accepts strings "
            "ending in 0 that have an ODD number of 1s (e.g., '10' is accepted, '110' is rejected)."
        ),
        exam_points=[
            "Difference is NOT commutative: L1 - L2 ≠ L2 - L1 in general.",
            "Closed because regular languages are closed under both complement and intersection.",
            "Symmetric difference (L1 Δ L2 = (L1 - L2) ∪ (L2 - L1)) is also closed for the same reason.",
        ],
        common_mistakes=[
            "Completing L2 only over Σ2 instead of Σ1 ∪ Σ2 before taking L2' when alphabets differ.",
            "Assuming L1 - L2 equals L2 - L1.",
        ],
        why_closed=(
            "Because L1 - L2 = L1 ∩ L2', and regular languages are closed under complement "
            "and intersection, L1 - L2 is immediately guaranteed to be regular."
        ),
    ),
    "concatenation": ClosureLesson(
        key="concatenation",
        title="Concatenation",
        notation=r"L_1 \cdot L_2 = \{ xy \mid x \in L_1 \text{ and } y \in L_2 \}",
        arity=2,
        simple_definition=(
            "Concatenation joins each string from L1 directly before each string from L2."
        ),
        analogy=(
            "An assembly line with two stages: Station 1 processes the prefix of a string; "
            "as soon as Station 1 reaches an accepting state, a zero-cost conveyor belt (ε) "
            "can hand the remaining suffix to Station 2."
        ),
        construction_steps=[
            "Convert A and B to NFAs with disjoint state sets Q1 and Q2.",
            "Keep A's initial state q0_1 as the new initial state.",
            "Add an ε-transition from every accepting state f ∈ F1 to B's initial state q0_2.",
            "Remove accepting status from F1; set the new accepting states to F2 only.",
        ],
        worked_example=(
            "If L1 = {0} and L2 = strings ending in 1, then L1 · L2 = strings starting with 0 "
            "and ending with 1 (length ≥ 2). After reading '0', A reaches its accepting state "
            "and jumps via ε to B's start state to match the suffix."
        ),
        exam_points=[
            "Non-determinism (ε-NFA) is key: the automaton doesn't know in advance where x ends and y begins, so it guesses via ε.",
            "If L1 = ∅ or L2 = ∅, then L1 · L2 = ∅.",
            "Why must F1 stop being accepting? Otherwise strings in L1 alone (without L2) would falsely be accepted!",
        ],
        common_mistakes=[
            "Keeping F1 in the final accepting set F = F1 ∪ F2 (wrong unless ε ∈ L2, which is already handled by ε-closure into F2!).",
            "Trying to merge F1 directly into q0_2 without an ε-transition—which breaks if q0_2 has incoming loops.",
        ],
        why_closed=(
            "Adding ε-transitions from F1 to q0_2 builds a finite ε-NFA for L1 · L2, "
            "and every ε-NFA can be converted to an equivalent DFA."
        ),
    ),
    "kleene_star": ClosureLesson(
        key="kleene_star",
        title="Kleene Star",
        notation=r"L^* = \bigcup_{k=0}^{\infty} L^k = \{\varepsilon\} \cup L \cup L^2 \cup L^3 \cup \dots",
        arity=1,
        simple_definition=(
            "Kleene Star repeats strings from L zero or more times. Notably, the empty string ε "
            "is ALWAYS in L*, even if L is the empty language ∅."
        ),
        analogy=(
            "A repeatable track with a bypass lane at the entrance: you can skip the track "
            "completely (0 laps = ε), or run 1, 2, or as many laps as you like by looping "
            "from the finish line back to the start."
        ),
        construction_steps=[
            "Convert A to an NFA.",
            "Create a brand-new state q_star that is BOTH the new initial state AND an accepting state.",
            "Add an ε-transition q_star —ε→ q0_A to enter the machine.",
            "Add an ε-transition f —ε→ q0_A from every old accepting state f ∈ F_A to allow repetition.",
            "Set F_new = F_A ∪ {q_star}.",
        ],
        worked_example=(
            "For L = {'01'}, L* = {ε, '01', '0101', '010101', ...}. "
            "On input ε, the automaton starts at q_star ∈ F_new and immediately accepts. "
            "On '0101', it traverses q_star —ε→ q0 —0→ q1 —1→ q2 —ε→ q0 —0→ q1 —1→ q2."
        ),
        exam_points=[
            "Why add a NEW initial state instead of just making q0_A accepting? Because q0_A might have incoming edges inside A that could accidentally accept non-L strings if q0_A became accepting!",
            "∅* = {ε} (always contains the empty string!).",
            "Kleene star is idempotent: (L*)* = L*.",
        ],
        common_mistakes=[
            "Making the original initial state q0_A accepting instead of adding a new q_star (classic exam bug when q0_A has incoming transitions!).",
            "Forgetting that ∅* = {ε}, not ∅.",
        ],
        why_closed=(
            "Adding one fresh state and finitely many ε-transitions yields a valid finite ε-NFA "
            "for L*, proving regularity."
        ),
    ),
    "kleene_plus": ClosureLesson(
        key="kleene_plus",
        title="Kleene Plus",
        notation=r"L^+ = \bigcup_{k=1}^{\infty} L^k = L \cdot L^* = L \cup L^2 \cup L^3 \cup \dots",
        arity=1,
        simple_definition=(
            "Kleene Plus repeats strings from L ONE or more times. Unlike Kleene Star, "
            "ε is in L+ if and only if ε was already in L."
        ),
        analogy=(
            "A lap counter that requires you to complete at least one full lap around the track "
            "before you can exit—no free bypass at the start!"
        ),
        construction_steps=[
            "Start with NFA A (initial state q0_A, accepting states F_A).",
            "Keep q0_A as the initial state and F_A as the accepting states (do NOT force ε acceptance).",
            "For every accepting state f ∈ F_A, add an ε-transition f —ε→ q0_A to loop back for another repetition.",
        ],
        worked_example=(
            "For L = {'01'}, L+ = {'01', '0101', '010101', ...}. "
            "Empty string ε is REJECTED because q0 is not accepting; '01' is ACCEPTED; "
            "'0101' loops back from q2 —ε→ q0 after the first '01' and accepts."
        ),
        exam_points=[
            "Key difference from L*: L* = L+ ∪ {ε}, and L+ = L · L*.",
            "If ε ∈ L, then L+ = L*. If ε ∉ L, then L+ = L* \\ {ε}.",
            "If L = ∅, then L+ = ∅ (unlike ∅* = {ε}).",
        ],
        common_mistakes=[
            "Assuming ε is never in L+: if ε ∈ L already, then ε IS in L+!",
            "Confusing L+ with L* on the empty language ∅.",
        ],
        why_closed=(
            "Since L+ = L · L* (and also constructible directly by adding ε-loops f —ε→ q0_A), "
            "closure follows from concatenation and Kleene star."
        ),
    ),
    "reversal": ClosureLesson(
        key="reversal",
        title="Reversal",
        notation=r"L^R = \{ w^R \mid w \in L \}",
        arity=1,
        simple_definition=(
            "The reversal L^R contains the mirror-image (backwards spelling) of every string in L."
        ),
        analogy=(
            "Walking through a maze from the exit back to the entrance, reading all directional "
            "signposts in reverse order."
        ),
        construction_steps=[
            "Convert the automaton into an NFA.",
            "Reverse the direction of every transition arrow: u —a→ v becomes v —a→ u.",
            "Create a new initial state q_rev and add ε-transitions q_rev —ε→ f for every old accepting state f ∈ F.",
            "Set the new accepting set to just the original initial state: F_new = {q0}.",
        ],
        worked_example=(
            "If L = strings starting with '01', then L^R = strings ending with '10'. "
            "Reading '110' backwards matches '011' (which starts with '01'), so '110' ∈ L^R."
        ),
        exam_points=[
            "Reversing a DFA almost always produces an NFA (a state may have multiple incoming '0' edges that become multiple outgoing '0' edges, plus multiple accepting states).",
            "If F = ∅, q_rev has no ε-transitions, so L^R = ∅.",
            "Double reversal restores the language: (L^R)^R = L.",
        ],
        common_mistakes=[
            "Trying to reverse a DFA and assuming the result is still a DFA.",
            "Forgetting to handle multiple old accepting states via a new start state with ε-transitions.",
        ],
        why_closed=(
            "Reversing all edges and swapping the roles of start and accepting states via one new "
            "ε-start state produces a valid finite ε-NFA for L^R."
        ),
    ),
}


QUIZ_BANK: List[QuizQuestion] = [
    QuizQuestion(
        id="q1",
        topic="Complement",
        question="Why must a DFA be complete before flipping accepting and non-accepting states to form its complement?",
        options=[
            "Because incomplete DFAs implicitly reject missing transitions; flipping states without adding a dead state fails to accept those strings.",
            "Because NFAs have fewer states than DFAs.",
            "Because complete DFAs always have an even number of states.",
            "Completeness is optional; flipping states on any partial DFA already works.",
        ],
        correct_index=0,
        explanation=(
            "In a partial DFA, a missing transition δ(q, a) causes an implicit crash/rejection. "
            "The complement must ACCEPT all strings rejected by L. Adding a non-accepting DEAD state "
            "and routing missing edges to it ensures DEAD becomes accepting after inversion."
        ),
    ),
    QuizQuestion(
        id="q2",
        topic="Complement & NFAs",
        question="What happens if you try to complement an NFA by simply flipping its accepting and non-accepting states?",
        options=[
            "It always works just like a DFA.",
            "It fails because an NFA accepts if AT LEAST ONE path reaches F, so a string could have both an accepting and a non-accepting path.",
            "It produces the reversal L^R instead.",
            "It removes all epsilon transitions automatically.",
        ],
        correct_index=1,
        explanation=(
            "NFA acceptance is existential: w ∈ L(N) iff at least one computation path ends in F. "
            "If you just flip F to Q\\F, a string with one path ending in F and another ending outside F "
            "would be accepted by BOTH machines!"
        ),
    ),
    QuizQuestion(
        id="q3",
        topic="Kleene Star",
        question="What is ∅* (the Kleene Star of the empty language)?",
        options=[
            "∅ (the empty language)",
            "{ε} (the language containing only the empty string)",
            "Σ* (all possible strings)",
            "Undefined",
        ],
        correct_index=1,
        explanation=(
            "By definition, L* = L^0 ∪ L^1 ∪ L^2 ∪ ..., and L^0 = {ε} for ANY language L, including L = ∅. "
            "In our ε-NFA construction, the new initial state q_star is also accepting, so ε is accepted."
        ),
    ),
    QuizQuestion(
        id="q4",
        topic="Kleene Star vs Plus",
        question="When does L+ equal L*?",
        options=[
            "Never; L+ is always strictly smaller than L*.",
            "Always, for every language L.",
            "If and only if ε ∈ L.",
            "If and only if L is finite.",
        ],
        correct_index=2,
        explanation=(
            "L* = L+ ∪ {ε}. If ε is already in L, then ε ∈ L^1 ⊆ L+, so L+ already contains ε and L+ = L*."
        ),
    ),
    QuizQuestion(
        id="q5",
        topic="Intersection",
        question="In the product DFA for L1 ∩ L2, when is a product state (q1, q2) marked as accepting?",
        options=[
            "When q1 ∈ F1 OR q2 ∈ F2",
            "When q1 ∈ F1 AND q2 ∈ F2",
            "When q1 ∈ F1 AND q2 ∉ F2",
            "When q1 = q2",
        ],
        correct_index=1,
        explanation=(
            "Intersection requires membership in both L1 and L2 simultaneously, so both component states "
            "must be accepting: F = F1 × F2."
        ),
    ),
    QuizQuestion(
        id="q6",
        topic="Difference",
        question="In the product DFA for L1 - L2, which condition defines accepting states (q1, q2)?",
        options=[
            "q1 ∈ F1 and q2 ∉ F2",
            "q1 ∉ F1 and q2 ∈ F2",
            "q1 ∈ F1 or q2 ∉ F2",
            "q1 ∉ F1 and q2 ∉ F2",
        ],
        correct_index=0,
        explanation=(
            "L1 - L2 = L1 ∩ L2'. A string must be accepted by L1 (q1 ∈ F1) and rejected by L2 (q2 ∉ F2)."
        ),
    ),
    QuizQuestion(
        id="q7",
        topic="Concatenation",
        question="In the standard ε-NFA construction for L1 · L2, which states are accepting in the resulting automaton?",
        options=[
            "F1 ∪ F2",
            "F1 only",
            "F2 only",
            "F1 × F2",
        ],
        correct_index=2,
        explanation=(
            "After reading the prefix in L1 and reaching F1, ε-transitions jump to q0_2 to read the suffix in L2. "
            "Only F2 remains accepting so prefixes in L1 alone aren't falsely accepted (unless ε ∈ L2, in which case ε-closure reaches F2)."
        ),
    ),
    QuizQuestion(
        id="q8",
        topic="Reversal",
        question="If DFA M has 1 initial state and 3 accepting states, what kind of automaton is produced directly by reversing all transitions of M?",
        options=[
            "Always a complete DFA",
            "An NFA / ε-NFA (because multiple states may become start candidates and reversed edges can become nondeterministic)",
            "A Turing machine",
            "A context-free grammar only",
        ],
        correct_index=1,
        explanation=(
            "Reversing edges often creates multiple outgoing transitions for the same symbol from a state, "
            "and the 3 old accepting states require a new start state with 3 ε-transitions—yielding an ε-NFA."
        ),
    ),
    QuizQuestion(
        id="q9",
        topic="Kleene Star Construction",
        question="Why does Sipser's ε-NFA construction for L* add a NEW start state q_star instead of simply adding q0 to F?",
        options=[
            "To reduce the total number of states",
            "Because if q0 has incoming edges inside the original automaton, making q0 accepting could falsely accept prefixes not in L*",
            "Because DFAs cannot have initial states in F",
            "Only for aesthetic reasons in Graphviz diagrams",
        ],
        correct_index=1,
        explanation=(
            "If q0 has incoming transitions on some symbols (e.g. a loop back to q0 on '0' before reaching F), "
            "making q0 accepting would accept strings that never completed a full path to F!"
        ),
    ),
    QuizQuestion(
        id="q10",
        topic="Equivalence",
        question="How can we algorithmically test whether two DFAs D1 and D2 accept the exact same regular language?",
        options=[
            "Test 100 random strings and compare results.",
            "Check if they have the same number of states.",
            "Run BFS on the product automaton (D1 × D2) to see if any reachable pair (q1, q2) has (q1 ∈ F1) ≠ (q2 ∈ F2).",
            "Compare their initial state names.",
        ],
        correct_index=2,
        explanation=(
            "Exploring reachable states of D1 × D2 (or testing emptiness of symmetric difference (L1 - L2) ∪ (L2 - L1)) "
            "is a decidable, exact algorithm—and BFS even finds a shortest counterexample if they differ!"
        ),
    ),
]

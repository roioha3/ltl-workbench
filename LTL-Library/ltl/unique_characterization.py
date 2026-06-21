"""
Unique-characterization sample construction for LTL formulas.

Based on: "Characterizing LTL Formulas by Examples".

Two-layer status system
-----------------------
TheoremStatus  — what the paper proves at the fragment level:
  ADMITS         : fragment provably admits unique characterizations
  DOES_NOT_ADMIT : fragment provably does not admit (class-level result)
  UNKNOWN        : no theorem in the current implementation covers this case

ConstructionStatus — what the implementation does:
  CONSTRUCTED      : sample built and validated
  NOT_IMPLEMENTED  : theorem says ADMITS but no construction coded yet
  UNSUPPORTED      : theorem says DOES_NOT_ADMIT or UNKNOWN; no sample possible
  FAILED           : construction attempted but failed

UCStatus (legacy) is derived from the two above for backward compatibility.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from enum import Enum
from typing import Literal

from .formula import (
    Formula, Atom, Top, Bottom,
    Not, And, Or, Implies,
    Next, Future, Strict_Future, Global, Strict_Global,
)
from .fragment import (
    Fragment, Operator,
    EXTENDED_MONOTONE_TRANSFINITE_FRAGMENT, MONOTONE_TRANSFINITE_FRAGMENT,
    in_fragment, operators_of,
    finite_fragment_admits_characterizations, omega_fragment_admits_characterizations,
    F, FS, AND, OR, NOT, TOP, BOTTOM, X, G, GS, U, RELEASE, ATOM,
)


# ---------------------------------------------------------------------------
# Status enums
# ---------------------------------------------------------------------------

class TheoremStatus(Enum):
    ADMITS = "admits"
    DOES_NOT_ADMIT = "does_not_admit"
    UNKNOWN = "unknown"


class ConstructionStatus(Enum):
    CONSTRUCTED = "constructed"
    NOT_IMPLEMENTED = "not_implemented"
    UNSUPPORTED = "unsupported"
    FAILED = "failed"


class UCStatus(Enum):
    CHARACTERIZABLE_AND_CONSTRUCTED = "characterizable_and_constructed"
    FRAGMENT_ADMITS_BUT_CONSTRUCTION_NOT_IMPLEMENTED = "fragment_admits_but_construction_not_implemented"
    FRAGMENT_DOES_NOT_ADMIT = "fragment_does_not_admit"
    UNSUPPORTED = "unsupported"
    UNKNOWN = "unknown"


class ExampleDomain(Enum):
    FINITE = "finite"
    OMEGA = "omega"
    TRANSFINITE = "transfinite"
    SCHEMATIC_FINITE = "schematic_finite"


class PruningMode(Enum):
    """
    Deprecated. Kept only for backward compatibility with callers that
    adopted this enum; prefer the plain `prune_examples: bool` parameter on
    `unique_characterization` / `transfinite_characterization`.

    The website never prunes positive examples: the canonical positive
    sample produced by the paper's E_can construction is always returned
    unchanged. Only negative examples are ever pruned (to their
    homomorphism-maximal elements under ordinary homomorphism).

    NONE                  : maps to prune_examples=False (no pruning).
    NEGATIVE_ONLY          : maps to prune_examples=True (prune negatives only).
    POSITIVE_AND_NEGATIVE  : deprecated; no longer prunes positive examples.
                              Mapped to prune_examples=True (negative-only)
                              for backward compatibility, with a
                              DeprecationWarning.
    """
    NONE = "none"
    NEGATIVE_ONLY = "negative_only"
    POSITIVE_AND_NEGATIVE = "positive_and_negative"


# ---------------------------------------------------------------------------
# Result dataclass
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class LabeledExample:
    example: object
    label: Literal["+", "-"]

    def __str__(self) -> str:
        return f"({self.example}, {self.label})"


def _derive_uc_status(
    theorem: TheoremStatus,
    construction: ConstructionStatus,
) -> UCStatus:
    if theorem == TheoremStatus.ADMITS:
        if construction == ConstructionStatus.CONSTRUCTED:
            return UCStatus.CHARACTERIZABLE_AND_CONSTRUCTED
        return UCStatus.FRAGMENT_ADMITS_BUT_CONSTRUCTION_NOT_IMPLEMENTED
    if theorem == TheoremStatus.DOES_NOT_ADMIT:
        return UCStatus.FRAGMENT_DOES_NOT_ADMIT
    return UCStatus.UNKNOWN


@dataclass
class PruningSummary:
    enabled: bool
    supported: bool
    raw_positive_count: int
    raw_negative_count: int
    final_positive_count: int
    final_negative_count: int
    removed_positive_count: int
    removed_negative_count: int
    removed_positive_examples: list  # list of str representations
    removed_negative_examples: list  # list of str representations
    comparisons: int
    unsupported_comparisons: int
    reason: str


@dataclass
class CharacterizationResult:
    """
    Result of a unique-characterization query.

    status             : legacy UCStatus (backward compat)
    theorem_status     : what the paper proves for this fragment
    construction_status: what this implementation does
    """
    status: UCStatus
    theorem_status: TheoremStatus
    construction_status: ConstructionStatus
    formula: object
    fragment: Fragment
    domain: ExampleDomain
    positive_examples: list[LabeledExample] = field(default_factory=list)
    negative_examples: list[LabeledExample] = field(default_factory=list)
    reason: str = ""
    theorem_reason: str = ""
    construction_reason: str = ""
    theorem_reference: str | None = None
    pruning: "PruningSummary | None" = None

    def __str__(self) -> str:
        lines = [
            f"Theorem status     : {self.theorem_status.value}",
            f"Construction status: {self.construction_status.value}",
            f"Status (legacy)    : {self.status.value}",
            f"Formula            : {self.formula}",
            f"Domain             : {self.domain.value}",
            f"Reason             : {self.reason}",
            f"Positive ({len(self.positive_examples)}):",
        ]
        for ex in self.positive_examples:
            lines.append(f"  + {ex.example}")
        lines.append(f"Negative ({len(self.negative_examples)}):")
        for ex in self.negative_examples:
            lines.append(f"  - {ex.example}")
        return "\n".join(lines)


def _make_result(
    theorem_status: TheoremStatus,
    construction_status: ConstructionStatus,
    formula,
    fragment: Fragment,
    domain: ExampleDomain,
    *,
    positive_examples: list | None = None,
    negative_examples: list | None = None,
    reason: str = "",
    theorem_reason: str = "",
    construction_reason: str = "",
    theorem_reference: str | None = None,
    status_override: UCStatus | None = None,
) -> CharacterizationResult:
    uc_status = status_override if status_override is not None else _derive_uc_status(theorem_status, construction_status)
    return CharacterizationResult(
        status=uc_status,
        theorem_status=theorem_status,
        construction_status=construction_status,
        formula=formula,
        fragment=fragment,
        domain=domain,
        positive_examples=positive_examples or [],
        negative_examples=negative_examples or [],
        reason=reason,
        theorem_reason=theorem_reason,
        construction_reason=construction_reason,
        theorem_reference=theorem_reference,
    )


# ---------------------------------------------------------------------------
# Theorem-status determination
# ---------------------------------------------------------------------------

_FINITE_MAXIMAL: list[frozenset] = [
    frozenset({FS, X, AND, TOP}),   # B11
    frozenset({F, OR, TOP, BOTTOM}), # B12
    frozenset({F, NOT, TOP, BOTTOM}), # B13
    frozenset({F, FS, X, TOP}),      # B14
    frozenset({X, NOT}),             # B15
    frozenset({FS, NOT}),            # B16
]

_TEMPORAL_OPS = frozenset({X, F, FS, G, GS, U, RELEASE})


def theorem_status_for_fragment(
    fragment: Fragment,
    domain: ExampleDomain,
    ap: frozenset[str],
) -> tuple[TheoremStatus, str, str | None]:
    """
    Return (TheoremStatus, reason_string, theorem_reference | None).

    This reflects the paper's classification. It does NOT say anything
    about whether the specific formula has or does not have a teaching set;
    it is a fragment-level statement.
    """
    non_atom = fragment.allowed_ops - {ATOM}

    if domain == ExampleDomain.FINITE:
        has_temporal = bool(non_atom & _TEMPORAL_OPS)
        if len(ap) < 2 or not has_temporal:
            return (
                TheoremStatus.UNKNOWN,
                "Theorem assumes |AP| >= 2 and at least one temporal operator.",
                None,
            )
        if finite_fragment_admits_characterizations(fragment):
            return (
                TheoremStatus.ADMITS,
                (
                    "Fragment operators are a subset of one of the six maximal positive "
                    "finite-word fragments (paper theorem, |AP| >= 2)."
                ),
                "Theorem (finite classification)",
            )
        return (
            TheoremStatus.DOES_NOT_ADMIT,
            (
                "Fragment is not a subset of any maximal positive finite-word fragment; "
                "by the classification theorem (|AP| >= 2), the fragment as a class does "
                "not admit finite characterizations. "
                "This does NOT prove the specific formula has no teaching set."
            ),
            "Theorem (finite classification)",
        )

    if domain == ExampleDomain.OMEGA:
        if omega_fragment_admits_characterizations(fragment):
            return (
                TheoremStatus.ADMITS,
                "LTL_{X,AND,OR,TOP,BOTTOM} admits finite characterizations over omega-words.",
                "Theorem (omega classification)",
            )
        if {F, AND} <= non_atom and len(ap) >= 3 and not ({OR, NOT, FS, X, G, GS} & non_atom):
            return (
                TheoremStatus.DOES_NOT_ADMIT,
                (
                    "LTL_{F,AND}[AP] (|AP| >= 3) does not admit finite characterizations "
                    "over omega-words. "
                    "This does NOT prove the specific formula has no teaching set."
                ),
                "Theorem (omega negative)",
            )
        return (TheoremStatus.UNKNOWN, "No omega-domain theorem covers this fragment.", None)

    if domain == ExampleDomain.TRANSFINITE:
        # Positive: {FS,AND,OR,TOP,BOTTOM} and its extension with F
        norm_non_atom = (non_atom - {F}) | ({FS, OR} if F in non_atom else set())
        # Actually just check the extended fragment directly
        if non_atom <= frozenset(EXTENDED_MONOTONE_TRANSFINITE_FRAGMENT):
            return (
                TheoremStatus.ADMITS,
                "Fragment is in LTL_{F,FS,AND,OR,TOP,BOTTOM}; admits transfinite characterizations.",
                "Theorem (transfinite characterization)",
            )
        # Known negatives
        for neg_frag in [
            frozenset({X, AND, NOT}),
            frozenset({F, AND, NOT}),
            frozenset({FS, AND, NOT}),
            frozenset({F, X, AND, OR}),
        ]:
            if neg_frag <= non_atom:
                return (
                    TheoremStatus.DOES_NOT_ADMIT,
                    f"Fragment contains {{{', '.join(op.name for op in neg_frag)}}}, "
                    "which is a known negative fragment for transfinite characterizations.",
                    "Theorem (transfinite negative)",
                )
        return (TheoremStatus.UNKNOWN, "No transfinite-domain theorem covers this fragment.", None)

    if domain == ExampleDomain.SCHEMATIC_FINITE:
        if non_atom <= frozenset(EXTENDED_MONOTONE_TRANSFINITE_FRAGMENT):
            return (
                TheoremStatus.ADMITS,
                "Fragment is in LTL_{F,FS,AND,OR,TOP,BOTTOM}; admits schematic finite characterizations.",
                "Theorem (schematic finite characterization)",
            )
        return (TheoremStatus.UNKNOWN, "No schematic-finite-domain theorem covers this fragment.", None)

    return (TheoremStatus.UNKNOWN, f"Domain {domain} not classified.", None)


# ---------------------------------------------------------------------------
# Formula normalization (legacy)
# ---------------------------------------------------------------------------

def normalize_f_to_or_fs(formula: Formula) -> Formula:
    if isinstance(formula, (Atom, Top, Bottom)):
        return formula
    if isinstance(formula, Future):
        phi = normalize_f_to_or_fs(formula.formula)
        return Or(phi, Strict_Future(phi))
    if isinstance(formula, Strict_Future):
        return Strict_Future(normalize_f_to_or_fs(formula.formula))
    if isinstance(formula, Not):
        return Not(normalize_f_to_or_fs(formula.formula))
    if isinstance(formula, And):
        return And(normalize_f_to_or_fs(formula.left_formula), normalize_f_to_or_fs(formula.right_formula))
    if isinstance(formula, Or):
        return Or(normalize_f_to_or_fs(formula.left_formula), normalize_f_to_or_fs(formula.right_formula))
    return formula


# ---------------------------------------------------------------------------
# Finite word evaluation helpers
# ---------------------------------------------------------------------------

def _eval_on_tuple(formula: Formula, t: tuple) -> bool:
    """Evaluate formula on finite word given as tuple of frozensets."""
    from .word import Letter, Concatination
    if not t:
        return False
    if len(t) == 1:
        word = Letter(set(t[0]))
    else:
        word = Letter(set(t[0]))
        for ltr in t[1:]:
            word = Concatination(word, Letter(set(ltr)))
    return formula.satisfies_transfinite(word)


def _all_words_upto_length(ap: frozenset, max_len: int, max_total: int = 8000) -> list[tuple]:
    """All finite words of length 1..max_len over 2^AP, capped at max_total."""
    ap_list = sorted(ap)
    n = len(ap_list)
    all_letters = [
        frozenset(ap_list[j] for j in range(n) if mask & (1 << j))
        for mask in range(2 ** n)
    ]
    result: list[tuple] = []
    for length in range(1, max_len + 1):
        for word in itertools.product(all_letters, repeat=length):
            result.append(tuple(word))
            if len(result) >= max_total:
                return result
    return result


def temporal_depth(formula: Formula) -> int:
    """Maximum nesting depth of temporal operators."""
    if isinstance(formula, (Atom, Top, Bottom)):
        return 0
    if isinstance(formula, (Next, Future, Strict_Future, Global, Strict_Global)):
        return 1 + temporal_depth(formula.formula)
    if isinstance(formula, Not):
        return temporal_depth(formula.formula)
    if isinstance(formula, (And, Or, Implies)):
        return max(temporal_depth(formula.left_formula), temporal_depth(formula.right_formula))
    from .formula import Until, Release
    if isinstance(formula, (Until, Release)):
        return max(temporal_depth(formula.left_formula), temporal_depth(formula.right_formula))
    return 0


# ---------------------------------------------------------------------------
# Generic distinguishing-sample builder
# ---------------------------------------------------------------------------

def build_distinguishing_sample_by_candidates(
    target_formula: Formula,
    candidate_formulas: list[Formula],
    candidate_words: list[tuple],
    ap: frozenset,
) -> list[LabeledExample]:
    """
    Build a finite teaching set by comparing target_formula against candidates.

    For each candidate with a different truth-value profile, pick one word
    that distinguishes it from target. Returns LabeledExample list.

    Only proves uniqueness relative to the given candidate set — only use
    when a theorem guarantees completeness of that candidate set.
    """
    target_labels = {w: _eval_on_tuple(target_formula, w) for w in candidate_words}

    used_words: set[tuple] = set()

    for cand in candidate_formulas:
        # Skip if semantically equivalent to target on all candidate words
        diff_word = None
        for w in candidate_words:
            if _eval_on_tuple(cand, w) != target_labels[w]:
                diff_word = w
                break
        if diff_word is not None:
            used_words.add(diff_word)

    examples = []
    for w in candidate_words:
        if w in used_words:
            label = "+" if target_labels[w] else "-"
            examples.append(LabeledExample(w, label))
    return examples


# ---------------------------------------------------------------------------
# B15: {X, NOT} — explicit construction
# ---------------------------------------------------------------------------

def _normalize_x_not(formula: Formula):
    """
    Normalize a {X,NOT} formula to (ops_list, atom_name, atom_negated).
    ops_list: list of 'X' or 'X0' (where X0 = NOT X NOT).
    Returns None if normalization fails.
    """
    ops: list[str] = []
    f = formula
    while True:
        if isinstance(f, Atom):
            return (ops, f.atomic_proposition, False)
        if isinstance(f, Not) and isinstance(f.formula, Atom):
            return (ops, f.formula.atomic_proposition, True)
        if isinstance(f, Top):
            return (ops, None, False)   # TOP
        if isinstance(f, Bottom):
            return (ops, None, True)    # BOTTOM
        if isinstance(f, Next):
            ops.append('X')
            f = f.formula
        elif (isinstance(f, Not)
              and isinstance(f.formula, Next)
              and isinstance(f.formula.formula, Not)):
            # X0 φ = NOT X NOT φ
            ops.append('X0')
            f = f.formula.formula.formula
        else:
            return None


def _construct_x_not(formula: Formula, ap: frozenset, frag: Fragment) -> CharacterizationResult:
    """Explicit finite construction for {X, NOT} fragment."""
    result_norm = _normalize_x_not(formula)
    if result_norm is None:
        return _make_result(
            TheoremStatus.ADMITS, ConstructionStatus.NOT_IMPLEMENTED,
            formula, frag, ExampleDomain.FINITE,
            reason="Could not normalize formula to X/X0 chain normal form.",
            theorem_reason="Fragment {X,NOT} is one of six maximal positive finite fragments.",
            construction_reason="Normalization failed; formula may use double negations.",
        )

    ops, atom_name, atom_negated = result_norm
    n = len(ops)

    # Build the fixed AP letter {p} where p is the atom used (or first AP atom)
    if atom_name is not None:
        p_letter = frozenset({atom_name})
    else:
        p_letter = frozenset()  # TOP/BOTTOM case

    examples: list[LabeledExample] = []
    seen: set[tuple] = set()

    def add_word(t: tuple) -> None:
        if t not in seen and t:
            seen.add(t)
            sat = _eval_on_tuple(formula, t)
            examples.append(LabeledExample(t, "+" if sat else "-"))

    # For k = 0,...,n-1: word of length k+1 (all empty letters)
    # (This tests the boundary at position k: is the k+1-th operator X or X0?)
    for k in range(n):
        t = tuple(frozenset() for _ in range(k + 1))
        add_word(t)

    # Add ∅^n · {p} (length n+1, last letter has atom)
    if p_letter:
        t_pos = tuple(frozenset() for _ in range(n)) + (p_letter,)
        add_word(t_pos)

    # Add ∅^{n+1} (length n+1, all empty)
    t_empty = tuple(frozenset() for _ in range(n + 1))
    add_word(t_empty)

    # For non-trivial AP, also add words distinguishing different atoms
    for p in sorted(ap):
        if p != atom_name:
            t_other = tuple(frozenset() for _ in range(n)) + (frozenset({p}),)
            add_word(t_other)

    pos = [e for e in examples if e.label == "+"]
    neg = [e for e in examples if e.label == "-"]

    return _make_result(
        TheoremStatus.ADMITS, ConstructionStatus.CONSTRUCTED,
        formula, frag, ExampleDomain.FINITE,
        positive_examples=pos, negative_examples=neg,
        reason="Finite characterization for fragment {X, NOT} (explicit paper construction).",
        theorem_reason="Fragment {X,NOT} is one of six maximal positive finite fragments.",
        construction_reason="Explicit construction via X/X0-chain normal form.",
        theorem_reference="Theorem (finite classification)",
    )


# ---------------------------------------------------------------------------
# B16: {FS, NOT} — explicit construction
# ---------------------------------------------------------------------------

def _normalize_fs_not(formula: Formula):
    """
    Normalize a {FS,NOT} formula.
    Returns (kind, n, atom_name, atom_negated) where:
      kind=1: FS^n alpha  (n > 0)
      kind=2: Ghat^n beta  (n > 0, Ghat = NOT FS NOT)
      kind=3: atom-level (no FS/Ghat)
    Returns None on failure.
    """
    ops: list[str] = []
    f = formula
    while True:
        if isinstance(f, Atom):
            if not ops:
                return (3, 0, f.atomic_proposition, False)
            kind = 1 if ops[0] == 'FS' else 2
            return (kind, len(ops), f.atomic_proposition, False)
        if isinstance(f, Not) and isinstance(f.formula, Atom):
            if not ops:
                return (3, 0, f.formula.atomic_proposition, True)
            kind = 1 if ops[0] == 'FS' else 2
            return (kind, len(ops), f.formula.atomic_proposition, True)
        if isinstance(f, Top):
            if not ops:
                return None  # TOP in {FS,NOT} is trivial but not normal-form
            return (1, len(ops), None, False)   # FS^n TOP
        if isinstance(f, Bottom):
            if not ops:
                return None
            return (2, len(ops), None, True)   # Ghat^n BOTTOM
        if isinstance(f, Strict_Future):
            if ops and ops[0] == 'G':
                return None  # mixed chain
            ops.append('FS')
            f = f.formula
        elif (isinstance(f, Not)
              and isinstance(f.formula, Strict_Future)
              and isinstance(f.formula.formula, Not)):
            # Ghat φ = NOT FS NOT φ
            if ops and ops[0] == 'FS':
                return None  # mixed chain
            ops.append('G')
            f = f.formula.formula.formula
        else:
            return None


def _construct_fs_not(formula: Formula, ap: frozenset, frag: Fragment) -> CharacterizationResult:
    """Explicit finite construction for {FS, NOT} fragment."""
    result_norm = _normalize_fs_not(formula)
    if result_norm is None:
        return _make_result(
            TheoremStatus.ADMITS, ConstructionStatus.NOT_IMPLEMENTED,
            formula, frag, ExampleDomain.FINITE,
            reason="Could not normalize formula to FS^n/Ghat^n normal form.",
            theorem_reason="Fragment {FS,NOT} is one of six maximal positive finite fragments.",
            construction_reason="Normalization failed.",
        )

    kind, n, atom_name, atom_negated = result_norm
    p_letter = frozenset({atom_name}) if atom_name is not None else frozenset()

    # Pick representative atom for AP-level examples
    ap_full = ap  # all AP letters
    first_ap = frozenset(ap) if ap else frozenset()

    examples: list[LabeledExample] = []
    seen: set[tuple] = set()

    def add_word(t: tuple) -> None:
        if t not in seen and t:
            seen.add(t)
            sat = _eval_on_tuple(formula, t)
            examples.append(LabeledExample(t, "+" if sat else "-"))

    if kind == 3:
        # Just p or NOT p: examples {p} and {}
        add_word((p_letter,))
        add_word((frozenset(),))
        for p in sorted(ap):
            if p != atom_name:
                add_word((frozenset({p}),))

    elif kind == 1:  # FS^n alpha
        # ∅^{n-1} and AP^{n-1} are negative (if n >= 2)
        if n >= 2:
            add_word(tuple(frozenset() for _ in range(n - 1)))
            add_word(tuple(ap_full for _ in range(n - 1)))
        # ∅^n · {p} and ∅^{n+1}
        if p_letter:
            add_word(tuple(frozenset() for _ in range(n)) + (p_letter,))
        add_word(tuple(frozenset() for _ in range(n + 1)))
        # For other atoms
        for p in sorted(ap):
            if p != atom_name:
                add_word(tuple(frozenset() for _ in range(n)) + (frozenset({p}),))

    else:  # kind == 2: Ghat^n beta
        # ∅^{n-1} and AP^{n-1} are positive (if n >= 2)
        if n >= 2:
            add_word(tuple(frozenset() for _ in range(n - 1)))
            add_word(tuple(ap_full for _ in range(n - 1)))
        # ∅^n and ∅^{n-1} · {p}
        add_word(tuple(frozenset() for _ in range(n)))
        if n >= 1 and p_letter:
            add_word(tuple(frozenset() for _ in range(n - 1)) + (p_letter,))
        elif n >= 1:
            add_word(tuple(frozenset() for _ in range(n - 1)) + (frozenset(),))
        for p in sorted(ap):
            if p != atom_name:
                add_word(tuple(frozenset() for _ in range(n - 1)) + (frozenset({p}),))

    pos = [e for e in examples if e.label == "+"]
    neg = [e for e in examples if e.label == "-"]

    return _make_result(
        TheoremStatus.ADMITS, ConstructionStatus.CONSTRUCTED,
        formula, frag, ExampleDomain.FINITE,
        positive_examples=pos, negative_examples=neg,
        reason="Finite characterization for fragment {FS, NOT} (explicit paper construction).",
        theorem_reason="Fragment {FS,NOT} is one of six maximal positive finite fragments.",
        construction_reason="Explicit construction via FS^n/Ghat^n normal form.",
        theorem_reference="Theorem (finite classification)",
    )


# ---------------------------------------------------------------------------
# B12: {F, OR, TOP, BOTTOM} — brute-force over normal forms
# ---------------------------------------------------------------------------

def _build_f_or_candidates(ap: frozenset) -> list[Formula]:
    """Enumerate canonical normal-form representatives for {F,OR,TOP,BOTTOM}."""
    # Normal form: disjunction of atoms p and eventual atoms F p.
    # Represented as (current_frozenset, eventual_frozenset) or TOP or BOTTOM.
    formulas: list[Formula] = [Bottom(), Top()]
    ap_list = sorted(ap)
    n = len(ap_list)
    # All subsets of AP for current atoms (0..n)
    subsets = [frozenset(ap_list[j] for j in range(n) if mask & (1 << j)) for mask in range(2 ** n)]

    for cur in subsets:
        for ev in subsets:
            if not cur and not ev:
                continue  # BOTTOM (already added)
            parts: list[Formula] = []
            for p in sorted(cur):
                parts.append(Atom(p))
            for p in sorted(ev):
                parts.append(Future(Atom(p)))
            if not parts:
                continue
            f: Formula = parts[0]
            for part in parts[1:]:
                f = Or(f, part)
            formulas.append(f)
    return formulas


def _construct_f_or_top_bottom(formula: Formula, ap: frozenset, frag: Fragment) -> CharacterizationResult:
    """Finite construction for {F, OR, TOP, BOTTOM} fragment."""
    candidates = _build_f_or_candidates(ap)
    words = _all_words_upto_length(ap, 3)
    examples = build_distinguishing_sample_by_candidates(formula, candidates, words, ap)

    if not examples:
        # TOP or BOTTOM (uniquely characterized by the empty sample or any single word)
        words1 = _all_words_upto_length(ap, 1)
        for w in words1:
            sat = _eval_on_tuple(formula, w)
            examples = [LabeledExample(w, "+" if sat else "-")]
            break

    pos = [e for e in examples if e.label == "+"]
    neg = [e for e in examples if e.label == "-"]

    return _make_result(
        TheoremStatus.ADMITS, ConstructionStatus.CONSTRUCTED,
        formula, frag, ExampleDomain.FINITE,
        positive_examples=pos, negative_examples=neg,
        reason="Finite characterization for fragment {F, OR, TOP, BOTTOM}.",
        theorem_reason="Fragment {F,OR,TOP,BOTTOM} is one of six maximal positive finite fragments.",
        construction_reason="Brute-force over canonical normal forms and words of length 1-3.",
        theorem_reference="Theorem (finite classification)",
    )


# ---------------------------------------------------------------------------
# B13: {F, NOT, TOP, BOTTOM} — canonical forms + brute-force
# ---------------------------------------------------------------------------

def _build_f_not_candidates(ap: frozenset) -> list[Formula]:
    """Build canonical {F,NOT,TOP,BOTTOM} representatives."""
    # G φ := NOT F NOT φ
    def G(phi):
        return Not(Future(Not(phi)))

    candidates: list[Formula] = [Top(), Bottom()]
    for p in sorted(ap):
        a = Atom(p)
        na = Not(a)
        candidates += [
            a, na,
            Future(a), Future(na),
            G(a), G(na),
            Future(G(a)), Future(G(na)),
            G(Future(a)), G(Future(na)),
        ]
    return candidates


def _construct_f_not_top_bottom(formula: Formula, ap: frozenset, frag: Fragment) -> CharacterizationResult:
    """Finite construction for {F, NOT, TOP, BOTTOM} fragment."""
    candidates = _build_f_not_candidates(ap)
    words = _all_words_upto_length(ap, 4)
    examples = build_distinguishing_sample_by_candidates(formula, candidates, words, ap)

    if not examples:
        words1 = _all_words_upto_length(ap, 1)
        for w in words1:
            sat = _eval_on_tuple(formula, w)
            examples = [LabeledExample(w, "+" if sat else "-")]
            break

    pos = [e for e in examples if e.label == "+"]
    neg = [e for e in examples if e.label == "-"]

    return _make_result(
        TheoremStatus.ADMITS, ConstructionStatus.CONSTRUCTED,
        formula, frag, ExampleDomain.FINITE,
        positive_examples=pos, negative_examples=neg,
        reason="Finite characterization for fragment {F, NOT, TOP, BOTTOM}.",
        theorem_reason="Fragment {F,NOT,TOP,BOTTOM} is one of six maximal positive finite fragments.",
        construction_reason="Brute-force over canonical normal forms and words of length 1-4.",
        theorem_reference="Theorem (finite classification)",
    )


# ---------------------------------------------------------------------------
# B14: {F, FS, X, TOP} — normal forms + brute-force
# ---------------------------------------------------------------------------

def _build_f_fs_x_top_candidates(ap: frozenset, max_depth: int) -> list[Formula]:
    """Build candidates for {F,FS,X,TOP}: X^k F p, X^k FS p, X^k p, X^k TOP."""
    candidates: list[Formula] = [Top(), Bottom()]

    def apply_x(f: Formula, k: int) -> Formula:
        for _ in range(k):
            f = Next(f)
        return f

    for k in range(max_depth + 1):
        for p in sorted(ap):
            a = Atom(p)
            candidates.append(apply_x(a, k))
            candidates.append(apply_x(Future(a), k))
            candidates.append(apply_x(Strict_Future(a), k))
        candidates.append(apply_x(Top(), k))

    return candidates


def _construct_f_fs_x_top(formula: Formula, ap: frozenset, frag: Fragment) -> CharacterizationResult:
    """Finite construction for {F, FS, X, TOP} fragment."""
    d = temporal_depth(formula)
    candidates = _build_f_fs_x_top_candidates(ap, d + 1)
    words = _all_words_upto_length(ap, d + 3)
    examples = build_distinguishing_sample_by_candidates(formula, candidates, words, ap)

    # Also include AP^{d+1} as a positive anchor
    ap_word = tuple(ap for _ in range(d + 1))
    anchor_sat = _eval_on_tuple(formula, ap_word)
    anchor_ex = LabeledExample(ap_word, "+" if anchor_sat else "-")
    if ap_word not in {e.example for e in examples}:
        examples.append(anchor_ex)

    if not examples:
        words1 = _all_words_upto_length(ap, 1)
        for w in words1:
            sat = _eval_on_tuple(formula, w)
            examples = [LabeledExample(w, "+" if sat else "-")]
            break

    pos = [e for e in examples if e.label == "+"]
    neg = [e for e in examples if e.label == "-"]

    return _make_result(
        TheoremStatus.ADMITS, ConstructionStatus.CONSTRUCTED,
        formula, frag, ExampleDomain.FINITE,
        positive_examples=pos, negative_examples=neg,
        reason="Finite characterization for fragment {F, FS, X, TOP}.",
        theorem_reason="Fragment {F,FS,X,TOP} is one of six maximal positive finite fragments.",
        construction_reason="Brute-force over X^k/F/FS normal forms and words of length 1 to depth+3.",
        theorem_reference="Theorem (finite classification)",
    )


# ---------------------------------------------------------------------------
# B11: {FS, X, AND, TOP} — conservative enumeration
# ---------------------------------------------------------------------------

_MAX_CANDIDATE_FORMULAS = 5000


def _enumerate_fs_x_and_top(
    ap: frozenset, max_depth: int, max_count: int, words: list[tuple]
) -> tuple[list[Formula], bool]:
    """
    Enumerate semantically distinct formulas in {FS,X,AND,TOP} up to depth max_depth.
    Returns (formula_list, truncated).
    Collapses by semantic equivalence on the given word list.
    """
    def sig(f: Formula) -> tuple:
        return tuple(_eval_on_tuple(f, w) for w in words)

    seen: dict[tuple, Formula] = {}
    result: list[Formula] = []

    def try_add(f: Formula) -> bool:
        if len(result) >= max_count:
            return False
        s = sig(f)
        if s not in seen:
            seen[s] = f
            result.append(f)
        return True

    # Depth 0
    depth_buckets: list[list[Formula]] = [[] for _ in range(max_depth + 1)]
    for p_name in sorted(ap):
        a = Atom(p_name)
        if not try_add(a):
            return result, True
        depth_buckets[0].append(a)
    t = Top()
    if not try_add(t):
        return result, True
    depth_buckets[0].append(t)

    all_so_far: list[Formula] = list(result)

    # Depths 1..max_depth
    for d in range(1, max_depth + 1):
        new_at_d: list[Formula] = []
        prev_all = list(all_so_far)  # all formulas at depth < d

        # FS and X of depth d-1 formulas
        for f in depth_buckets[d - 1]:
            for cls in (Strict_Future, Next):
                nf = cls(f)
                if not try_add(nf):
                    return result, True
                if sig(nf) not in {sig(x) for x in new_at_d}:
                    new_at_d.append(nf)

        # AND of pairs where at least one has depth d-1
        added_sigs: set[tuple] = set()
        for f1 in depth_buckets[d - 1]:
            for f2 in prev_all:
                for combo in [(f1, f2), (f2, f1)]:
                    nf = And(combo[0], combo[1])
                    s = sig(nf)
                    if s not in added_sigs:
                        added_sigs.add(s)
                        if not try_add(nf):
                            return result, True
                        new_at_d.append(nf)

        depth_buckets[d] = new_at_d
        all_so_far = list(result)

    return result, False


def _construct_fs_x_and_top(formula: Formula, ap: frozenset, frag: Fragment) -> CharacterizationResult:
    """Conservative finite construction for {FS, X, AND, TOP} fragment."""
    d = temporal_depth(formula)
    max_word_len = d + 3
    words = _all_words_upto_length(ap, max_word_len)

    candidates, truncated = _enumerate_fs_x_and_top(ap, d, _MAX_CANDIDATE_FORMULAS, words)

    if truncated:
        return _make_result(
            TheoremStatus.ADMITS, ConstructionStatus.NOT_IMPLEMENTED,
            formula, frag, ExampleDomain.FINITE,
            reason=(
                "The paper proves {FS,X,AND,TOP} admits finite characterizations, "
                f"but candidate enumeration exceeded the configured bound ({_MAX_CANDIDATE_FORMULAS})."
            ),
            theorem_reason="Fragment {FS,X,AND,TOP} is one of six maximal positive finite fragments.",
            construction_reason=f"Candidate enumeration exceeded {_MAX_CANDIDATE_FORMULAS}.",
            theorem_reference="Theorem (finite classification)",
        )

    examples = build_distinguishing_sample_by_candidates(formula, candidates, words, ap)

    # Include AP^{d+1} anchor
    if ap:
        ap_word = tuple(ap for _ in range(d + 1))
        anchor_sat = _eval_on_tuple(formula, ap_word)
        if ap_word not in {e.example for e in examples}:
            examples.append(LabeledExample(ap_word, "+" if anchor_sat else "-"))

    if not examples:
        for w in words[:5]:
            sat = _eval_on_tuple(formula, w)
            examples.append(LabeledExample(w, "+" if sat else "-"))

    pos = [e for e in examples if e.label == "+"]
    neg = [e for e in examples if e.label == "-"]

    return _make_result(
        TheoremStatus.ADMITS, ConstructionStatus.CONSTRUCTED,
        formula, frag, ExampleDomain.FINITE,
        positive_examples=pos, negative_examples=neg,
        reason="Finite characterization for fragment {FS, X, AND, TOP}.",
        theorem_reason="Fragment {FS,X,AND,TOP} is one of six maximal positive finite fragments.",
        construction_reason=(
            f"Conservative enumeration up to depth {d}; "
            f"{len(candidates)} candidates; words up to length {max_word_len}."
        ),
        theorem_reference="Theorem (finite classification)",
    )


# ---------------------------------------------------------------------------
# Finite construction dispatcher
# ---------------------------------------------------------------------------

def construct_finite_characterization(
    formula: Formula,
    fragment: Fragment,
    ap: frozenset,
) -> CharacterizationResult:
    """
    Dispatch to the appropriate finite construction for the given formula/fragment.
    Returns theorem_status=ADMITS always (the caller should have verified this).
    """
    non_atom = fragment.allowed_ops - {ATOM}

    # Try each maximal fragment in order of specificity
    if non_atom <= frozenset({X, NOT}):
        return _construct_x_not(formula, ap, fragment)
    if non_atom <= frozenset({FS, NOT}):
        return _construct_fs_not(formula, ap, fragment)
    if non_atom <= frozenset({F, OR, TOP, BOTTOM}):
        return _construct_f_or_top_bottom(formula, ap, fragment)
    if non_atom <= frozenset({F, NOT, TOP, BOTTOM}):
        return _construct_f_not_top_bottom(formula, ap, fragment)
    if non_atom <= frozenset({F, FS, X, TOP}):
        return _construct_f_fs_x_top(formula, ap, fragment)
    if non_atom <= frozenset({FS, X, AND, TOP}):
        return _construct_fs_x_and_top(formula, ap, fragment)

    # Should not reach here if theorem says ADMITS, but be safe
    return _make_result(
        TheoremStatus.ADMITS, ConstructionStatus.NOT_IMPLEMENTED,
        formula, fragment, ExampleDomain.FINITE,
        reason=(
            "Fragment admits characterizations (theorem), but no construction "
            "is implemented for this specific fragment combination."
        ),
        theorem_reason="Fragment is a subset of one of the six maximal positive finite fragments.",
        construction_reason="No dispatch path found.",
        theorem_reference="Theorem (finite classification)",
    )


# ---------------------------------------------------------------------------
# Transfinite characterization (existing, updated to new result format)
# ---------------------------------------------------------------------------

def _apply_pruning(result: "CharacterizationResult", prune_examples: bool) -> None:
    """
    Apply homomorphism pruning to negative examples in-place. Never raises.

    Positive examples are never pruned: result.positive_examples is always
    left equal to the raw E_can-constructed sample, so
    final_positive_count == raw_positive_count and removed_positive_count == 0
    unconditionally.
    """
    from .pruning import prune_negative_examples

    raw_pos = result.positive_examples
    raw_neg = result.negative_examples

    if not prune_examples:
        result.pruning = PruningSummary(
            enabled=False,
            supported=True,
            raw_positive_count=len(raw_pos),
            raw_negative_count=len(raw_neg),
            final_positive_count=len(raw_pos),
            final_negative_count=len(raw_neg),
            removed_positive_count=0,
            removed_negative_count=0,
            removed_positive_examples=[],
            removed_negative_examples=[],
            comparisons=0,
            unsupported_comparisons=0,
            reason="Pruning disabled.",
        )
        return

    try:
        neg_items = [e.example for e in raw_neg]
        neg_result = prune_negative_examples(neg_items)
        pruned_neg = [LabeledExample(e, "-") for e in neg_result.examples]
        removed_neg_strs = [str(e) for e in neg_result.removed_examples]

        result.negative_examples = pruned_neg
        # result.positive_examples is intentionally left unchanged (== raw_pos).
        result.pruning = PruningSummary(
            enabled=True,
            supported=True,
            raw_positive_count=len(raw_pos),
            raw_negative_count=len(raw_neg),
            final_positive_count=len(raw_pos),
            final_negative_count=len(pruned_neg),
            removed_positive_count=0,
            removed_negative_count=len(neg_result.removed_examples),
            removed_positive_examples=[],
            removed_negative_examples=removed_neg_strs,
            comparisons=neg_result.comparisons,
            unsupported_comparisons=neg_result.unsupported_comparisons,
            reason=f"Kept all canonical positive examples. {neg_result.reason}",
        )
    except Exception as exc:
        result.pruning = PruningSummary(
            enabled=True,
            supported=False,
            raw_positive_count=len(raw_pos),
            raw_negative_count=len(raw_neg),
            final_positive_count=len(raw_pos),
            final_negative_count=len(raw_neg),
            removed_positive_count=0,
            removed_negative_count=0,
            removed_positive_examples=[],
            removed_negative_examples=[],
            comparisons=0,
            unsupported_comparisons=0,
            reason=f"Pruning failed: {exc}. Raw sample preserved.",
        )


def transfinite_characterization(
    formula: Formula,
    ap: frozenset[str],
    *,
    prune_examples: bool = True,
    pruning_mode: PruningMode | None = None,
) -> CharacterizationResult:
    """
    prune_examples controls negative-example pruning only; positive examples
    are never pruned. pruning_mode is accepted for backward compatibility
    with the deprecated PruningMode enum and, if given, overrides
    prune_examples (NONE -> False, NEGATIVE_ONLY -> True,
    POSITIVE_AND_NEGATIVE -> True, with a DeprecationWarning since it no
    longer prunes positives).
    """
    from .examples import ecan, dual, finite_tuple_to_word, word_expr_to_transfinite

    if pruning_mode is not None:
        if pruning_mode == PruningMode.NONE:
            prune_examples = False
        elif pruning_mode == PruningMode.NEGATIVE_ONLY:
            prune_examples = True
        elif pruning_mode == PruningMode.POSITIVE_AND_NEGATIVE:
            import warnings
            warnings.warn(
                "PruningMode.POSITIVE_AND_NEGATIVE is deprecated and no longer "
                "prunes positive examples; mapping to negative-only pruning "
                "(prune_examples=True).",
                DeprecationWarning,
                stacklevel=2,
            )
            prune_examples = True

    frag = Fragment(EXTENDED_MONOTONE_TRANSFINITE_FRAGMENT, ap)
    normalized = normalize_f_to_or_fs(formula)

    if not in_fragment(normalized, frag):
        return _make_result(
            TheoremStatus.UNKNOWN, ConstructionStatus.UNSUPPORTED,
            formula, frag, ExampleDomain.TRANSFINITE,
            reason=(
                "Formula is not in LTL_{F,FS,AND,OR,TOP,BOTTOM} even after "
                "normalizing F → OR(_, FS _)."
            ),
            theorem_reason="No transfinite theorem covers this formula.",
            construction_reason="Formula outside the constructive fragment.",
            status_override=UCStatus.UNSUPPORTED,
        )

    E_pos = ecan(normalized, ap)
    E_neg = dual(E_pos, ap)

    validation_notes: list[str] = []
    pos_labeled: list[LabeledExample] = []
    for w_tuple in sorted(E_pos, key=lambda w: (len(w), [sorted(l) for l in w])):
        fw = finite_tuple_to_word(w_tuple)
        try:
            ok = formula.satisfies(fw)
            if not ok:
                validation_notes.append(f"WARN: positive example {w_tuple} does NOT satisfy formula")
        except Exception as exc:
            validation_notes.append(f"Validation skipped for positive {w_tuple}: {exc}")
        pos_labeled.append(LabeledExample(w_tuple, "+"))

    neg_labeled: list[LabeledExample] = []
    for w_expr in E_neg:
        tw = word_expr_to_transfinite(w_expr)
        try:
            ok = formula.satisfies_transfinite(tw)
            if ok:
                validation_notes.append(f"WARN: negative example {w_expr} SATISFIES formula")
        except Exception as exc:
            validation_notes.append(f"Validation skipped for negative {w_expr}: {exc}")
        neg_labeled.append(LabeledExample(w_expr, "-"))

    reason = "Constructive transfinite characterization (Theorem for LTL_{F,FS,AND,OR,TOP,BOTTOM})."
    if validation_notes:
        reason += " Notes: " + "; ".join(validation_notes)

    result = _make_result(
        TheoremStatus.ADMITS, ConstructionStatus.CONSTRUCTED,
        formula, frag, ExampleDomain.TRANSFINITE,
        positive_examples=pos_labeled, negative_examples=neg_labeled,
        reason=reason,
        theorem_reason="LTL_{F,FS,AND,OR,TOP,BOTTOM} admits transfinite characterizations.",
        construction_reason="Constructive algorithm via ecan/dual.",
        theorem_reference="Theorem (transfinite characterization)",
    )

    _apply_pruning(result, prune_examples)

    return result


# ---------------------------------------------------------------------------
# Schematic finite characterization (existing, updated)
# ---------------------------------------------------------------------------

def schematic_finite_characterization(
    formula: Formula,
    ap: frozenset[str],
) -> CharacterizationResult:
    from .examples import (
        ecan, dual, finite_tuple_to_word, word_expr_to_transfinite,
        transfinite_word_to_simple_schema,
    )

    frag = Fragment(EXTENDED_MONOTONE_TRANSFINITE_FRAGMENT, ap)
    normalized = normalize_f_to_or_fs(formula)

    if not in_fragment(normalized, frag):
        return _make_result(
            TheoremStatus.UNKNOWN, ConstructionStatus.UNSUPPORTED,
            formula, frag, ExampleDomain.SCHEMATIC_FINITE,
            reason="Formula not in LTL_{F,FS,AND,OR,TOP,BOTTOM}.",
            theorem_reason="No schematic-finite theorem covers this formula.",
            construction_reason="Formula outside the constructive fragment.",
            status_override=UCStatus.UNSUPPORTED,
        )

    E_pos = ecan(normalized, ap)
    E_neg_transfinite = dual(E_pos, ap)
    E_neg_schema = [transfinite_word_to_simple_schema(w) for w in E_neg_transfinite]

    pos_labeled = [
        LabeledExample(w, "+")
        for w in sorted(E_pos, key=lambda w: (len(w), [sorted(l) for l in w]))
    ]
    neg_labeled = [LabeledExample(s, "-") for s in E_neg_schema]

    return _make_result(
        TheoremStatus.ADMITS, ConstructionStatus.CONSTRUCTED,
        formula, frag, ExampleDomain.SCHEMATIC_FINITE,
        positive_examples=pos_labeled, negative_examples=neg_labeled,
        reason=(
            "Schematic finite characterization: positive examples are finite words, "
            "negative examples replace ω with *."
        ),
        theorem_reason="LTL_{F,FS,AND,OR,TOP,BOTTOM} admits schematic finite characterizations.",
        construction_reason="Constructive algorithm via ecan/dual with star conversion.",
        theorem_reference="Theorem (schematic finite characterization)",
    )


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def unique_characterization(
    formula: Formula,
    ap: set[str] | frozenset[str] | None = None,
    domain: ExampleDomain = ExampleDomain.TRANSFINITE,
    fragment: Fragment | None = None,
    *,
    prune_examples: bool = True,
    pruning_mode: PruningMode | None = None,
) -> CharacterizationResult:
    """
    Determine unique characterizability and, when possible, construct a sample.

    Always returns both theorem_status and construction_status.
    Never reports DOES_NOT_ADMIT just because construction failed.

    prune_examples controls negative-example pruning only (default True).
    Positive examples are never pruned: the canonical positive sample from
    the paper's E_can construction is always returned unchanged.

    pruning_mode is accepted for backward compatibility with the deprecated
    PruningMode enum and, if given, overrides prune_examples: NONE -> False,
    NEGATIVE_ONLY -> True, POSITIVE_AND_NEGATIVE -> True (deprecated; no
    longer prunes positives, mapped to negative-only with a warning).
    """
    if ap is None:
        ap = formula.get_atomic_propositions()
    ap = frozenset(ap)

    if fragment is None:
        used_ops = operators_of(formula) - {ATOM}
        fragment = Fragment(frozenset(used_ops), ap)

    if domain == ExampleDomain.TRANSFINITE:
        return _uc_transfinite(formula, ap, fragment, prune_examples=prune_examples, pruning_mode=pruning_mode)
    if domain == ExampleDomain.SCHEMATIC_FINITE:
        return _uc_schematic_finite(formula, ap, fragment)
    if domain == ExampleDomain.FINITE:
        return _uc_finite(formula, ap, fragment)
    if domain == ExampleDomain.OMEGA:
        return _uc_omega(formula, ap, fragment)

    return _make_result(
        TheoremStatus.UNKNOWN, ConstructionStatus.UNSUPPORTED,
        formula, fragment, domain,
        reason=f"Domain {domain} is not handled.",
        theorem_reason="Unknown domain.",
        construction_reason="Unknown domain.",
    )


def _uc_transfinite(
    formula: Formula, ap: frozenset, fragment: Fragment, *,
    prune_examples: bool = True,
    pruning_mode: PruningMode | None = None,
) -> CharacterizationResult:
    frag_ext = Fragment(EXTENDED_MONOTONE_TRANSFINITE_FRAGMENT, ap)
    normalized = normalize_f_to_or_fs(formula)
    if in_fragment(normalized, frag_ext):
        return transfinite_characterization(formula, ap, prune_examples=prune_examples, pruning_mode=pruning_mode)
    return _make_result(
        TheoremStatus.UNKNOWN, ConstructionStatus.UNSUPPORTED,
        formula, fragment, ExampleDomain.TRANSFINITE,
        reason=(
            "Transfinite construction is implemented only for "
            "LTL_{F,FS,AND,OR,TOP,BOTTOM}. "
            "The given formula uses additional operators. "
            "No theorem is applied; characterizability is UNKNOWN for this formula."
        ),
        theorem_reason="No transfinite theorem covers formulas with these operators.",
        construction_reason="Formula outside supported transfinite fragment.",
        status_override=UCStatus.UNSUPPORTED,
    )


def _uc_schematic_finite(formula: Formula, ap: frozenset, fragment: Fragment) -> CharacterizationResult:
    frag_ext = Fragment(EXTENDED_MONOTONE_TRANSFINITE_FRAGMENT, ap)
    normalized = normalize_f_to_or_fs(formula)
    if in_fragment(normalized, frag_ext):
        return schematic_finite_characterization(formula, ap)
    return _make_result(
        TheoremStatus.UNKNOWN, ConstructionStatus.UNSUPPORTED,
        formula, fragment, ExampleDomain.SCHEMATIC_FINITE,
        reason="Schematic-finite construction requires LTL_{F,FS,AND,OR,TOP,BOTTOM}.",
        theorem_reason="No schematic-finite theorem covers formulas with these operators.",
        construction_reason="Formula outside supported schematic-finite fragment.",
        status_override=UCStatus.UNSUPPORTED,
    )


def _construct_propositional_finite(formula: Formula, ap: frozenset, fragment: Fragment) -> CharacterizationResult:
    """Trivial finite construction for propositional (non-temporal) formulas."""
    words = _all_words_upto_length(ap if ap else frozenset({"_"}), 1)
    examples = []
    for w in words:
        sat = _eval_on_tuple(formula, w)
        examples.append(LabeledExample(w, "+" if sat else "-"))
    pos = [e for e in examples if e.label == "+"]
    neg = [e for e in examples if e.label == "-"]
    return _make_result(
        TheoremStatus.ADMITS, ConstructionStatus.CONSTRUCTED,
        formula, fragment, ExampleDomain.FINITE,
        positive_examples=pos, negative_examples=neg,
        reason="Propositional formula is uniquely characterized by single-letter examples.",
        theorem_reason="Propositional formulas are trivially uniquely characterizable over finite words.",
        construction_reason="All single-letter words over 2^AP, labeled by formula evaluation.",
    )


def _uc_finite(formula: Formula, ap: frozenset, fragment: Fragment) -> CharacterizationResult:
    # Propositional (no temporal operators): trivially construct
    non_atom = fragment.allowed_ops - {ATOM}
    if not (non_atom & _TEMPORAL_OPS):
        return _construct_propositional_finite(formula, ap, fragment)

    theo_status, theo_reason, theo_ref = theorem_status_for_fragment(fragment, ExampleDomain.FINITE, ap)

    if theo_status == TheoremStatus.ADMITS:
        result = construct_finite_characterization(formula, fragment, ap)
        # Preserve theorem_reason/ref from our lookup even if construction set its own
        return result

    if theo_status == TheoremStatus.DOES_NOT_ADMIT:
        return _make_result(
            TheoremStatus.DOES_NOT_ADMIT, ConstructionStatus.UNSUPPORTED,
            formula, fragment, ExampleDomain.FINITE,
            reason=theo_reason,
            theorem_reason=theo_reason,
            construction_reason=(
                "Fragment does not admit characterizations; no sample exists at the fragment level."
            ),
            theorem_reference=theo_ref,
        )

    # UNKNOWN
    return _make_result(
        TheoremStatus.UNKNOWN, ConstructionStatus.UNSUPPORTED,
        formula, fragment, ExampleDomain.FINITE,
        reason=theo_reason,
        theorem_reason=theo_reason,
        construction_reason="No theorem applies; status unknown.",
        theorem_reference=theo_ref,
    )


def _uc_omega(formula: Formula, ap: frozenset, fragment: Fragment) -> CharacterizationResult:
    theo_status, theo_reason, theo_ref = theorem_status_for_fragment(fragment, ExampleDomain.OMEGA, ap)

    if theo_status == TheoremStatus.ADMITS:
        return _make_result(
            TheoremStatus.ADMITS, ConstructionStatus.NOT_IMPLEMENTED,
            formula, fragment, ExampleDomain.OMEGA,
            reason=(
                "LTL_{X,AND,OR,TOP,BOTTOM} admits finite omega-word characterizations "
                "(paper theorem), but no constructive algorithm is implemented yet."
            ),
            theorem_reason=theo_reason,
            construction_reason="Omega construction not yet implemented.",
            theorem_reference=theo_ref,
        )

    if theo_status == TheoremStatus.DOES_NOT_ADMIT:
        return _make_result(
            TheoremStatus.DOES_NOT_ADMIT, ConstructionStatus.UNSUPPORTED,
            formula, fragment, ExampleDomain.OMEGA,
            reason=theo_reason,
            theorem_reason=theo_reason,
            construction_reason="Fragment does not admit omega characterizations.",
            theorem_reference=theo_ref,
        )

    return _make_result(
        TheoremStatus.UNKNOWN, ConstructionStatus.UNSUPPORTED,
        formula, fragment, ExampleDomain.OMEGA,
        reason=theo_reason,
        theorem_reason=theo_reason,
        construction_reason="No omega theorem applies.",
        theorem_reference=theo_ref,
    )


# ---------------------------------------------------------------------------
# Characterization-fragment helper
# ---------------------------------------------------------------------------

# Maximal finite construction fragments, in dispatcher priority order.
_FINITE_CONSTRUCTION_FRAGS: list[frozenset] = [
    frozenset({X, NOT}),            # B15
    frozenset({FS, NOT}),           # B16
    frozenset({F, OR, TOP, BOTTOM}),  # B12
    frozenset({F, NOT, TOP, BOTTOM}), # B13
    frozenset({F, FS, X, TOP}),     # B14
    frozenset({FS, X, AND, TOP}),   # B11
]


def characterization_fragment_for_construction(
    formula: "Formula",
    domain: ExampleDomain,
    ap: "frozenset[str]",
) -> "Fragment | None":
    """
    Return the formula class (Fragment) relative to which the constructed
    sample uniquely identifies `formula`, or None when no construction applies.

    This is the *characterization fragment* — the set of operators that any
    competing formula is allowed to use.  It is typically larger than the
    formula's own minimal operator set.

    Transfinite / schematic-finite
        LTL_{F, FS, AND, OR, TOP, BOTTOM}

    Finite (one of B11–B16)
        The first maximal class (in dispatcher order) that contains every
        non-ATOM operator used by the formula.

    Omega (when implemented)
        LTL_{X, AND, OR, TOP, BOTTOM}

    The challenge section is hidden when construction_status != CONSTRUCTED,
    so callers can assume this function is only invoked for formulas that
    were actually successfully constructed.
    """
    if domain in (ExampleDomain.TRANSFINITE, ExampleDomain.SCHEMATIC_FINITE):
        normalized = normalize_f_to_or_fs(formula)
        frag_ext = Fragment(frozenset(EXTENDED_MONOTONE_TRANSFINITE_FRAGMENT), ap)
        if in_fragment(normalized, frag_ext):
            return frag_ext
        return None

    if domain == ExampleDomain.OMEGA:
        omega_ops = frozenset({X, AND, OR, TOP, BOTTOM})
        if (operators_of(formula) - {ATOM}) <= omega_ops:
            return Fragment(omega_ops, ap)
        return None

    if domain == ExampleDomain.FINITE:
        non_atom = operators_of(formula) - {ATOM}
        # Propositional: minimal fragment is characterization fragment.
        if not (non_atom & _TEMPORAL_OPS):
            return Fragment(frozenset(non_atom), ap)
        # Match against finite construction dispatcher order.
        for frag_ops in _FINITE_CONSTRUCTION_FRAGS:
            if non_atom <= frag_ops:
                return Fragment(frag_ops, ap)
        return None

    return None

"""
Fragment classification for LTL formulas.

Based on theorems from: "Characterizing LTL Formulas by Examples".

Key conservativeness guarantee:
- `finite_fragment_admits_characterizations` is a *fragment-level* statement.
  Returning False does NOT prove a specific formula has no teaching set;
  it only says the fragment as a whole does not admit characterizations.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .formula import (
    Formula, FormulaType,
    BinaryOperator, UnaryOperator,
)

# Convenient aliases so callers can write FS, AND, OR, etc.
Operator = FormulaType
ATOM    = FormulaType.ATOM
TOP     = FormulaType.TOP
BOTTOM  = FormulaType.BOT
NOT     = FormulaType.NOT
AND     = FormulaType.AND
OR      = FormulaType.OR
IMPLIES = FormulaType.IMPLIES
X       = FormulaType.NEXT
F       = FormulaType.FUTURE
FS      = FormulaType.STRICT_FUTURE
G       = FormulaType.GLOBAL
GS      = FormulaType.STRICT_GLOBAL
U       = FormulaType.UNTIL
RELEASE = FormulaType.RELEASE


@dataclass(frozen=True)
class Fragment:
    """
    LTL fragment described by allowed operators and ambient AP.

    `ap` is the full ambient alphabet; it may be larger than the APs
    occurring in any particular formula. This matters for canonical-example
    and dual constructions that depend on the whole alphabet.
    """
    allowed_ops: frozenset[Operator]
    ap: frozenset[str] = field(default_factory=frozenset)

    # Legacy interface
    def in_fragment(self, formula: Formula) -> bool:
        return in_fragment(formula, self)


# ---------------------------------------------------------------------------
# Operator / fragment utilities
# ---------------------------------------------------------------------------

def operators_of(formula: Formula) -> set[Operator]:
    """Collect every distinct FormulaType used in the AST (including ATOM)."""
    result: set[Operator] = set()

    def _visit(f: Formula) -> None:
        result.add(f.type)
        if isinstance(f, BinaryOperator):
            _visit(f.left_formula)
            _visit(f.right_formula)
        elif isinstance(f, UnaryOperator):
            _visit(f.formula)

    _visit(formula)
    return result


def in_fragment(formula: Formula, fragment: Fragment) -> bool:
    """True iff every operator of `formula` (except ATOM) is in `fragment.allowed_ops`."""
    return (operators_of(formula) - {ATOM}) <= fragment.allowed_ops


# ---------------------------------------------------------------------------
# Six maximal finite-word fragments (Theorem, |AP| >= 2)
# ---------------------------------------------------------------------------
_FINITE_MAXIMAL: list[frozenset[Operator]] = [
    frozenset({FS, X, AND, TOP}),
    frozenset({F, OR, TOP, BOTTOM}),
    frozenset({F, NOT, TOP, BOTTOM}),
    frozenset({F, FS, X, TOP}),
    frozenset({X, NOT}),
    frozenset({FS, NOT}),
]

# Constructive transfinite fragments
MONOTONE_TRANSFINITE_FRAGMENT          = frozenset({FS, AND, OR, TOP, BOTTOM})
EXTENDED_MONOTONE_TRANSFINITE_FRAGMENT = frozenset({F, FS, AND, OR, TOP, BOTTOM})

_TEMPORAL = {X, F, FS, G, GS, U, RELEASE}


def finite_fragment_admits_characterizations(fragment: Fragment) -> bool:
    """
    Fragment-level decision for finite-word characterizations.

    Returns True iff LTL_{allowed_ops}[AP] (|AP| >= 2) admits finite
    characterizations over finite words — i.e., allowed_ops (minus ATOM)
    is a subset of one of the six maximal positive fragments.

    IMPORTANT: False here is a fragment-level result. It does NOT prove
    that any specific formula in the fragment is not uniquely characterizable.
    """
    non_atom = fragment.allowed_ops - {ATOM}
    if not (non_atom & _TEMPORAL):
        return False
    return any(non_atom <= maximal for maximal in _FINITE_MAXIMAL)


def omega_fragment_admits_characterizations(fragment: Fragment) -> bool:
    """
    LTL_{X, AND, OR, TOP, BOTTOM}[AP] admits finite characterizations over
    words of length <= omega and over words of length exactly omega.
    """
    return (fragment.allowed_ops - {ATOM}) <= {X, AND, OR, TOP, BOTTOM}

"""Tests for ltl/fragment.py: operators_of, in_fragment, fragment classifiers."""
import pytest
from ltl import (
    Atom, Not, And, Or, Future, Strict_Future, Global, Next, Until,
    Top, Bottom, FormulaType,
    Fragment, operators_of, in_fragment,
    finite_fragment_admits_characterizations, omega_fragment_admits_characterizations,
    F, FS, X, AND, OR, NOT, TOP, BOTTOM, U, G, GS, ATOM, IMPLIES,
)


# ---------------------------------------------------------------------------
# operators_of
# ---------------------------------------------------------------------------

def test_operators_of_atom():
    assert operators_of(Atom("p")) == {FormulaType.ATOM}


def test_operators_of_not_atom():
    assert operators_of(Not(Atom("p"))) == {FormulaType.ATOM, FormulaType.NOT}


def test_operators_of_and():
    f = And(Atom("p"), Atom("q"))
    assert operators_of(f) == {FormulaType.ATOM, FormulaType.AND}


def test_operators_of_fs():
    f = Strict_Future(Atom("p"))
    assert operators_of(f) == {FormulaType.ATOM, FormulaType.STRICT_FUTURE}


def test_operators_of_f():
    f = Future(Atom("p"))
    assert operators_of(f) == {FormulaType.ATOM, FormulaType.FUTURE}


def test_operators_of_x():
    f = Next(Atom("p"))
    assert operators_of(f) == {FormulaType.ATOM, FormulaType.NEXT}


def test_operators_of_until():
    f = Until(Atom("p"), Atom("q"))
    assert operators_of(f) == {FormulaType.ATOM, FormulaType.UNTIL}


def test_operators_of_nested():
    # F(p & FS q)
    f = Future(And(Atom("p"), Strict_Future(Atom("q"))))
    ops = operators_of(f)
    assert FormulaType.FUTURE in ops
    assert FormulaType.AND in ops
    assert FormulaType.STRICT_FUTURE in ops
    assert FormulaType.ATOM in ops


def test_operators_of_top():
    assert operators_of(Top()) == {FormulaType.TOP}


def test_operators_of_bottom():
    assert operators_of(Bottom()) == {FormulaType.BOT}


# ---------------------------------------------------------------------------
# in_fragment
# ---------------------------------------------------------------------------

def test_in_fragment_atom_always():
    frag = Fragment(frozenset({FS}), frozenset({"p"}))
    assert in_fragment(Atom("p"), frag)


def test_in_fragment_fs_ok():
    frag = Fragment(frozenset({FS, AND}), frozenset({"p", "q"}))
    assert in_fragment(Strict_Future(Atom("p")), frag)


def test_in_fragment_f_not_in_fs_frag():
    frag = Fragment(frozenset({FS, AND}), frozenset({"p"}))
    assert not in_fragment(Future(Atom("p")), frag)


def test_in_fragment_negation():
    frag = Fragment(frozenset({NOT}), frozenset({"p"}))
    assert in_fragment(Not(Atom("p")), frag)
    assert not in_fragment(And(Atom("p"), Atom("q")), frag)


def test_in_fragment_until_not_in():
    frag = Fragment(frozenset({F, AND}), frozenset({"p", "q"}))
    assert not in_fragment(Until(Atom("p"), Atom("q")), frag)


# ---------------------------------------------------------------------------
# finite_fragment_admits_characterizations
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("ops,expected", [
    # Six positive maximal fragments
    (frozenset({FS, X, AND, TOP}),        True),
    (frozenset({F, OR, TOP, BOTTOM}),     True),
    (frozenset({F, NOT, TOP, BOTTOM}),    True),
    (frozenset({F, FS, X, TOP}),          True),
    (frozenset({X, NOT}),                 True),
    (frozenset({FS, NOT}),                True),
    # Sub-fragments of positive ones
    (frozenset({FS, AND}),                True),   # ⊆ {FS, X, AND, TOP}
    (frozenset({F, OR}),                  True),   # ⊆ {F, OR, TOP, BOTTOM}
    (frozenset({X}),                      True),   # ⊆ multiple
    # Negative cases
    (frozenset({F, AND}),                 False),  # F+AND is not in any maximal
    (frozenset({X, OR}),                  False),  # X+OR not in any maximal
    (frozenset({U, X}),                   False),  # U not in any maximal
    (frozenset({G, AND}),                 False),  # G not in any maximal
    (frozenset({F, AND, OR}),             False),  # F+AND not covered
])
def test_finite_fragment_admits(ops, expected):
    frag = Fragment(ops, frozenset({"p", "q"}))
    assert finite_fragment_admits_characterizations(frag) == expected


def test_finite_fragment_no_temporal():
    frag = Fragment(frozenset({AND, OR}), frozenset({"p", "q"}))
    assert not finite_fragment_admits_characterizations(frag)


# ---------------------------------------------------------------------------
# omega_fragment_admits_characterizations
# ---------------------------------------------------------------------------

def test_omega_admits_x_and_or():
    frag = Fragment(frozenset({X, AND, OR}), frozenset({"p", "q"}))
    assert omega_fragment_admits_characterizations(frag)


def test_omega_admits_pure_x():
    frag = Fragment(frozenset({X}), frozenset({"p"}))
    assert omega_fragment_admits_characterizations(frag)


def test_omega_does_not_admit_f():
    frag = Fragment(frozenset({F, AND}), frozenset({"p", "q"}))
    assert not omega_fragment_admits_characterizations(frag)

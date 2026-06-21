"""Tests for finite unique-characterization constructions (Parts E-J, M)."""
import pytest
from ltl import (
    Atom, And, Or, Future, Strict_Future, Next, Top, Bottom, Not,
    Fragment, FormulaParser,
    TheoremStatus, ConstructionStatus, UCStatus, ExampleDomain,
    unique_characterization, construct_finite_characterization,
    F, FS, X, AND, OR, NOT, TOP, BOTTOM,
)

AP2 = frozenset({"p", "q"})
AP3 = frozenset({"p", "q", "r"})
p = Atom("p")
q = Atom("q")


def _uc_finite(formula, ap=AP2):
    return unique_characterization(formula, ap=ap, domain=ExampleDomain.FINITE)


def _check_constructed(result):
    assert result.theorem_status == TheoremStatus.ADMITS, f"Expected ADMITS, got {result.theorem_status}: {result.theorem_reason}"
    assert result.construction_status == ConstructionStatus.CONSTRUCTED, f"Expected CONSTRUCTED, got {result.construction_status}: {result.construction_reason}"
    assert result.status == UCStatus.CHARACTERIZABLE_AND_CONSTRUCTED


def _check_admits_or_constructed(result):
    assert result.theorem_status == TheoremStatus.ADMITS
    assert result.construction_status in (ConstructionStatus.CONSTRUCTED, ConstructionStatus.NOT_IMPLEMENTED)


# ---------------------------------------------------------------------------
# B15: {X, NOT}
# ---------------------------------------------------------------------------

def test_b15_x_p():
    r = _uc_finite(Next(p))
    _check_constructed(r)
    assert r.positive_examples or r.negative_examples


def test_b15_x0_p():
    # X0 p = NOT X NOT p
    formula = Not(Next(Not(p)))
    r = _uc_finite(formula)
    _check_constructed(r)


def test_b15_x_not_p():
    r = _uc_finite(Next(Not(p)))
    _check_constructed(r)


def test_b15_x_x_p():
    r = _uc_finite(Next(Next(p)))
    _check_constructed(r)


def test_b15_distinguishes_x_from_x0():
    """X p and X0 p have different signatures."""
    xp = Next(p)
    x0p = Not(Next(Not(p)))
    r_xp = _uc_finite(xp)
    r_x0p = _uc_finite(x0p)
    # Extract words from each result
    words_xp = {e.example for e in r_xp.positive_examples + r_xp.negative_examples}
    words_x0p = {e.example for e in r_x0p.positive_examples + r_x0p.negative_examples}
    # At least one distinguishing word (single empty-set letter)
    empty_word = (frozenset(),)
    # X p should be neg on empty word; X0 p should be pos on empty word
    from ltl.unique_characterization import _eval_on_tuple
    assert not _eval_on_tuple(xp, empty_word), "X p should be false on single-letter empty word"
    assert _eval_on_tuple(x0p, empty_word), "X0 p should be true on single-letter empty word"


def test_b15_labels_correct():
    """All labeled examples must have correct labels."""
    from ltl.unique_characterization import _eval_on_tuple
    formula = Next(p)
    r = _uc_finite(formula)
    for ex in r.positive_examples:
        assert _eval_on_tuple(formula, ex.example), f"Positive example {ex.example} should satisfy formula"
    for ex in r.negative_examples:
        assert not _eval_on_tuple(formula, ex.example), f"Negative example {ex.example} should not satisfy formula"


# ---------------------------------------------------------------------------
# B16: {FS, NOT}
# ---------------------------------------------------------------------------

def test_b16_fs_p():
    r = _uc_finite(Strict_Future(p))
    _check_constructed(r)


def test_b16_fs_not_p():
    r = _uc_finite(Strict_Future(Not(p)))
    _check_constructed(r)


def test_b16_ghat_p():
    # Ghat p = NOT FS NOT p
    ghat_p = Not(Strict_Future(Not(p)))
    r = _uc_finite(ghat_p)
    _check_constructed(r)


def test_b16_fs_fs_p():
    r = _uc_finite(Strict_Future(Strict_Future(p)))
    _check_constructed(r)


def test_b16_labels_correct():
    from ltl.unique_characterization import _eval_on_tuple
    formula = Strict_Future(p)
    r = _uc_finite(formula)
    for ex in r.positive_examples:
        assert _eval_on_tuple(formula, ex.example), f"Positive {ex.example} should satisfy FS p"
    for ex in r.negative_examples:
        assert not _eval_on_tuple(formula, ex.example), f"Negative {ex.example} should not satisfy FS p"


# ---------------------------------------------------------------------------
# B12: {F, OR, TOP, BOTTOM}
# ---------------------------------------------------------------------------

def test_b12_atom_p():
    r = _uc_finite(p)
    _check_constructed(r)


def test_b12_f_p():
    r = _uc_finite(Future(p))
    _check_constructed(r)


def test_b12_p_or_f_q():
    r = _uc_finite(Or(p, Future(q)))
    _check_constructed(r)


def test_b12_bottom():
    r = _uc_finite(Bottom())
    _check_constructed(r)
    assert not r.positive_examples or all(e.label == "+" for e in r.positive_examples)


def test_b12_top():
    r = _uc_finite(Top())
    _check_constructed(r)


def test_b12_f_p_or_q():
    r = _uc_finite(Future(Or(p, q)))
    _check_constructed(r)


def test_b12_labels_correct():
    from ltl.unique_characterization import _eval_on_tuple
    formula = Or(p, Future(q))
    r = _uc_finite(formula)
    for ex in r.positive_examples:
        assert _eval_on_tuple(formula, ex.example), f"Positive {ex.example} should satisfy formula"
    for ex in r.negative_examples:
        assert not _eval_on_tuple(formula, ex.example), f"Negative {ex.example} should not satisfy formula"


# ---------------------------------------------------------------------------
# B13: {F, NOT, TOP, BOTTOM}
# ---------------------------------------------------------------------------

def test_b13_p():
    r = _uc_finite(p)
    _check_constructed(r)


def test_b13_not_p():
    r = _uc_finite(Not(p))
    _check_constructed(r)


def test_b13_f_p():
    r = _uc_finite(Future(p))
    _check_constructed(r)


def test_b13_g_p():
    # G p = NOT F NOT p
    gp = Not(Future(Not(p)))
    r = _uc_finite(gp)
    _check_constructed(r)


def test_b13_not_f_p():
    r = _uc_finite(Not(Future(p)))
    _check_constructed(r)


def test_b13_labels_correct():
    from ltl.unique_characterization import _eval_on_tuple
    formula = Not(Future(Not(p)))  # G p
    r = _uc_finite(formula)
    for ex in r.positive_examples:
        assert _eval_on_tuple(formula, ex.example), f"Positive {ex.example} fail"
    for ex in r.negative_examples:
        assert not _eval_on_tuple(formula, ex.example), f"Negative {ex.example} fail"


# ---------------------------------------------------------------------------
# B14: {F, FS, X, TOP}
# ---------------------------------------------------------------------------

def test_b14_p():
    r = _uc_finite(p)
    _check_constructed(r)


def test_b14_x_p():
    r = _uc_finite(Next(p))
    _check_constructed(r)


def test_b14_f_p():
    r = _uc_finite(Future(p))
    _check_constructed(r)


def test_b14_fs_p():
    r = _uc_finite(Strict_Future(p))
    _check_constructed(r)


def test_b14_x_f_p():
    r = _uc_finite(Next(Future(p)))
    _check_constructed(r)


def test_b14_x_top():
    r = _uc_finite(Next(Top()))
    _check_constructed(r)


def test_b14_labels_correct():
    from ltl.unique_characterization import _eval_on_tuple
    formula = Next(Future(p))
    r = _uc_finite(formula)
    for ex in r.positive_examples:
        assert _eval_on_tuple(formula, ex.example), f"Positive {ex.example} fail"
    for ex in r.negative_examples:
        assert not _eval_on_tuple(formula, ex.example), f"Negative {ex.example} fail"


# ---------------------------------------------------------------------------
# B11: {FS, X, AND, TOP}
# ---------------------------------------------------------------------------

def test_b11_p():
    r = _uc_finite(p)
    _check_admits_or_constructed(r)


def test_b11_x_p():
    r = _uc_finite(Next(p))
    _check_admits_or_constructed(r)


def test_b11_fs_p():
    r = _uc_finite(Strict_Future(p))
    _check_admits_or_constructed(r)


def test_b11_p_and_x_q():
    r = _uc_finite(And(p, Next(q)))
    _check_admits_or_constructed(r)


def test_b11_fs_p_and_x_q():
    r = _uc_finite(And(Strict_Future(p), Next(q)))
    _check_admits_or_constructed(r)


def test_b11_never_claims_does_not_admit():
    """B11 must NEVER return DOES_NOT_ADMIT just because construction fails."""
    formulas = [
        p,
        Next(p),
        Strict_Future(p),
        And(p, Next(q)),
        And(Strict_Future(p), Next(q)),
    ]
    for formula in formulas:
        r = _uc_finite(formula)
        assert r.theorem_status != TheoremStatus.DOES_NOT_ADMIT, (
            f"B11 returned DOES_NOT_ADMIT for {formula}, which is wrong"
        )


def test_b11_labels_correct_when_constructed():
    from ltl.unique_characterization import _eval_on_tuple
    formula = And(p, Next(q))
    r = _uc_finite(formula)
    if r.construction_status == ConstructionStatus.CONSTRUCTED:
        for ex in r.positive_examples:
            assert _eval_on_tuple(formula, ex.example), f"Positive {ex.example} fail"
        for ex in r.negative_examples:
            assert not _eval_on_tuple(formula, ex.example), f"Negative {ex.example} fail"


# ---------------------------------------------------------------------------
# General: theorem_status never misidentifies
# ---------------------------------------------------------------------------

def test_does_not_admit_has_no_examples():
    formula = And(Future(p), Future(q))
    r = _uc_finite(formula)
    if r.theorem_status == TheoremStatus.DOES_NOT_ADMIT:
        assert r.positive_examples == []
        assert r.negative_examples == []


def test_admits_and_not_implemented_has_no_examples():
    formula = Next(p)
    r = unique_characterization(formula, ap=AP2, domain=ExampleDomain.OMEGA)
    assert r.theorem_status == TheoremStatus.ADMITS
    assert r.construction_status == ConstructionStatus.NOT_IMPLEMENTED
    assert r.positive_examples == []
    assert r.negative_examples == []

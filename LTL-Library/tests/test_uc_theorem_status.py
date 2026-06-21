"""Tests for theorem-status determination (Part M)."""
import pytest
from ltl import (
    Atom, And, Or, Future, Strict_Future, Next, Top, Bottom, Not,
    Fragment,
    TheoremStatus, ConstructionStatus, UCStatus, ExampleDomain,
    unique_characterization,
    theorem_status_for_fragment,
    F, FS, X, AND, OR, NOT, TOP, BOTTOM, G, GS,
)

AP2 = frozenset({"p", "q"})
AP3 = frozenset({"p", "q", "r"})


# ---------------------------------------------------------------------------
# theorem_status_for_fragment — finite domain
# ---------------------------------------------------------------------------

def _frag(ops, ap=AP2):
    return Fragment(frozenset(ops), ap)


def test_finite_x_not_admits():
    status, reason, ref = theorem_status_for_fragment(_frag({X, NOT}), ExampleDomain.FINITE, AP2)
    assert status == TheoremStatus.ADMITS


def test_finite_fs_not_admits():
    status, _, _ = theorem_status_for_fragment(_frag({FS, NOT}), ExampleDomain.FINITE, AP2)
    assert status == TheoremStatus.ADMITS


def test_finite_fs_x_and_top_admits():
    status, _, _ = theorem_status_for_fragment(_frag({FS, X, AND, TOP}), ExampleDomain.FINITE, AP2)
    assert status == TheoremStatus.ADMITS


def test_finite_f_or_top_bottom_admits():
    status, _, _ = theorem_status_for_fragment(_frag({F, OR, TOP, BOTTOM}), ExampleDomain.FINITE, AP2)
    assert status == TheoremStatus.ADMITS


def test_finite_f_not_top_bottom_admits():
    status, _, _ = theorem_status_for_fragment(_frag({F, NOT, TOP, BOTTOM}), ExampleDomain.FINITE, AP2)
    assert status == TheoremStatus.ADMITS


def test_finite_f_fs_x_top_admits():
    status, _, _ = theorem_status_for_fragment(_frag({F, FS, X, TOP}), ExampleDomain.FINITE, AP2)
    assert status == TheoremStatus.ADMITS


def test_finite_f_and_does_not_admit():
    status, reason, _ = theorem_status_for_fragment(_frag({F, AND}), ExampleDomain.FINITE, AP2)
    assert status == TheoremStatus.DOES_NOT_ADMIT
    assert "not" in reason.lower()


def test_finite_x_or_does_not_admit():
    status, _, _ = theorem_status_for_fragment(_frag({X, OR}), ExampleDomain.FINITE, AP2)
    assert status == TheoremStatus.DOES_NOT_ADMIT


def test_finite_fs_or_does_not_admit():
    status, _, _ = theorem_status_for_fragment(_frag({FS, OR}), ExampleDomain.FINITE, AP2)
    assert status == TheoremStatus.DOES_NOT_ADMIT


def test_finite_until_unknown():
    from ltl import U
    status, _, _ = theorem_status_for_fragment(_frag({U}), ExampleDomain.FINITE, AP2)
    assert status == TheoremStatus.DOES_NOT_ADMIT or status == TheoremStatus.UNKNOWN


def test_finite_single_ap_unknown():
    frag = Fragment(frozenset({X, NOT}), frozenset({"p"}))
    status, reason, _ = theorem_status_for_fragment(frag, ExampleDomain.FINITE, frozenset({"p"}))
    assert status == TheoremStatus.UNKNOWN
    assert "|AP| >= 2" in reason


# ---------------------------------------------------------------------------
# theorem_status_for_fragment — omega domain
# ---------------------------------------------------------------------------

def test_omega_x_and_or_top_bottom_admits():
    status, _, _ = theorem_status_for_fragment(_frag({X, AND, OR, TOP, BOTTOM}), ExampleDomain.OMEGA, AP2)
    assert status == TheoremStatus.ADMITS


def test_omega_f_and_ap3_does_not_admit():
    frag = Fragment(frozenset({F, AND}), AP3)
    status, _, _ = theorem_status_for_fragment(frag, ExampleDomain.OMEGA, AP3)
    assert status == TheoremStatus.DOES_NOT_ADMIT


def test_omega_other_unknown():
    status, _, _ = theorem_status_for_fragment(_frag({FS, OR}), ExampleDomain.OMEGA, AP2)
    assert status == TheoremStatus.UNKNOWN


# ---------------------------------------------------------------------------
# theorem_status_for_fragment — transfinite domain
# ---------------------------------------------------------------------------

def test_transfinite_fs_and_or_top_bottom_admits():
    status, _, _ = theorem_status_for_fragment(_frag({FS, AND, OR, TOP, BOTTOM}), ExampleDomain.TRANSFINITE, AP2)
    assert status == TheoremStatus.ADMITS


def test_transfinite_f_fs_and_or_top_bottom_admits():
    status, _, _ = theorem_status_for_fragment(_frag({F, FS, AND, OR, TOP, BOTTOM}), ExampleDomain.TRANSFINITE, AP2)
    assert status == TheoremStatus.ADMITS


# ---------------------------------------------------------------------------
# unique_characterization — theorem_status field
# ---------------------------------------------------------------------------

def test_uc_finite_f_and_gives_does_not_admit():
    formula = And(Future(Atom("p")), Future(Atom("q")))
    result = unique_characterization(formula, ap=AP2, domain=ExampleDomain.FINITE)
    assert result.theorem_status == TheoremStatus.DOES_NOT_ADMIT
    assert result.construction_status == ConstructionStatus.UNSUPPORTED
    assert result.status == UCStatus.FRAGMENT_DOES_NOT_ADMIT


def test_uc_finite_x_not_admits():
    formula = Next(Atom("p"))
    result = unique_characterization(formula, ap=AP2, domain=ExampleDomain.FINITE)
    assert result.theorem_status == TheoremStatus.ADMITS


def test_uc_omega_x_and_or_admits():
    formula = Next(And(Atom("p"), Atom("q")))
    result = unique_characterization(formula, ap=AP2, domain=ExampleDomain.OMEGA)
    assert result.theorem_status == TheoremStatus.ADMITS
    assert result.construction_status == ConstructionStatus.NOT_IMPLEMENTED


def test_uc_transfinite_fs_or_and_top_bottom_admits_constructed():
    formula = Strict_Future(And(Atom("p"), Atom("q")))
    result = unique_characterization(formula, ap=AP2, domain=ExampleDomain.TRANSFINITE)
    assert result.theorem_status == TheoremStatus.ADMITS
    assert result.construction_status == ConstructionStatus.CONSTRUCTED


def test_uc_does_not_confuse_not_implemented_with_does_not_admit():
    """Key invariant: ADMITS + NOT_IMPLEMENTED != DOES_NOT_ADMIT."""
    formula = Next(Atom("p"))
    result = unique_characterization(formula, ap=AP2, domain=ExampleDomain.OMEGA)
    assert result.theorem_status == TheoremStatus.ADMITS
    assert result.construction_status != ConstructionStatus.UNSUPPORTED
    # ADMITS + NOT_IMPLEMENTED is not DOES_NOT_ADMIT
    assert result.theorem_status != TheoremStatus.DOES_NOT_ADMIT


def test_uc_until_transfinite_has_unknown_theorem():
    from ltl import Until
    formula = Until(Atom("p"), Atom("q"))
    result = unique_characterization(formula, ap=AP2, domain=ExampleDomain.TRANSFINITE)
    assert result.theorem_status == TheoremStatus.UNKNOWN
    # Must NOT claim does_not_admit
    assert result.theorem_status != TheoremStatus.DOES_NOT_ADMIT


def test_uc_result_has_theorem_fields():
    formula = Strict_Future(Atom("p"))
    result = unique_characterization(formula, ap=AP2, domain=ExampleDomain.TRANSFINITE)
    assert hasattr(result, "theorem_status")
    assert hasattr(result, "construction_status")
    assert hasattr(result, "theorem_reason")
    assert hasattr(result, "construction_reason")
    assert isinstance(result.theorem_status, TheoremStatus)
    assert isinstance(result.construction_status, ConstructionStatus)

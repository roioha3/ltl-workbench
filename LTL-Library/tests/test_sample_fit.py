"""
Tests for ltl.sample_fit.check_formula_fits_sample and
ltl.unique_characterization.characterization_fragment_for_construction.
"""
from ltl import (
    FormulaParser, ExampleDomain,
    SampleFitStatus, check_formula_fits_sample,
    unique_characterization,
    characterization_fragment_for_construction,
    F, FS, AND, OR, TOP, BOTTOM, X, NOT,
)

AP_PQ = frozenset({"p", "q"})


def _fmt_example(e):
    if isinstance(e, tuple):
        parts = []
        for letter in e:
            parts.append("{}" if not letter else "{" + ",".join(sorted(letter)) + "}")
        return "".join(parts)
    return str(e)


def _construct(formula_text, ap=AP_PQ, prune_examples=True):
    formula = FormulaParser().parse_string(formula_text)
    result = unique_characterization(
        formula, ap=ap, domain=ExampleDomain.TRANSFINITE, prune_examples=prune_examples,
    )
    pos = [_fmt_example(e.example) for e in result.positive_examples]
    neg = [_fmt_example(e.example) for e in result.negative_examples]
    return pos, neg


# ---------------------------------------------------------------------------
# Equal candidate fits every example
# ---------------------------------------------------------------------------

def test_equal_candidate_fits():
    pos, neg = _construct("F(p & q)")
    r = check_formula_fits_sample("F(p & q)", pos, neg, domain=ExampleDomain.TRANSFINITE, ap=AP_PQ)
    assert r.status == SampleFitStatus.FITS
    assert r.fits_sample is True
    assert r.positive_violations == []
    assert r.negative_violations == []
    assert r.total_violations == 0


def test_equal_candidate_different_syntax_still_fits():
    pos, neg = _construct("F(p & q)")
    # Same formula, re-derived independently by the parser; must still fit.
    r = check_formula_fits_sample("F (p&q)", pos, neg, domain=ExampleDomain.TRANSFINITE, ap=AP_PQ)
    assert r.status == SampleFitStatus.FITS


# ---------------------------------------------------------------------------
# Candidate violating a positive example
# ---------------------------------------------------------------------------

def test_candidate_violates_positive_example():
    pos, neg = _construct("p")
    # "q" does not satisfy the positive example "{p}".
    r = check_formula_fits_sample("q", pos, neg, domain=ExampleDomain.TRANSFINITE, ap=AP_PQ)
    assert r.status == SampleFitStatus.DOES_NOT_FIT
    assert r.fits_sample is False
    assert 0 in r.positive_violations
    assert r.positive_results[0].satisfies_candidate is False
    assert r.positive_results[0].fits_label is False


# ---------------------------------------------------------------------------
# Candidate satisfying a negative example
# ---------------------------------------------------------------------------

def test_candidate_satisfies_negative_example():
    pos, neg = _construct("F(p & q)")
    r = check_formula_fits_sample("F p", pos, neg, domain=ExampleDomain.TRANSFINITE, ap=AP_PQ)
    assert r.status == SampleFitStatus.DOES_NOT_FIT
    assert r.negative_violations  # at least one negative example satisfied by "F p"
    for i in r.negative_violations:
        assert r.negative_results[i].satisfies_candidate is True
        assert r.negative_results[i].fits_label is False


# ---------------------------------------------------------------------------
# Returned violation indices are correct
# ---------------------------------------------------------------------------

def test_violation_indices_match_chip_positions():
    pos = ["{p}", "{q}"]
    neg = ["{}"]
    # "p" satisfies {p} (index 0, fits) but not {q} (index 1, violates).
    r = check_formula_fits_sample("p", pos, neg, domain=ExampleDomain.TRANSFINITE, ap=AP_PQ)
    assert r.positive_violations == [1]
    assert r.positive_results[0].fits_label is True
    assert r.positive_results[1].fits_label is False
    assert r.positive_results[1].example == "{q}"


# ---------------------------------------------------------------------------
# Mixed positive and negative violations
# ---------------------------------------------------------------------------

def test_mixed_violations():
    pos = ["{p}", "{q}"]
    neg = ["{p}", "{q}"]
    r = check_formula_fits_sample("p", pos, neg, domain=ExampleDomain.TRANSFINITE, ap=AP_PQ)
    assert r.status == SampleFitStatus.DOES_NOT_FIT
    assert r.positive_violations == [1]   # {q} does not satisfy "p"
    assert r.negative_violations == [0]   # {p} satisfies "p" but is labeled negative
    assert r.total_violations == 2


# ---------------------------------------------------------------------------
# Omega concrete sample
# ---------------------------------------------------------------------------

def test_omega_concrete_sample_fits():
    r = check_formula_fits_sample(
        "X p", ["({p})^omega"], ["({q})^omega"],
        domain=ExampleDomain.OMEGA, ap=AP_PQ,
    )
    assert r.status == SampleFitStatus.FITS


def test_omega_concrete_sample_violation():
    r = check_formula_fits_sample(
        "X q", ["({p})^omega"], ["({q})^omega"],
        domain=ExampleDomain.OMEGA, ap=AP_PQ,
    )
    assert r.status == SampleFitStatus.DOES_NOT_FIT
    assert r.positive_violations == [0]


# ---------------------------------------------------------------------------
# Transfinite concrete sample (with displayed "·" separators)
# ---------------------------------------------------------------------------

def test_transfinite_sample_with_display_separators():
    pos, neg = _construct("F(p & q)")
    assert any("·" in n or "^" in n for n in neg)  # sanity: negatives are nontrivial transfinite words
    r = check_formula_fits_sample("F(p & q)", pos, neg, domain=ExampleDomain.TRANSFINITE, ap=AP_PQ)
    assert r.status == SampleFitStatus.FITS
    # Every negative example must have been parsed and evaluated (no FAILED).
    assert len(r.negative_results) == len(neg)


# ---------------------------------------------------------------------------
# Schematic returns UNSUPPORTED (no exact checker exists)
# ---------------------------------------------------------------------------

def test_schematic_returns_unsupported():
    r = check_formula_fits_sample(
        "F p", ["{p}"], ["({q})*"],
        domain=ExampleDomain.SCHEMATIC_FINITE, ap=AP_PQ,
    )
    assert r.status == SampleFitStatus.UNSUPPORTED
    assert r.fits_sample is None
    assert "not yet implemented" in r.reason


# ---------------------------------------------------------------------------
# Invalid candidate formula
# ---------------------------------------------------------------------------

def test_invalid_candidate_formula_returns_failed():
    r = check_formula_fits_sample(
        "F(p &", ["{p}"], [],
        domain=ExampleDomain.TRANSFINITE, ap=AP_PQ,
    )
    assert r.status == SampleFitStatus.FAILED
    assert r.fits_sample is None
    assert "Cannot parse candidate formula" in r.reason


def test_unparseable_example_returns_failed():
    r = check_formula_fits_sample(
        "F p", ["not a valid word!!"], [],
        domain=ExampleDomain.TRANSFINITE, ap=AP_PQ,
    )
    assert r.status == SampleFitStatus.FAILED
    assert r.fits_sample is None


# ---------------------------------------------------------------------------
# Limits
# ---------------------------------------------------------------------------

def test_too_many_examples_returns_failed():
    r = check_formula_fits_sample(
        "p", ["{p}"] * 501, [],
        domain=ExampleDomain.TRANSFINITE, ap=AP_PQ,
    )
    assert r.status == SampleFitStatus.FAILED
    assert "Too many examples" in r.reason


def test_example_too_long_returns_failed():
    r = check_formula_fits_sample(
        "p", ["{p}" * 200], [],
        domain=ExampleDomain.TRANSFINITE, ap=AP_PQ,
    )
    assert r.status == SampleFitStatus.FAILED
    assert "maximum length" in r.reason


# ---------------------------------------------------------------------------
# Deterministic ordering
# ---------------------------------------------------------------------------

def test_deterministic_ordering():
    pos, neg = _construct("F(p & q)")
    r1 = check_formula_fits_sample("F p", pos, neg, domain=ExampleDomain.TRANSFINITE, ap=AP_PQ)
    r2 = check_formula_fits_sample("F p", pos, neg, domain=ExampleDomain.TRANSFINITE, ap=AP_PQ)
    assert r1.positive_violations == r2.positive_violations
    assert r1.negative_violations == r2.negative_violations
    assert [e.example for e in r1.positive_results] == [e.example for e in r2.positive_results]
    assert [e.example for e in r1.negative_results] == [e.example for e in r2.negative_results]


# ---------------------------------------------------------------------------
# Candidate display string
# ---------------------------------------------------------------------------

def test_candidate_formula_field_is_canonical_string():
    pos, neg = _construct("p")
    r = check_formula_fits_sample("p", pos, neg, domain=ExampleDomain.TRANSFINITE, ap=AP_PQ)
    formula = FormulaParser().parse_string("p")
    assert r.candidate_formula == str(formula)


# ---------------------------------------------------------------------------
# characterization_fragment_for_construction
# ---------------------------------------------------------------------------

AP_PQR = frozenset({"p", "q", "r"})

_EXTENDED_TRANSFINITE = frozenset({F, FS, AND, OR, TOP, BOTTOM})


def _parse(text: str):
    return FormulaParser().parse_string(text)


def test_transfinite_characterization_fragment_is_extended_monotone():
    """Transfinite domain always uses LTL_{F, FS, AND, OR, TOP, BOTTOM}."""
    formula = _parse("F(p & q)")
    frag = characterization_fragment_for_construction(formula, ExampleDomain.TRANSFINITE, AP_PQ)
    assert frag is not None
    assert frag.allowed_ops == _EXTENDED_TRANSFINITE


def test_schematic_characterization_fragment_same_as_transfinite():
    formula = _parse("FS(p & q)")
    frag = characterization_fragment_for_construction(formula, ExampleDomain.SCHEMATIC_FINITE, AP_PQ)
    assert frag is not None
    assert frag.allowed_ops == _EXTENDED_TRANSFINITE


def test_transfinite_fragment_includes_f_even_when_formula_minimal_is_f_and():
    """Regression: minimal {F, AND} must not limit the characterization fragment."""
    formula = _parse("F(p & q & F(r & F(p & q)))")
    frag = characterization_fragment_for_construction(formula, ExampleDomain.TRANSFINITE, AP_PQR)
    assert frag is not None
    # FS and OR are in the characterization fragment even though not in the formula
    assert FS in frag.allowed_ops
    assert OR in frag.allowed_ops


def test_candidate_in_larger_class_than_minimal():
    """
    Regression: F(p & q & F(r & F(p & q))) challenged with
    F(p & q & F(r & (FS(p & q) | (p & q)))).

    The candidate's operators are {F, FS, AND, OR} — outside the target's
    minimal fragment {F, AND} but inside the characterization fragment
    {F, FS, AND, OR, TOP, BOTTOM}.
    """
    pos, neg = _construct("F(p & q & F(r & F(p & q)))", ap=AP_PQR)
    r = check_formula_fits_sample(
        "F(p & q & F(r & (FS(p & q) | (p & q))))",
        pos, neg,
        domain=ExampleDomain.TRANSFINITE, ap=AP_PQR,
    )
    assert r.status == SampleFitStatus.FITS
    assert r.fits_sample is True

    frag = characterization_fragment_for_construction(
        _parse("F(p & q & F(r & F(p & q)))"),
        ExampleDomain.TRANSFINITE, AP_PQR,
    )
    assert frag is not None
    candidate = _parse("F(p & q & F(r & (FS(p & q) | (p & q))))")
    from ltl import in_fragment
    assert in_fragment(candidate, frag) is True


def test_candidate_outside_class_by_operator():
    """Candidate using X is outside the transfinite characterization fragment."""
    formula = _parse("F(p & q)")
    frag = characterization_fragment_for_construction(formula, ExampleDomain.TRANSFINITE, AP_PQ)
    assert frag is not None
    candidate = _parse("X p")
    from ltl import in_fragment
    assert in_fragment(candidate, frag) is False


def test_finite_b16_characterization_fragment():
    """FS p routes to B16 {FS, NOT}; characterization fragment must be {FS, NOT}."""
    formula = _parse("FS p")
    frag = characterization_fragment_for_construction(formula, ExampleDomain.FINITE, AP_PQ)
    assert frag is not None
    assert frag.allowed_ops == frozenset({FS, NOT})


def test_finite_b15_characterization_fragment():
    """X p routes to B15 {X, NOT}."""
    formula = _parse("X p")
    frag = characterization_fragment_for_construction(formula, ExampleDomain.FINITE, AP_PQ)
    assert frag is not None
    assert frag.allowed_ops == frozenset({X, NOT})


def test_finite_b12_characterization_fragment():
    """F p routes to B12 {F, OR, TOP, BOTTOM} (before B13 {F, NOT, TOP, BOTTOM})."""
    formula = _parse("F p")
    frag = characterization_fragment_for_construction(formula, ExampleDomain.FINITE, AP_PQ)
    assert frag is not None
    # {F} is a subset of both B12 and B13, but dispatcher tries B12 first
    assert frag.allowed_ops == frozenset({F, OR, TOP, BOTTOM})


def test_unsupported_formula_returns_none():
    """Formula with U (not in any supported fragment) gives None."""
    formula = _parse("p U q")
    frag = characterization_fragment_for_construction(formula, ExampleDomain.TRANSFINITE, AP_PQ)
    assert frag is None

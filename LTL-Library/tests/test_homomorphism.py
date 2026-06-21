"""
Tests for ltl.homomorphism module.

Covers: finite, omega, transfinite hom; free vs anchored; nested omega → UNSUPPORTED.
"""
import pytest

try:
    from ltl.homomorphism import (
        homomorphism_exists, leq_hom, leq_free_hom,
        HomStatus, normalize_regular_ordinal_word, pretty_print_row,
        FiniteSegment, OmegaSegment, RegularOrdinalWord,
    )
    HOM_AVAILABLE = True
except ImportError:
    HOM_AVAILABLE = False

pytestmark = pytest.mark.skipif(not HOM_AVAILABLE, reason="homomorphism module not available")


# ---------------------------------------------------------------------------
# Helper: build words from strings
# ---------------------------------------------------------------------------

def hom(src: str, tgt: str, free: bool = False):
    """Return True/False/None (None = UNSUPPORTED)."""
    result = homomorphism_exists(src, tgt, free=free)
    if result.status == HomStatus.UNSUPPORTED:
        return None
    return result.exists


# ---------------------------------------------------------------------------
# Finite word homomorphisms
# ---------------------------------------------------------------------------

def test_finite_hom_exists():
    """{p}{q} <=_hom {p}{r}{q} → True (greedy match anchored)."""
    assert hom("{p}{q}", "{p}{r}{q}") is True


def test_finite_hom_not_exists():
    """{p}{q} <=_hom {r}{p}{q} → False (first letter must match h(0)=0)."""
    assert hom("{p}{q}", "{r}{p}{q}") is False


def test_free_finite_hom_exists():
    """{p}{q} <=_free_hom {r}{p}{q} → True (no anchor)."""
    assert hom("{p}{q}", "{r}{p}{q}", free=True) is True


def test_label_not_included():
    """{p,q} <=_hom {p} → False (source letter not subset of target)."""
    assert hom("{p,q}", "{p}") is False


def test_empty_source():
    """Empty source → always True (empty hom)."""
    from ltl.homomorphism import leq_hom
    # Empty finite word tuple (no letters)
    assert leq_hom((), (frozenset({"p"}),)) is True
    # Also via string
    assert hom("({p})^omega", "({p})^omega") is True  # sanity


# ---------------------------------------------------------------------------
# Mixed finite / omega
# ---------------------------------------------------------------------------

def test_finite_into_omega():
    """{p} <=_hom ({p})^omega → True."""
    assert hom("{p}", "({p})^omega") is True


def test_finite_sequence_into_omega():
    """{p}{q} <=_hom ({p}{q})^omega → True."""
    assert hom("{p}{q}", "({p}{q})^omega") is True


def test_finite_into_two_omegas():
    """{p}{q} <=_hom {p}^omega{q}^omega → True (p into first omega, q into second)."""
    assert hom("{p}{q}", "({p})^omega({q})^omega") is True


def test_wrong_label_finite_into_omega():
    """{q} <=_hom ({p})^omega → False (q not covered by p)."""
    assert hom("{q}", "({p})^omega") is False


# ---------------------------------------------------------------------------
# Omega / omega
# ---------------------------------------------------------------------------

def test_omega_reflexive():
    """({p})^omega <=_hom ({p})^omega → True."""
    assert hom("({p})^omega", "({p})^omega") is True


def test_omega_into_richer_omega():
    """({p})^omega <=_hom ({p}{q})^omega → True (p covered by p in period)."""
    assert hom("({p})^omega", "({p}{q})^omega") is True


def test_period_pair_into_union():
    """({p}{q})^omega <=_hom ({p,q})^omega → True (each of p, q covered by {p,q})."""
    assert hom("({p}{q})^omega", "({p,q})^omega") is True


def test_union_into_period_pair_false():
    """({p,q})^omega <=_hom ({p}{q})^omega → False ({p,q} not a subset of {p} or {q})."""
    assert hom("({p,q})^omega", "({p}{q})^omega") is False


# ---------------------------------------------------------------------------
# Transfinite words
# ---------------------------------------------------------------------------

def test_transfinite_omega_then_finite_not_into_pure_omega():
    """({p})^omega{q} <=_hom ({p})^omega → False (no room for {q} after omega)."""
    assert hom("({p})^omega{q}", "({p})^omega") is False


def test_transfinite_reflexive():
    """({p})^omega{q} <=_hom ({p})^omega{q} → True."""
    assert hom("({p})^omega{q}", "({p})^omega{q}") is True


def test_transfinite_into_longer():
    """({p})^omega{q} <=_hom ({p})^omega({q})^omega → True."""
    assert hom("({p})^omega{q}", "({p})^omega({q})^omega") is True


def test_two_omegas_into_three():
    """({p})^omega({q})^omega <=_hom ({p})^omega({r})^omega({q})^omega → True."""
    assert hom("({p})^omega({q})^omega", "({p})^omega({r})^omega({q})^omega") is True


def test_two_omegas_into_one_union_false():
    """({p})^omega({q})^omega <=_hom ({p,q})^omega → False (two omegas into one)."""
    assert hom("({p})^omega({q})^omega", "({p,q})^omega") is False


def test_omega_into_finite_false():
    """({p})^omega <=_hom {p}{p}{p} → False (infinite into finite)."""
    assert hom("({p})^omega", "{p}{p}{p}") is False


# ---------------------------------------------------------------------------
# Normalization
# ---------------------------------------------------------------------------

def test_normalize_finite_tuple():
    """tuple[frozenset] normalizes to a FiniteSegment."""
    nf, err = normalize_regular_ordinal_word((frozenset({"p"}), frozenset({"q"})))
    assert err is None
    assert nf is not None
    assert len(nf.segments) == 1
    assert isinstance(nf.segments[0], FiniteSegment)
    assert nf.segments[0].letters == (frozenset({"p"}), frozenset({"q"}))


def test_normalize_omega_string():
    """({p})^omega string normalizes to one OmegaSegment."""
    nf, err = normalize_regular_ordinal_word("({p})^omega")
    assert err is None
    assert len(nf.segments) == 1
    assert isinstance(nf.segments[0], OmegaSegment)
    assert nf.segments[0].period == (frozenset({"p"}),)


def test_normalize_period_reduction():
    """({p}{q}{p}{q})^omega reduces period to ({p}{q})^omega."""
    nf, err = normalize_regular_ordinal_word("({p}{q}{p}{q})^omega")
    assert err is None
    assert isinstance(nf.segments[0], OmegaSegment)
    assert len(nf.segments[0].period) == 2


def test_nested_omega_returns_unsupported():
    """Nested omega (^omega(^omega)) should return UNSUPPORTED status."""
    from ltl.examples import WordOmega, WordLetter
    # Build (({p})^omega)^omega manually - not possible via string parser but via WordExpr
    inner_omega = WordOmega(WordLetter(frozenset({"p"})))
    outer_omega = WordOmega(inner_omega)
    nf, err = normalize_regular_ordinal_word(outer_omega)
    assert nf is None
    assert "ested omega" in err or "Nested" in err


def test_nested_omega_via_homomorphism():
    """homomorphism_exists on nested omega returns UNSUPPORTED."""
    from ltl.examples import WordOmega, WordLetter
    inner_omega = WordOmega(WordLetter(frozenset({"p"})))
    outer_omega = WordOmega(inner_omega)
    result = homomorphism_exists(outer_omega, "{p}")
    assert result.status == HomStatus.UNSUPPORTED
    assert result.exists is None


# ---------------------------------------------------------------------------
# Pretty printing
# ---------------------------------------------------------------------------

def test_pretty_print_finite():
    nf, _ = normalize_regular_ordinal_word((frozenset({"p"}), frozenset()))
    assert pretty_print_row(nf) == "{p}{}"


def test_pretty_print_omega():
    nf, _ = normalize_regular_ordinal_word("({p})^omega")
    assert "^ω" in pretty_print_row(nf)


def test_pretty_print_empty():
    nf = RegularOrdinalWord(())
    assert pretty_print_row(nf) == "ε"


# ---------------------------------------------------------------------------
# leq_hom / leq_free_hom convenience wrappers
# ---------------------------------------------------------------------------

def test_leq_hom_finite():
    assert leq_hom("{p}{q}", "{p}{r}{q}") is True
    assert leq_hom("{p}{q}", "{r}{p}{q}") is False


def test_leq_free_hom_finite():
    assert leq_free_hom("{p}{q}", "{r}{p}{q}") is True


def test_leq_hom_unsupported_returns_none():
    from ltl.examples import WordOmega, WordLetter
    inner_omega = WordOmega(WordLetter(frozenset({"p"})))
    outer_omega = WordOmega(inner_omega)
    assert leq_hom(outer_omega, "{p}") is None


# ---------------------------------------------------------------------------
# Anchoring tests: {} and non-empty letters
# ---------------------------------------------------------------------------

def test_ordinary_hom_anchored_pq_not_into_empty():
    """{p,q,r} <=_hom {}{p,q,r} must be False: {p,q,r} ⊄ {} at anchor."""
    assert leq_hom("{p,q}{r}{p,q}", "{}{p,q}{r}{p,q}") is False


def test_ordinary_hom_anchored_two_into_one():
    """{}{p,q,r} <=_hom {p,q,r} must be False: 2 positions can't inject into 1."""
    assert leq_hom("{}{p,q}{r}{p,q}", "{p,q}{r}{p,q}") is False


def test_free_hom_skips_empty_prefix():
    """{p,q,r} <=_free {}{p,q,r}: True — free hom can skip the {} prefix."""
    assert leq_free_hom("{p,q,r}", "{}{p,q,r}") is True


def test_ordinary_hom_empty_anchor_checks_first_letter():
    """{p,q,r} <=_hom {}{p,q,r} must be False: anchor {p,q,r} ⊄ {}."""
    assert leq_hom("{p,q,r}", "{}{p,q,r}") is False


def test_ordinary_hom_two_positions_not_into_one():
    """{}{p,q,r} <=_hom {p,q,r} must be False: 2 positions can't embed in 1."""
    assert leq_hom("{}{p,q,r}", "{p,q,r}") is False


def test_empty_label_maps_into_richer_label():
    """{}{p,q,r} <=_hom {p,q}{p,q,r}: h(0)=0, h(1)=1; {} ⊆ {p,q}, {p,q,r} ⊆ {p,q,r}."""
    assert leq_hom("{}{p,q,r}", "{p,q}{p,q,r}") is True


def test_empty_label_maps_with_skipped_target_position():
    """{}{p,q,r} <=_hom {}{p,q}{p,q,r}: h(0)=0, h(1)=2 (h is strictly increasing, may skip)."""
    assert leq_hom("{}{p,q,r}", "{}{p,q}{p,q,r}") is True


def test_anchored_first_letter_must_be_subset():
    """{p,q,r} <=_hom {}{p,q,r} is False: the anchored first source letter is not a subset of {}."""
    assert not leq_hom("{p,q,r}", "{}{p,q,r}")


def test_paper_positives_pairwise_ordinary_hom():
    """
    For the paper formula F(p&q&F(r&F(p&q))), AP={p,q,r}, transfinite domain,
    the 6 canonical positive examples are NOT pairwise incomparable under
    ordinary homomorphism. {} is the empty set, so it is a subset of every
    label and {}-prefixed examples embed into the corresponding examples
    with a non-empty first letter:

      {}{p,q,r}            <=_hom  {p,q}{p,q,r}
      {}{p,q,r}            <=_hom  {}{p,q}{p,q,r}   (also <=_hom itself)
      {}{p,q}{r}{p,q}      <=_hom  {p,q}{r}{p,q}     is False (anchor mismatch),
                                    but the converse direction matters for pruning.

    This does not contradict the paper: the paper's canonical positive set
    is not claimed to be an antichain or a minimal sample.
    """
    e_pqr = (frozenset({"p", "q", "r"}),)
    e_empty_pqr = (frozenset(), frozenset({"p", "q", "r"}))
    e_pq_pqr = (frozenset({"p", "q"}), frozenset({"p", "q", "r"}))
    e_empty_pq_pqr = (frozenset(), frozenset({"p", "q"}), frozenset({"p", "q", "r"}))

    assert leq_hom(e_empty_pqr, e_pq_pqr) is True
    assert leq_hom(e_empty_pqr, e_empty_pq_pqr) is True
    # The reverse directions do not hold (anchored first letter must be a subset).
    assert leq_hom(e_pq_pqr, e_empty_pqr) is False
    assert leq_hom(e_empty_pq_pqr, e_empty_pqr) is False


def test_paper_positives_pruning_removes_two():
    """
    Tests the standalone prune_positive_examples() utility in isolation: full
    positive pruning of the 6 paper canonical examples removes the 2 that are
    hom-dominated by {}{p,q,r}, leaving 4 hom-minimal examples. This utility
    is no longer called from unique_characterization() / the website, which
    never prunes positive examples — see test_pruning.py for that behavior.
    """
    from ltl.pruning import prune_positive_examples
    e_pqr = (frozenset({"p", "q", "r"}),)
    e_empty_pqr = (frozenset(), frozenset({"p", "q", "r"}))
    e_pq_pqr = (frozenset({"p", "q"}), frozenset({"p", "q", "r"}))
    e_empty_pq_pqr = (frozenset(), frozenset({"p", "q"}), frozenset({"p", "q", "r"}))
    e_pq_r_pq = (frozenset({"p", "q"}), frozenset({"r"}), frozenset({"p", "q"}))
    e_empty_pq_r_pq = (frozenset(), frozenset({"p", "q"}), frozenset({"r"}), frozenset({"p", "q"}))

    positives = [e_pqr, e_empty_pqr, e_pq_pqr, e_empty_pq_pqr, e_pq_r_pq, e_empty_pq_r_pq]
    result = prune_positive_examples(positives)

    assert len(result.examples) == 4, (
        f"Expected 4 positives retained, got {len(result.examples)}. "
        f"Removed: {result.removed_examples}"
    )
    assert len(result.removed_examples) == 2
    assert e_pq_pqr in result.removed_examples
    assert e_empty_pq_pqr in result.removed_examples

    # Certificates: each removed example is hom-dominated by a retained one.
    for removed in result.removed_examples:
        assert any(leq_hom(kept, removed) is True for kept in result.examples), (
            f"Removed positive {removed} has no certificate among retained examples"
        )

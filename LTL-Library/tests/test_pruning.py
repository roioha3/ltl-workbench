"""
Tests for ltl.pruning module.

Covers:
- Pruning removes dominated examples
- Invariants: retained examples are hom-minimal (positive) / hom-maximal (negative)
- Idempotence
- UNSUPPORTED words are retained, not removed
- Paper regression: F(p & q & F(r & F(p & q))), AP={p,q,r}, transfinite domain
"""
import pytest

try:
    from ltl.pruning import prune_positive_examples, prune_negative_examples, PruningResult
    from ltl.homomorphism import leq_hom, HomStatus, homomorphism_exists
    PRUNING_AVAILABLE = True
except ImportError:
    PRUNING_AVAILABLE = False

pytestmark = pytest.mark.skipif(not PRUNING_AVAILABLE, reason="pruning module not available")


# ---------------------------------------------------------------------------
# Basic pruning tests
# ---------------------------------------------------------------------------

def test_positive_prune_removes_dominated():
    """
    Positive examples: {p} dominates {p}{q} (the latter adds no info).
    After pruning, {p}{q} should be removed since {p} <=_hom {p}{q}.
    """
    short = (frozenset({"p"}),)
    long  = (frozenset({"p"}), frozenset({"q"}))
    result = prune_positive_examples([short, long])
    # short <=_hom long, so long is redundant
    assert short in result.examples
    assert long not in result.examples
    assert long in result.removed_examples


def test_positive_prune_keeps_incomparable():
    """Incomparable examples should both be kept."""
    w1 = (frozenset({"p"}),)
    w2 = (frozenset({"q"}),)
    result = prune_positive_examples([w1, w2])
    assert w1 in result.examples
    assert w2 in result.examples
    assert len(result.removed_examples) == 0


def test_negative_prune_removes_dominated():
    """
    Negative examples: if e1 <=_hom e2, e1 is dominated (remove e1 for negatives).
    """
    short = (frozenset({"p"}),)
    long  = (frozenset({"p"}), frozenset({"q"}))
    result = prune_negative_examples([short, long])
    # short <=_hom long, so short is dominated for negative (we keep the richer one)
    assert long in result.examples
    assert short not in result.examples
    assert short in result.removed_examples


def test_empty_input():
    result = prune_positive_examples([])
    assert result.examples == []
    assert result.removed_examples == []
    assert result.comparisons == 0


def test_single_example_unchanged():
    w = (frozenset({"p"}),)
    result = prune_positive_examples([w])
    assert result.examples == [w]
    assert result.removed_examples == []


# ---------------------------------------------------------------------------
# Invariant tests
# ---------------------------------------------------------------------------

def test_positive_invariant_no_retained_dominated():
    """
    Invariant: for every removed positive example r, there exists a retained
    example e such that e <=_hom r (e is simpler/smaller).
    """
    words = [
        (frozenset({"p"}),),
        (frozenset({"p"}), frozenset({"q"})),
        (frozenset({"p"}), frozenset({"r"})),
        (frozenset({"p"}), frozenset({"q"}), frozenset({"r"})),
    ]
    result = prune_positive_examples(words)
    for removed in result.removed_examples:
        found = any(
            leq_hom(kept, removed) is True
            for kept in result.examples
            if kept != removed
        )
        assert found, f"Removed positive {removed} has no simpler retained example"


def test_negative_invariant_removed_dominated_by_retained():
    """
    Invariant: for every removed negative example r, there exists a retained
    example e such that r <=_hom e (r is less informative).
    """
    from ltl.examples import WordLetter, WordConcat, WordOmega

    # Build some omega words
    w_p_omega = WordOmega(WordLetter(frozenset({"p"})))
    w_p_q_omega = WordOmega(WordConcat(WordLetter(frozenset({"p"})), WordLetter(frozenset({"q"}))))

    neg_examples = [w_p_omega, w_p_q_omega]
    result = prune_negative_examples(neg_examples)
    for removed in result.removed_examples:
        found = any(
            leq_hom(removed, kept) is True
            for kept in result.examples
            if kept != removed
        )
        assert found, f"Removed negative {removed} doesn't embed into any retained example"


# ---------------------------------------------------------------------------
# Idempotence
# ---------------------------------------------------------------------------

def test_positive_prune_idempotent():
    """Pruning twice should give the same result as pruning once."""
    words = [
        (frozenset({"p"}),),
        (frozenset({"p"}), frozenset({"q"})),
        (frozenset({"q"}),),
        (frozenset({"q"}), frozenset({"r"})),
    ]
    first = prune_positive_examples(words)
    second = prune_positive_examples(first.examples)
    assert set(tuple(x) if isinstance(x, list) else x for x in second.examples) == \
           set(tuple(x) if isinstance(x, list) else x for x in first.examples)
    assert len(second.removed_examples) == 0


def test_negative_prune_idempotent():
    """Pruning negative examples twice should yield same result."""
    from ltl.examples import WordLetter, WordConcat, WordOmega

    w1 = WordOmega(WordLetter(frozenset({"p"})))
    w2 = WordOmega(WordConcat(WordLetter(frozenset({"p"})), WordLetter(frozenset({"q"}))))
    w3 = WordOmega(WordConcat(WordLetter(frozenset({"p"})), WordLetter(frozenset({"r"}))))

    first = prune_negative_examples([w1, w2, w3])
    second = prune_negative_examples(first.examples)
    assert len(second.removed_examples) == 0


# ---------------------------------------------------------------------------
# UNSUPPORTED words retained
# ---------------------------------------------------------------------------

def test_unsupported_words_retained():
    """Words that can't be normalized should be kept, not removed."""
    from ltl.examples import WordOmega, WordLetter

    # Build a nested omega (unsupported)
    inner_omega = WordOmega(WordLetter(frozenset({"p"})))
    nested_omega = WordOmega(inner_omega)

    normal_word = (frozenset({"p"}),)
    result = prune_positive_examples([normal_word, nested_omega])
    # nested_omega is unsupported → kept
    assert nested_omega in result.examples
    assert result.unsupported_comparisons > 0


# ---------------------------------------------------------------------------
# MAX_PRUNING_EXAMPLES guard
# ---------------------------------------------------------------------------

def test_max_examples_skips_pruning():
    """If more than MAX_PRUNING_EXAMPLES examples, pruning is skipped."""
    from ltl.pruning import MAX_PRUNING_EXAMPLES
    words = [(frozenset({"p"}),)] * (MAX_PRUNING_EXAMPLES + 1)
    result = prune_positive_examples(words)
    assert len(result.examples) == MAX_PRUNING_EXAMPLES + 1
    assert "Skipped" in result.reason


# ---------------------------------------------------------------------------
# Paper regression test
# ---------------------------------------------------------------------------

def test_paper_regression_f_p_and_q_and_f_r_and_f_pq():
    """
    F(p & q & F(r & F(p & q))), AP={p,q,r}, transfinite domain.
    Positive examples are never pruned. prune_examples only affects negatives.
    """
    try:
        import ltl
    except ImportError:
        pytest.skip("ltl library not available")

    formula = ltl.FormulaParser().parse_string("F(p & q & F(r & F(p & q)))")
    ap = frozenset({"p", "q", "r"})

    raw = ltl.unique_characterization(
        formula, ap=ap, domain=ltl.ExampleDomain.TRANSFINITE, prune_examples=False,
    )
    pruned = ltl.unique_characterization(
        formula, ap=ap, domain=ltl.ExampleDomain.TRANSFINITE, prune_examples=True,
    )

    for result in (raw, pruned):
        assert result.theorem_status == ltl.TheoremStatus.ADMITS
        assert result.construction_status == ltl.ConstructionStatus.CONSTRUCTED

    assert len(raw.positive_examples) == 6
    assert len(pruned.positive_examples) == 6
    assert raw.positive_examples == pruned.positive_examples

    assert len(raw.negative_examples) == 21
    assert len(pruned.negative_examples) == 3

    assert raw.pruning.enabled is False
    assert pruned.pruning.removed_positive_count == 0
    assert pruned.pruning.removed_negative_count == 18
    assert pruned.pruning.final_positive_count == pruned.pruning.raw_positive_count

    # For every removed negative, there is a retained negative that hom-dominates it.
    from ltl.pruning import prune_negative_examples
    raw_neg_items = [e.example for e in raw.negative_examples]
    neg_prune_result = prune_negative_examples(raw_neg_items)
    for removed in neg_prune_result.removed_examples:
        assert any(ltl.leq_hom(removed, kept) is True for kept in neg_prune_result.examples), (
            f"Removed negative {removed} has no certificate among retained examples"
        )


def test_prune_examples_default_is_true():
    """prune_examples defaults to True (negative pruning enabled by default)."""
    try:
        import ltl
    except ImportError:
        pytest.skip("ltl library not available")

    formula = ltl.FormulaParser().parse_string("F(p & q & F(r & F(p & q)))")
    ap = frozenset({"p", "q", "r"})

    default = ltl.unique_characterization(formula, ap=ap, domain=ltl.ExampleDomain.TRANSFINITE)
    explicit_true = ltl.unique_characterization(
        formula, ap=ap, domain=ltl.ExampleDomain.TRANSFINITE, prune_examples=True,
    )
    assert len(default.positive_examples) == len(explicit_true.positive_examples)
    assert len(default.negative_examples) == len(explicit_true.negative_examples)
    assert default.pruning.enabled is True


def test_prune_examples_false_disables_pruning():
    try:
        import ltl
    except ImportError:
        pytest.skip("ltl library not available")

    formula = ltl.FormulaParser().parse_string("F p")
    ap = frozenset({"p", "q"})
    result = ltl.unique_characterization(
        formula, ap=ap, domain=ltl.ExampleDomain.TRANSFINITE, prune_examples=False,
    )
    assert result.pruning is not None
    assert result.pruning.enabled is False
    assert result.pruning.removed_positive_count == 0
    assert result.pruning.removed_negative_count == 0


def test_pruning_summary_field_types():
    try:
        import ltl
    except ImportError:
        pytest.skip("ltl library not available")

    formula = ltl.FormulaParser().parse_string("F p")
    ap = frozenset({"p", "q"})
    result = ltl.unique_characterization(formula, ap=ap, domain=ltl.ExampleDomain.TRANSFINITE)
    assert result.pruning is not None
    assert result.pruning.enabled is True
    p = result.pruning
    assert isinstance(p.raw_positive_count, int)
    assert isinstance(p.raw_negative_count, int)
    assert isinstance(p.final_positive_count, int)
    assert isinstance(p.final_negative_count, int)
    assert isinstance(p.removed_positive_examples, list)
    assert isinstance(p.removed_negative_examples, list)
    assert p.final_positive_count == p.raw_positive_count
    assert p.removed_positive_count == 0


def test_pruning_mode_backward_compat_mapping():
    """Deprecated PruningMode still works: NONE->False, NEGATIVE_ONLY->True,
    POSITIVE_AND_NEGATIVE->True (with a DeprecationWarning), never pruning positives."""
    try:
        import ltl
    except ImportError:
        pytest.skip("ltl library not available")

    formula = ltl.FormulaParser().parse_string("F(p & q & F(r & F(p & q)))")
    ap = frozenset({"p", "q", "r"})

    via_false = ltl.unique_characterization(formula, ap=ap, domain=ltl.ExampleDomain.TRANSFINITE, prune_examples=False)
    via_none = ltl.unique_characterization(formula, ap=ap, domain=ltl.ExampleDomain.TRANSFINITE, pruning_mode=ltl.PruningMode.NONE)
    assert len(via_false.positive_examples) == len(via_none.positive_examples)
    assert len(via_false.negative_examples) == len(via_none.negative_examples)

    via_true = ltl.unique_characterization(formula, ap=ap, domain=ltl.ExampleDomain.TRANSFINITE, prune_examples=True)
    via_neg_only = ltl.unique_characterization(formula, ap=ap, domain=ltl.ExampleDomain.TRANSFINITE, pruning_mode=ltl.PruningMode.NEGATIVE_ONLY)
    assert len(via_true.positive_examples) == len(via_neg_only.positive_examples)
    assert len(via_true.negative_examples) == len(via_neg_only.negative_examples)

    with pytest.warns(DeprecationWarning):
        via_legacy_full = ltl.unique_characterization(
            formula, ap=ap, domain=ltl.ExampleDomain.TRANSFINITE,
            pruning_mode=ltl.PruningMode.POSITIVE_AND_NEGATIVE,
        )
    # Deprecated POSITIVE_AND_NEGATIVE no longer prunes positives; behaves like negative-only.
    assert len(via_legacy_full.positive_examples) == 6
    assert len(via_legacy_full.negative_examples) == 3
    assert via_legacy_full.pruning.removed_positive_count == 0

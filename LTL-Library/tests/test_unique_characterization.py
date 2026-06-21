"""
Tests for ecan, dual, schematic conversion, and unique_characterization API.
"""
import pytest
from ltl import (
    Atom, And, Or, Future, Strict_Future, Top, Bottom, FormulaParser,
    ecan, dual, merge_words, hom_leq_finite, free_hom_leq_finite,
    prune_redundant, excl_letters, excl_word,
    WordLetter, WordConcat, WordOmega,
    SchemaLetter, SchemaConcat, SchemaStar,
    transfinite_word_to_simple_schema,
    word_expr_to_transfinite, finite_tuple_to_word,
    normalize_f_to_or_fs,
    UCStatus, ExampleDomain, CharacterizationResult,
    unique_characterization, transfinite_characterization,
)

AP_PQ  = frozenset({"p", "q"})
AP_PQR = frozenset({"p", "q", "r"})
p = frozenset({"p"})
q = frozenset({"q"})
r = frozenset({"r"})
pq  = frozenset({"p", "q"})
pr  = frozenset({"p", "r"})
qr  = frozenset({"q", "r"})
pqr = frozenset({"p", "q", "r"})
empty = frozenset()


# ---------------------------------------------------------------------------
# hom_leq_finite
# ---------------------------------------------------------------------------

def test_hom_empty_u():
    assert hom_leq_finite((), (p,))

def test_hom_equal():
    assert hom_leq_finite((p,), (p,))

def test_hom_subset_letter():
    assert hom_leq_finite((p,), (pq,))

def test_hom_strict_superset_not_embeds():
    assert not hom_leq_finite((pq,), (p,))

def test_hom_longer_embeds():
    # ({p},) ≤_hom ({p},{q}): h(0)=0 works since {p} ⊆ {p}
    assert hom_leq_finite((p,), (p, q))

def test_hom_position_zero_fixed():
    # u starts with {p}, v starts with {q}: can't embed since h(0)=0 requires {p}⊆{q}
    assert not hom_leq_finite((p,), (q,))

def test_hom_two_letter_embed():
    assert hom_leq_finite((p, q), (p, q, r))

def test_hom_skip_middle():
    # ({p},{r}) should embed into ({p},{q},{r}) with h(0)=0, h(1)=2
    assert hom_leq_finite((p, r), (p, q, r))


# ---------------------------------------------------------------------------
# merge_words
# ---------------------------------------------------------------------------

def test_merge_single_single():
    result = merge_words((p,), (q,))
    assert result == {(pq,)}

def test_merge_with_empty_letter():
    result = merge_words((p,), (empty,))
    assert result == {(p,)}

def test_merge_length_2():
    # ({p},{q}) merge ({r},)
    # head = {p}∪{r} = {p,r}; interleave ({q},) with (): {({q},)}
    result = merge_words((p, q), (r,))
    assert result == {(pr, q)}

def test_merge_two_two():
    # ({p},) merge ({q},) = {({p,q},)} (verified above)
    # ({p},{q}) merge ({r},{s}) should produce 3 results
    s = frozenset({"s"})
    result = merge_words((p, q), (r, s))
    assert len(result) == 3


# ---------------------------------------------------------------------------
# ecan base cases
# ---------------------------------------------------------------------------

def test_ecan_bottom():
    assert ecan(Bottom(), AP_PQ) == set()

def test_ecan_top():
    assert ecan(Top(), AP_PQ) == {(empty,)}

def test_ecan_atom():
    assert ecan(Atom("p"), AP_PQ) == {(p,)}

def test_ecan_fs_p():
    result = ecan(Strict_Future(Atom("p")), AP_PQ)
    assert result == {(empty, p)}

def test_ecan_p_or_q():
    result = ecan(Or(Atom("p"), Atom("q")), AP_PQ)
    assert result == {(p,), (q,)}

def test_ecan_p_and_q():
    result = ecan(And(Atom("p"), Atom("q")), AP_PQ)
    assert result == {(pq,)}

def test_ecan_p_and_fs_q():
    result = ecan(And(Atom("p"), Strict_Future(Atom("q"))), AP_PQ)
    # merge(({p},), ({},{q})) → head={p}∪{}={p}; tail merge ((), ({q},)) = {({q},)}
    assert result == {(p, q)}

def test_ecan_f_p_and_q():
    result = ecan(Future(And(Atom("p"), Atom("q"))), AP_PQ)
    assert (pq,) in result
    assert (empty, pq) in result

def test_ecan_unsupported_operator():
    from ltl import Next
    with pytest.raises(TypeError):
        ecan(Next(Atom("p")), AP_PQ)


# ---------------------------------------------------------------------------
# ecan — paper example F(p AND q AND F(r AND F(p AND q)))
# ---------------------------------------------------------------------------

def _paper_formula():
    p_atom, q_atom, r_atom = Atom("p"), Atom("q"), Atom("r")
    inner = Future(And(p_atom, q_atom))
    mid   = Future(And(r_atom, inner))
    return Future(And(And(Atom("p"), Atom("q")), mid))


def test_paper_example_positive_ecan():
    formula = _paper_formula()
    result = ecan(formula, AP_PQR)

    # All six expected words must be present
    expected = {
        (pq, r, pq),
        (pq, pqr),
        (pqr,),
        (empty, pq, r, pq),
        (empty, pq, pqr),
        (empty, pqr),
    }
    assert expected == result, f"Got: {result}"


def test_paper_example_positive_satisfy():
    formula = _paper_formula()
    result = ecan(formula, AP_PQR)
    for w_tuple in result:
        fw = finite_tuple_to_word(w_tuple)
        assert formula.satisfies(fw), f"Positive example {w_tuple} should satisfy formula"


def test_paper_example_negative_do_not_satisfy():
    formula = _paper_formula()
    pos = ecan(formula, AP_PQR)
    neg = dual(pos, AP_PQR)
    for w_expr in neg:
        tw = word_expr_to_transfinite(w_expr)
        assert not formula.satisfies_transfinite(tw), (
            f"Negative example {w_expr} should NOT satisfy formula"
        )


def test_paper_example_result_status():
    formula = _paper_formula()
    # Use prune_examples=False to get the raw unmodified construction counts.
    result = unique_characterization(formula, ap=AP_PQR, domain=ExampleDomain.TRANSFINITE, prune_examples=False)
    assert result.status == UCStatus.CHARACTERIZABLE_AND_CONSTRUCTED
    assert len(result.positive_examples) == 6
    assert len(result.negative_examples) > 0


# ---------------------------------------------------------------------------
# normalize_f_to_or_fs
# ---------------------------------------------------------------------------

def test_normalize_atom():
    f = Atom("p")
    assert isinstance(normalize_f_to_or_fs(f), Atom)

def test_normalize_f_becomes_or_fs():
    f = Future(Atom("p"))
    n = normalize_f_to_or_fs(f)
    assert isinstance(n, Or)
    assert isinstance(n.left_formula, Atom)
    assert isinstance(n.right_formula, Strict_Future)

def test_normalize_nested():
    f = Future(Future(Atom("p")))
    n = normalize_f_to_or_fs(f)
    # Outer F → OR(inner, FS(inner)); inner F(p) → OR(p, FS(p))
    assert isinstance(n, Or)

def test_normalize_does_not_change_fs():
    f = Strict_Future(Atom("p"))
    n = normalize_f_to_or_fs(f)
    assert isinstance(n, Strict_Future)


# ---------------------------------------------------------------------------
# excl_letters
# ---------------------------------------------------------------------------

def test_excl_single_sigma():
    result = excl_letters([p], AP_PQ)
    # AP \ {p} = {q}
    assert frozenset({"q"}) in result
    assert len(result) == 1

def test_excl_two_sigmas():
    result = excl_letters([p, q], AP_PQR)
    # choices: (p,q) → {r}; no other combos
    assert frozenset({"r"}) in result

def test_excl_empty_sigma_returns_empty():
    result = excl_letters([empty, p], AP_PQ)
    assert result == []

def test_excl_no_sigmas_returns_ap():
    result = excl_letters([], AP_PQ)
    assert AP_PQ in result


# ---------------------------------------------------------------------------
# Schematic conversion
# ---------------------------------------------------------------------------

def test_schema_letter():
    expr = WordLetter(p)
    s = transfinite_word_to_simple_schema(expr)
    assert isinstance(s, SchemaLetter)
    assert s.valuation == p

def test_schema_omega_becomes_star():
    expr = WordOmega(WordLetter(q))
    s = transfinite_word_to_simple_schema(expr)
    assert isinstance(s, SchemaStar)
    assert isinstance(s.body, SchemaLetter)

def test_schema_concat():
    expr = WordConcat(WordLetter(p), WordOmega(WordConcat(WordLetter(p), WordLetter(q))))
    s = transfinite_word_to_simple_schema(expr)
    assert isinstance(s, SchemaConcat)
    assert isinstance(s.parts[1], SchemaStar)


# ---------------------------------------------------------------------------
# unique_characterization API
# ---------------------------------------------------------------------------

def test_uc_transfinite_simple():
    formula = Strict_Future(Atom("p"))
    result = unique_characterization(formula, ap=AP_PQ, domain=ExampleDomain.TRANSFINITE)
    assert result.status == UCStatus.CHARACTERIZABLE_AND_CONSTRUCTED
    assert any(ex.label == "+" for ex in result.positive_examples)
    assert any(ex.label == "-" for ex in result.negative_examples)

def test_uc_schematic_finite():
    formula = Future(Atom("p"))
    result = unique_characterization(formula, ap=AP_PQ, domain=ExampleDomain.SCHEMATIC_FINITE)
    assert result.status == UCStatus.CHARACTERIZABLE_AND_CONSTRUCTED

def test_uc_finite_fragment_admits():
    from ltl import Fragment, FS, X, AND, TOP
    formula = Strict_Future(Atom("p"))
    frag = Fragment(frozenset({FS, X, AND, TOP}), AP_PQ)
    result = unique_characterization(
        formula, ap=AP_PQ, domain=ExampleDomain.FINITE, fragment=frag
    )
    # Construction is now implemented for {FS,X,AND,TOP}
    assert result.status in (
        UCStatus.CHARACTERIZABLE_AND_CONSTRUCTED,
        UCStatus.FRAGMENT_ADMITS_BUT_CONSTRUCTION_NOT_IMPLEMENTED,
    )
    assert result.theorem_status.value == "admits"

def test_uc_unsupported_operator():
    from ltl import Until
    formula = Until(Atom("p"), Atom("q"))
    result = unique_characterization(formula, ap=AP_PQ, domain=ExampleDomain.TRANSFINITE)
    assert result.status == UCStatus.UNSUPPORTED

def test_uc_omega_admits():
    from ltl import Next, Fragment, X
    formula = Next(Atom("p"))
    result = unique_characterization(formula, ap=AP_PQ, domain=ExampleDomain.OMEGA)
    assert result.status == UCStatus.FRAGMENT_ADMITS_BUT_CONSTRUCTION_NOT_IMPLEMENTED

def test_uc_inferred_ap():
    formula = And(Atom("p"), Atom("q"))
    result = unique_characterization(formula, domain=ExampleDomain.TRANSFINITE)
    assert result.status == UCStatus.CHARACTERIZABLE_AND_CONSTRUCTED

def test_uc_top():
    result = unique_characterization(Top(), ap=AP_PQ, domain=ExampleDomain.TRANSFINITE)
    assert result.status == UCStatus.CHARACTERIZABLE_AND_CONSTRUCTED
    # TOP should have one positive example: the empty-letter word
    pos = [ex.example for ex in result.positive_examples]
    assert (empty,) in pos

def test_uc_bottom():
    result = unique_characterization(Bottom(), ap=AP_PQ, domain=ExampleDomain.TRANSFINITE)
    assert result.status == UCStatus.CHARACTERIZABLE_AND_CONSTRUCTED
    assert len(result.positive_examples) == 0

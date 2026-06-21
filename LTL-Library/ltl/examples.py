"""
Canonical positive examples (E_can) and maximal negative examples (Dual)
for the constructive transfinite fragment LTL_{FS, AND, OR, TOP, BOTTOM}.

F is handled by normalizing F φ → φ OR FS φ before calling ecan.

Based on: "Characterizing LTL Formulas by Examples".

Warning: the dual construction can be doubly exponential in |AP|.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass
from functools import lru_cache
from typing import Union


# ---------------------------------------------------------------------------
# Hashable word-expression types (distinct from TransfiniteWord for hashing)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class WordLetter:
    letter: frozenset[str]

    def __str__(self) -> str:
        if not self.letter:
            return "{}"
        return "{" + ",".join(sorted(self.letter)) + "}"


@dataclass(frozen=True)
class WordConcat:
    left: "WordExpr"
    right: "WordExpr"

    def __str__(self) -> str:
        return f"{self.left}·{self.right}"


@dataclass(frozen=True)
class WordOmega:
    body: "WordExpr"

    def __str__(self) -> str:
        return f"({self.body})^ω"


WordExpr = Union[WordLetter, WordConcat, WordOmega]


# ---------------------------------------------------------------------------
# Schematic (finite) example types  — omega blocks replaced by star
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SchemaLetter:
    valuation: frozenset[str]

    def __str__(self) -> str:
        if not self.valuation:
            return "{}"
        return "{" + ",".join(sorted(self.valuation)) + "}"


@dataclass(frozen=True)
class SchemaConcat:
    parts: tuple["SchemaExpr", ...]

    def __str__(self) -> str:
        return "·".join(str(p) for p in self.parts)


@dataclass(frozen=True)
class SchemaStar:
    body: "SchemaExpr"

    def __str__(self) -> str:
        return f"({self.body})*"


SchemaExpr = Union[SchemaLetter, SchemaConcat, SchemaStar]


# ---------------------------------------------------------------------------
# Conversion: WordExpr → TransfiniteWord (for satisfaction checks)
# ---------------------------------------------------------------------------

def word_expr_to_transfinite(expr: WordExpr):
    """Convert a WordExpr to the existing TransfiniteWord class hierarchy."""
    from .word import Letter, Concatination, Omega
    if isinstance(expr, WordLetter):
        return Letter(set(expr.letter))
    if isinstance(expr, WordConcat):
        return Concatination(
            word_expr_to_transfinite(expr.left),
            word_expr_to_transfinite(expr.right),
        )
    if isinstance(expr, WordOmega):
        return Omega(word_expr_to_transfinite(expr.body))
    raise TypeError(f"Unknown WordExpr: {type(expr)}")


def finite_tuple_to_word(w: tuple):
    """Convert a canonical-example tuple to FiniteWord."""
    from .word import FiniteWord
    return FiniteWord([set(letter) for letter in w])


def transfinite_word_to_simple_schema(expr: WordExpr) -> SchemaExpr:
    """Replace every WordOmega with SchemaStar."""
    if isinstance(expr, WordLetter):
        return SchemaLetter(expr.letter)
    if isinstance(expr, WordConcat):
        return SchemaConcat((
            transfinite_word_to_simple_schema(expr.left),
            transfinite_word_to_simple_schema(expr.right),
        ))
    if isinstance(expr, WordOmega):
        return SchemaStar(transfinite_word_to_simple_schema(expr.body))
    raise TypeError(f"Unknown WordExpr: {type(expr)}")


# ---------------------------------------------------------------------------
# Homomorphism preorder on finite words
# ---------------------------------------------------------------------------

# Words are tuples of frozenset[str].
FiniteWordTuple = tuple  # tuple[frozenset[str], ...]


def hom_leq_finite(u: FiniteWordTuple, v: FiniteWordTuple) -> bool:
    """
    u <=_hom v: exists strictly increasing h: pos(u) → pos(v) with
    h(0)=0 and u[i] ⊆ v[h(i)] for all i.
    """
    if not u:
        return True
    if not v:
        return False
    nu, nv = len(u), len(v)
    if nu > nv:
        return False
    # Base: h(0) must equal 0
    if not (u[0] <= v[0]):
        return False
    if nu == 1:
        return True
    # dp: set of valid positions j for the last matched index
    prev: set[int] = {0}
    for i in range(1, nu):
        curr: set[int] = set()
        for j in range(i, nv):
            if u[i] <= v[j] and any(jp < j for jp in prev):
                curr.add(j)
        if not curr:
            return False
        prev = curr
    return True


def free_hom_leq_finite(u: FiniteWordTuple, v: FiniteWordTuple) -> bool:
    """Like hom_leq_finite but without the h(0)=0 constraint."""
    if not u:
        return True
    nu, nv = len(u), len(v)
    if nu > nv:
        return False
    prev: set[int] = {j for j in range(nv) if u[0] <= v[j]}
    if not prev:
        return False
    for i in range(1, nu):
        curr: set[int] = set()
        for j in range(nv):
            if u[i] <= v[j] and any(jp < j for jp in prev):
                curr.add(j)
        if not curr:
            return False
        prev = curr
    return True


def _prefix_leq(u: FiniteWordTuple, v: FiniteWordTuple) -> bool:
    """True iff u is a strict component-wise prefix of v: len(u) < len(v) and u[i] ⊆ v[i]."""
    return len(u) < len(v) and all(u[i] <= v[i] for i in range(len(u)))


def prune_redundant(words: set[FiniteWordTuple]) -> set[FiniteWordTuple]:
    """
    Remove words that have a proper prefix (with component-wise ≤ letters) in
    the same set. This matches the paper's canonical-set construction: a word is
    redundant only when a strictly shorter, component-wise dominated word already
    appears in the set (not the full homomorphism preorder, which over-prunes).
    """
    wlist = list(words)
    return {w for w in wlist if not any(_prefix_leq(w2, w) for w2 in wlist if w2 != w)}


# ---------------------------------------------------------------------------
# Word-expression merge / interleaving
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def _interleave_tails(u: tuple, v: tuple) -> frozenset:
    """All merge-interleavings of two tail tuples (each frozenset entry is a letter)."""
    if not u:
        return frozenset({v})
    if not v:
        return frozenset({u})
    results: set[tuple] = set()
    for tail in _interleave_tails(u[1:], v):
        results.add((u[0],) + tail)
    for tail in _interleave_tails(u, v[1:]):
        results.add((v[0],) + tail)
    for tail in _interleave_tails(u[1:], v[1:]):
        results.add((u[0] | v[0],) + tail)
    return frozenset(results)


def merge_words(u: FiniteWordTuple, v: FiniteWordTuple) -> set[FiniteWordTuple]:
    """
    All finite words produced by merging u and v:
      - first letters are always unioned: u[0] ∪ v[0]
      - tails are freely interleaved with optional per-step union
    """
    if not u:
        return {v}
    if not v:
        return {u}
    head = u[0] | v[0]
    return {(head,) + tail for tail in _interleave_tails(u[1:], v[1:])}


# ---------------------------------------------------------------------------
# Canonical positive examples
# ---------------------------------------------------------------------------

def ecan(formula, ap: frozenset[str]) -> set[FiniteWordTuple]:
    """
    Canonical positive example set E_can(φ) for formulas in
    LTL_{FS, AND, OR, F, TOP, BOTTOM}.

    F is handled by normalizing F φ → OR(φ, FS φ) on the fly.
    Returns a pruned set of finite words as tuples of frozensets.

    Raises TypeError for unsupported operators (NOT, X, U, G, …).
    """
    from .formula import (
        Atom, And, Or, Future, Strict_Future, Top, Bottom
    )

    if isinstance(formula, Bottom):
        return set()

    if isinstance(formula, Top):
        return {(frozenset(),)}

    if isinstance(formula, Atom):
        return {(frozenset({formula.atomic_proposition}),)}

    if isinstance(formula, Or):
        left = ecan(formula.left_formula, ap)
        right = ecan(formula.right_formula, ap)
        result = left | right
        return prune_redundant(result)

    if isinstance(formula, And):
        left_words = ecan(formula.left_formula, ap)
        right_words = ecan(formula.right_formula, ap)
        merged: set[FiniteWordTuple] = set()
        for u in left_words:
            for v in right_words:
                merged |= merge_words(u, v)
        return prune_redundant(merged)

    if isinstance(formula, Strict_Future):
        sub = ecan(formula.formula, ap)
        return {(frozenset(),) + e for e in sub}

    if isinstance(formula, Future):
        # Normalize: F φ = φ OR FS φ
        phi = formula.formula
        left = ecan(phi, ap)
        right = ecan(Strict_Future(phi), ap)
        result = left | right
        return prune_redundant(result)

    raise TypeError(
        f"ecan: formula type {type(formula).__name__} is not in the constructive "
        f"fragment {{FS, AND, OR, F, TOP, BOTTOM}}"
    )


# ---------------------------------------------------------------------------
# Exclusion letters and words
# ---------------------------------------------------------------------------

def excl_letters(
    sigmas: list[frozenset[str]], ap: frozenset[str]
) -> list[frozenset[str]]:
    """
    Excl(σ1,...,σk) = { AP \\ {p1,...,pk} | pi ∈ σi for every i }

    Returns an empty list if any σi is empty (no valid choice).
    Deterministic ordering (sorted by letter set).
    """
    if not sigmas:
        return [ap]
    if any(len(s) == 0 for s in sigmas):
        return []
    seen: set[frozenset[str]] = set()
    results: list[frozenset[str]] = []
    for choice in itertools.product(*[sorted(s) for s in sigmas]):
        letter = ap - frozenset(choice)
        if letter not in seen:
            seen.add(letter)
            results.append(letter)
    results.sort(key=lambda s: (len(s), sorted(s)))
    return results


def excl_word(sigmas: list[frozenset[str]], ap: frozenset[str]) -> WordExpr | None:
    """
    Build the exclusion word expression (B1·B2·…·Bt)^ω.
    Returns None if Excl(σ1,…,σk) is empty.
    """
    letters = excl_letters(sigmas, ap)
    if not letters:
        return None
    body = _concat_letters(letters)
    return WordOmega(body)


def _concat_letters(letters: list[frozenset[str]]) -> WordExpr:
    assert letters
    if len(letters) == 1:
        return WordLetter(letters[0])
    result: WordExpr = WordLetter(letters[0])
    for l in letters[1:]:
        result = WordConcat(result, WordLetter(l))
    return result


# ---------------------------------------------------------------------------
# All subsets of AP, sorted deterministically
# ---------------------------------------------------------------------------

def _sorted_subsets(ap: frozenset[str]) -> list[frozenset[str]]:
    ap_list = sorted(ap)
    subsets = []
    for i in range(2 ** len(ap_list)):
        s = frozenset(ap_list[j] for j in range(len(ap_list)) if i & (1 << j))
        subsets.append(s)
    subsets.sort(key=lambda s: (len(s), sorted(s)))
    return subsets


# ---------------------------------------------------------------------------
# DualPlus and Dual constructions
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def _dual_plus_cached(A: frozenset, ap: frozenset) -> tuple:
    """Memoized core of DualPlus. A is frozenset of tuples."""
    if not A:
        return ()

    # Base case 1: some word is empty
    if any(len(w) == 0 for w in A):
        return ()

    words = sorted(A)  # deterministic order
    sigmas = [w[0] for w in words]

    ew = excl_word(sigmas, ap)
    if ew is None:
        return ()

    # Base case 2: all words have length 1
    if all(len(w) == 1 for w in words):
        return (ew,)

    # Inductive case
    excl = excl_letters(sigmas, ap)
    results: list[WordExpr] = []

    for sigma in _sorted_subsets(ap):
        # σ must not be a subset of any exclusion letter Bj
        if any(sigma <= b for b in excl):
            continue

        widehats = tuple(
            w[1:] if w[0] <= sigma else w
            for w in words
        )

        for v_prime in _dual_plus_cached(frozenset(widehats), ap):
            word: WordExpr = WordConcat(ew, WordConcat(WordLetter(sigma), v_prime))
            results.append(word)

    return tuple(results)


def dual_plus(A: set, ap: frozenset[str]) -> list[WordExpr]:
    """
    DualPlus(A): maximal suffixes that witness non-satisfaction.
    A is a set of finite words (tuples of frozensets).
    """
    return list(_dual_plus_cached(frozenset(A), frozenset(ap)))


def dual(A: set, ap: frozenset[str]) -> list[WordExpr]:
    """
    Dual(A): full maximal negative witness set.
    For each σ ⊆ AP and each v' in DualPlus(widehat(A, σ)), add σ·v'.
    """
    if not A:
        return []
    ap = frozenset(ap)
    words = sorted(A)
    results: list[WordExpr] = []

    for sigma in _sorted_subsets(ap):
        widehats = tuple(
            w[1:] if (w and w[0] <= sigma) else w
            for w in words
        )
        for v_prime in _dual_plus_cached(frozenset(widehats), ap):
            results.append(WordConcat(WordLetter(sigma), v_prime))

    return results


def maximal_negative_examples(formula, ap: frozenset[str]) -> list[WordExpr]:
    """Convenience: ecan then dual."""
    pos = ecan(formula, ap)
    return dual(pos, ap)

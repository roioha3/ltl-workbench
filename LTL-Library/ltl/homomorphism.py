"""
Regular Ordinal Word normal form and exact homomorphism algorithm
for finite, omega, and transfinite words.

A homomorphism h: w → v is a strictly increasing map on positions such that
for every position i, label(w[i]) ⊆ label(v[h(i)]).

An anchored homomorphism also requires h(0) = 0 (the first position maps to
the first position of the target).

A free homomorphism has no anchor constraint.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from functools import lru_cache
from itertools import combinations


# ---------------------------------------------------------------------------
# Normal-form data structures
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class FiniteSegment:
    letters: tuple  # tuple[frozenset[str], ...]


@dataclass(frozen=True)
class OmegaSegment:
    period: tuple  # tuple[frozenset[str], ...]  — nonempty


@dataclass(frozen=True)
class RegularOrdinalWord:
    segments: tuple  # tuple[FiniteSegment | OmegaSegment, ...]


# ---------------------------------------------------------------------------
# Result types
# ---------------------------------------------------------------------------

class HomStatus(Enum):
    YES = "yes"
    NO = "no"
    UNSUPPORTED = "unsupported"


@dataclass
class HomomorphismResult:
    status: HomStatus
    exists: bool | None    # True/False/None
    free: bool
    source_type: str       # "finite", "omega", "transfinite", or "unknown"
    target_type: str
    normalized_source: str | None
    normalized_target: str | None
    witness: object | None
    reason: str


# ---------------------------------------------------------------------------
# Normalization helpers
# ---------------------------------------------------------------------------

def _primitive_period(period: tuple) -> tuple:
    """Reduce an omega period to its primitive root: (ABAB)^omega → (AB)^omega."""
    n = len(period)
    for k in range(1, n + 1):
        if n % k == 0:
            root = period[:k]
            if root * (n // k) == period:
                return root
    return period


def _normalize_word_expr(expr) -> tuple:
    """
    Convert a WordExpr (WordLetter/WordConcat/WordOmega) or
    TransfiniteWord (Letter/Concatination/Omega) to a flat list of segments.

    Returns (list_of_segments, None) on success or (None, reason_str) on failure.
    """
    from .examples import WordLetter, WordConcat, WordOmega
    from .word import Letter, Concatination, Omega

    if isinstance(expr, WordLetter):
        letter = frozenset(expr.letter)
        return ([FiniteSegment((letter,))], None)

    if isinstance(expr, WordConcat):
        left_segs, err = _normalize_word_expr(expr.left)
        if err:
            return (None, err)
        right_segs, err = _normalize_word_expr(expr.right)
        if err:
            return (None, err)
        return (left_segs + right_segs, None)

    if isinstance(expr, WordOmega):
        body_segs, err = _normalize_word_expr(expr.body)
        if err:
            return (None, err)
        # body must be a finite segment list only
        for seg in body_segs:
            if isinstance(seg, OmegaSegment):
                return (None, "Nested omega: body of ^omega must be a finite word.")
        # Flatten body into a single list of letters
        letters: list = []
        for seg in body_segs:
            letters.extend(seg.letters)
        if not letters:
            return (None, "Empty omega period: body of ^omega must be nonempty.")
        period = tuple(letters)
        period = _primitive_period(period)
        return ([OmegaSegment(period)], None)

    if isinstance(expr, Letter):
        letter = frozenset(expr.letter)
        return ([FiniteSegment((letter,))], None)

    if isinstance(expr, Concatination):
        left_segs, err = _normalize_word_expr(expr.left_word)
        if err:
            return (None, err)
        right_segs, err = _normalize_word_expr(expr.right_word)
        if err:
            return (None, err)
        return (left_segs + right_segs, None)

    if isinstance(expr, Omega):
        body_segs, err = _normalize_word_expr(expr.word)
        if err:
            return (None, err)
        for seg in body_segs:
            if isinstance(seg, OmegaSegment):
                return (None, "Nested omega: body of ^omega must be a finite word.")
        letters = []
        for seg in body_segs:
            letters.extend(seg.letters)
        if not letters:
            return (None, "Empty omega period: body of ^omega must be nonempty.")
        period = tuple(letters)
        period = _primitive_period(period)
        return ([OmegaSegment(period)], None)

    return (None, f"Unsupported word expression type: {type(expr).__name__}")


def normalize_regular_ordinal_word(word) -> tuple:
    """
    Returns (RegularOrdinalWord, None) on success or (None, reason_str) on failure.

    Accepts:
    - tuple[frozenset[str], ...]   — finite word (positive examples from ecan)
    - WordLetter/WordConcat/WordOmega — from ltl.examples
    - Letter/Concatination/Omega — from ltl.word
    - str — parsed via WordParser

    Rejects with reason string:
    - Omega(non_finite_body): "Nested omega..."
    - Empty omega period: "Empty omega period..."

    Normalization:
    1. Recursively convert to flat list of segments
    2. Merge adjacent FiniteSegments
    3. Remove empty FiniteSegments (where letters == ())
       BUT keep FiniteSegment((frozenset(),)) which is the real {} letter
    4. Apply primitive-period reduction on OmegaSegments:
       (ABAB)^omega → (AB)^omega
    5. All letters must be frozenset (convert set → frozenset if needed)
    """
    from .examples import WordLetter, WordConcat, WordOmega

    # str: parse via WordParser
    if isinstance(word, str):
        from .word import WordParser
        try:
            parsed = WordParser().parse_string(word)
        except Exception as e:
            return (None, f"Cannot parse word string: {e}")
        return normalize_regular_ordinal_word(parsed)

    # tuple: finite word as tuple of frozensets (or sets)
    if isinstance(word, tuple):
        letters = []
        for letter in word:
            if isinstance(letter, frozenset):
                letters.append(letter)
            elif isinstance(letter, (set, frozenset)):
                letters.append(frozenset(letter))
            else:
                return (None, f"Invalid letter in finite tuple: {letter!r}")
        seg = FiniteSegment(tuple(letters))
        return (_build_nf([seg]), None)

    # WordExpr or TransfiniteWord
    segs, err = _normalize_word_expr(word)
    if err:
        return (None, err)
    return (_build_nf(segs), None)


def _build_nf(segs: list) -> RegularOrdinalWord:
    """
    Build a normalized RegularOrdinalWord from a flat segment list.
    Steps:
    1. Merge adjacent FiniteSegments
    2. Remove empty FiniteSegments (where letters == () — no positions at all)
       BUT keep FiniteSegment((frozenset(),)) which is a real position with empty label
    """
    # Merge adjacent finite segments
    merged = []
    for seg in segs:
        if isinstance(seg, FiniteSegment) and merged and isinstance(merged[-1], FiniteSegment):
            merged[-1] = FiniteSegment(merged[-1].letters + seg.letters)
        else:
            merged.append(seg)

    # Remove truly empty FiniteSegments (no letters = no positions)
    result = []
    for seg in merged:
        if isinstance(seg, FiniteSegment) and seg.letters == ():
            continue  # remove: this segment contributes no positions
        result.append(seg)

    return RegularOrdinalWord(tuple(result))


# ---------------------------------------------------------------------------
# Pretty printing
# ---------------------------------------------------------------------------

def _fmt_letter(letter: frozenset) -> str:
    if not letter:
        return "{}"
    return "{" + ",".join(sorted(letter)) + "}"


def pretty_print_row(nf: RegularOrdinalWord) -> str:
    """
    Human-readable string.
    - FiniteSegment: each letter as {} or {p,q} (sorted props)
    - OmegaSegment 1-letter period: {p}^ω
    - OmegaSegment multi-letter period: ({p}{q})^ω
    - Empty word: ε
    """
    if not nf.segments:
        return "ε"
    parts = []
    for seg in nf.segments:
        if isinstance(seg, FiniteSegment):
            for letter in seg.letters:
                parts.append(_fmt_letter(letter))
        elif isinstance(seg, OmegaSegment):
            if len(seg.period) == 1:
                parts.append(_fmt_letter(seg.period[0]) + "^ω")
            else:
                inner = "".join(_fmt_letter(l) for l in seg.period)
                parts.append(f"({inner})^ω")
    return "".join(parts)


# ---------------------------------------------------------------------------
# Word classification
# ---------------------------------------------------------------------------

def _classify_word(nf: RegularOrdinalWord) -> str:
    """Return 'finite', 'omega', or 'transfinite'."""
    num_omega = sum(1 for s in nf.segments if isinstance(s, OmegaSegment))
    if num_omega == 0:
        return "finite"
    if num_omega == 1:
        # omega iff the OmegaSegment is last (i.e., nothing after it)
        last_seg = nf.segments[-1]
        if isinstance(last_seg, OmegaSegment):
            return "omega"
        return "transfinite"
    return "transfinite"


# ---------------------------------------------------------------------------
# Word traversal helpers
# ---------------------------------------------------------------------------

def _is_empty(nf: RegularOrdinalWord) -> bool:
    return not nf.segments


def _first_letter(nf: RegularOrdinalWord) -> frozenset | None:
    """Return first letter (first element of first non-empty finite segment or
    first period letter of first omega segment)."""
    for seg in nf.segments:
        if isinstance(seg, FiniteSegment):
            if seg.letters:
                return seg.letters[0]
        elif isinstance(seg, OmegaSegment):
            return seg.period[0]
    return None


def _drop_first(nf: RegularOrdinalWord) -> RegularOrdinalWord:
    """
    Remove first position from a nonempty word.

    If starts with FiniteSegment(a0, a1, ...):
      - len=1: remove the whole segment, return rest
      - len>1: remove a0, keep (a1, ...) as new FiniteSegment

    If starts with OmegaSegment(P = (a0, a1, ..., a_{n-1})):
      - Suffix after position a0 is: a1...a_{n-1} · P^omega · rest
      - n=1: a^omega → suffix is same a^omega (return same OmegaSegment + rest)
      - n>1: return FiniteSegment((a1,...,a_{n-1})) + OmegaSegment(P) + rest
    """
    if not nf.segments:
        return nf
    first = nf.segments[0]
    rest = nf.segments[1:]

    if isinstance(first, FiniteSegment):
        if len(first.letters) <= 1:
            return RegularOrdinalWord(rest)
        return RegularOrdinalWord((FiniteSegment(first.letters[1:]),) + rest)

    # OmegaSegment
    P = first.period
    n = len(P)
    if n == 1:
        # {a}^omega: suffix is still {a}^omega
        return RegularOrdinalWord((first,) + rest)
    else:
        # suffix: FiniteSegment(a1,...,a_{n-1}) + OmegaSegment(P) + rest
        return RegularOrdinalWord((FiniteSegment(P[1:]), first) + rest)


# ---------------------------------------------------------------------------
# Core cached homomorphism checker
# ---------------------------------------------------------------------------

@lru_cache(maxsize=8192)
def _hom_cached(src: RegularOrdinalWord, tgt: RegularOrdinalWord, free: bool) -> bool:
    if free:
        return _free_hom(src, tgt)
    # Ordinary anchored hom (h(0)=0)
    if _is_empty(src):
        return True
    if _is_empty(tgt):
        return False
    src_first = _first_letter(src)
    tgt_first = _first_letter(tgt)
    if src_first is None or tgt_first is None:
        return False
    if not (src_first <= tgt_first):
        return False
    return _hom_cached(_drop_first(src), _drop_first(tgt), True)


# ---------------------------------------------------------------------------
# Structure extraction
# ---------------------------------------------------------------------------

def _extract_structure(nf: RegularOrdinalWord):
    """
    Returns (finite_parts, omega_periods):
    - finite_parts: list of tuple[frozenset, ...]  (len = m+1)
    - omega_periods: list of tuple[frozenset, ...]  (len = m)

    The word is: FP[0] · OP[0]^omega · FP[1] · OP[1]^omega · ... · OP[m-1]^omega · FP[m]
    """
    finite_parts = []
    omega_periods = []
    current_finite: list = []
    for seg in nf.segments:
        if isinstance(seg, FiniteSegment):
            current_finite.extend(seg.letters)
        else:
            finite_parts.append(tuple(current_finite))
            current_finite = []
            omega_periods.append(seg.period)
    finite_parts.append(tuple(current_finite))
    return finite_parts, omega_periods


# ---------------------------------------------------------------------------
# Free homomorphism
# ---------------------------------------------------------------------------

def _free_hom(src: RegularOrdinalWord, tgt: RegularOrdinalWord) -> bool:
    src_finite, src_omega = _extract_structure(src)
    tgt_finite, tgt_omega = _extract_structure(tgt)
    m = len(src_omega)
    n = len(tgt_omega)
    if m > n:
        return False
    # Try all strictly increasing assignments of m items from range(n)
    for assignment in combinations(range(n), m):
        if _check_assignment(src_finite, src_omega, tgt_finite, tgt_omega, assignment):
            return True
    return False


def _check_assignment(src_finite, src_omega, tgt_finite, tgt_omega, assignment):
    m = len(src_omega)
    # 1. Check omega period embedding
    for k in range(m):
        if not _omega_period_embeds(src_omega[k], tgt_omega[assignment[k]]):
            return False
    # 2. Check finite parts in gaps
    prev = -1
    for k in range(m + 1):
        src_letters = src_finite[k]
        if k < m:
            gap_segs = _build_gap(tgt_finite, tgt_omega, prev, assignment[k])
        else:
            gap_segs = _build_last_gap(tgt_finite, tgt_omega, prev)
        if not _finite_embeds_in_segments(src_letters, gap_segs):
            return False
        if k < m:
            prev = assignment[k]
    return True


def _omega_period_embeds(src_period: tuple, tgt_period: tuple) -> bool:
    """
    P^omega <=_free_hom Q^omega iff every letter in P has some covering letter in Q.

    Proof: each target period Q repeats infinitely. Given source letters from P
    (finite count), we can assign each to any position in Q^omega. Since each
    source letter has some compatible target letter in Q, we pick the matching
    target letter in each cycle, advancing the cycle index as needed to maintain
    strict order. The resulting map is strictly increasing and cofinally many
    source positions map into Q^omega.
    """
    return all(
        any(src_letter <= tgt_letter for tgt_letter in tgt_period)
        for src_letter in src_period
    )


def _build_gap(tgt_finite, tgt_omega, prev: int, curr_ot: int) -> tuple:
    """
    Segments from FT[prev+1] to OT[curr_ot] inclusive.
    Interleaving: FT[prev+1], OT[prev+1], FT[prev+2], OT[prev+2], ..., FT[curr_ot], OT[curr_ot]
    """
    segs = []
    for i in range(prev + 1, curr_ot + 1):
        if tgt_finite[i]:
            segs.append(FiniteSegment(tgt_finite[i]))
        segs.append(OmegaSegment(tgt_omega[i]))
    return tuple(segs)


def _build_last_gap(tgt_finite, tgt_omega, prev: int) -> tuple:
    """
    All remaining after OT[prev]: FT[prev+1], OT[prev+1], ..., OT[n-1], FT[n]
    """
    n = len(tgt_omega)
    segs = []
    for i in range(prev + 1, n):
        if tgt_finite[i]:
            segs.append(FiniteSegment(tgt_finite[i]))
        segs.append(OmegaSegment(tgt_omega[i]))
    if tgt_finite[n]:
        segs.append(FiniteSegment(tgt_finite[n]))
    return tuple(segs)


def _finite_embeds_in_segments(src_letters: tuple, target_segs: tuple) -> bool:
    """
    Check if src_letters (finite sequence) can be greedily embedded into target_segs.

    For FiniteSegment: greedy left-to-right subsequence matching with label inclusion.
    For OmegaSegment: advance source as long as each source letter has some
    compatible period letter (the period repeats infinitely, so any finite
    sequence of letters individually coverable by the period can be embedded
    in order across sufficiently many cycles).
    """
    src_idx = 0
    n = len(src_letters)
    for seg in target_segs:
        if src_idx >= n:
            break
        if isinstance(seg, FiniteSegment):
            for tgt_letter in seg.letters:
                if src_idx < n and src_letters[src_idx] <= tgt_letter:
                    src_idx += 1
        else:  # OmegaSegment
            while src_idx < n and any(src_letters[src_idx] <= p for p in seg.period):
                src_idx += 1
    return src_idx == n


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def homomorphism_exists(
    source,
    target,
    *,
    free: bool = False,
    return_witness: bool = False,
) -> HomomorphismResult:
    """
    Check if a homomorphism exists from source to target.

    source/target can be:
    - str (parsed via WordParser)
    - tuple[frozenset, ...] (finite word)
    - WordExpr (WordLetter/WordConcat/WordOmega)
    - TransfiniteWord (Letter/Concatination/Omega)
    """
    src_nf, src_err = normalize_regular_ordinal_word(source)
    tgt_nf, tgt_err = normalize_regular_ordinal_word(target)

    src_str = str(source) if not isinstance(source, str) else source
    tgt_str = str(target) if not isinstance(target, str) else target

    if src_nf is None or tgt_nf is None:
        reason = src_err or tgt_err or "Unsupported word expression"
        return HomomorphismResult(
            status=HomStatus.UNSUPPORTED,
            exists=None,
            free=free,
            source_type="unknown",
            target_type="unknown",
            normalized_source=None,
            normalized_target=None,
            witness=None,
            reason=reason,
        )

    src_type = _classify_word(src_nf)
    tgt_type = _classify_word(tgt_nf)
    src_pp = pretty_print_row(src_nf)
    tgt_pp = pretty_print_row(tgt_nf)

    result = _hom_cached(src_nf, tgt_nf, free)

    if result:
        reason = (
            "The source word can be embedded into the target while "
            "preserving order and proposition labels."
        )
        if free:
            reason = "Free embedding exists (no anchor constraint). " + reason
    else:
        reason = "No such order-preserving label-monotone embedding exists."

    return HomomorphismResult(
        status=HomStatus.YES if result else HomStatus.NO,
        exists=result,
        free=free,
        source_type=src_type,
        target_type=tgt_type,
        normalized_source=src_pp,
        normalized_target=tgt_pp,
        witness=None,
        reason=reason,
    )


def leq_hom(source, target) -> bool | None:
    """Ordinary homomorphism. Returns True/False or None if UNSUPPORTED."""
    r = homomorphism_exists(source, target, free=False)
    if r.status == HomStatus.UNSUPPORTED:
        return None
    return r.exists


def leq_free_hom(source, target) -> bool | None:
    """Free homomorphism. Returns True/False or None if UNSUPPORTED."""
    r = homomorphism_exists(source, target, free=True)
    if r.status == HomStatus.UNSUPPORTED:
        return None
    return r.exists

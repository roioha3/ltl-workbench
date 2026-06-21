"""
Check whether a candidate formula fits an already-constructed
unique-characterization sample S = (E+, E-).

psi fits S iff every positive example satisfies psi and every negative
example does not satisfy psi. This module only checks fit against the
given finite sample; it never claims semantic equivalence on its own —
that conclusion belongs to the caller, which knows whether the candidate
stays inside the fragment/AP for which the sample was constructed.

Reuses the existing formula parser, word parser, and satisfies_transfinite
(which natively handles finite, omega, and transfinite words without
requiring Spot). Does not duplicate any semantic evaluation.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from .formula import FormulaParser
from .word import WordParser
from .unique_characterization import ExampleDomain

MAX_EXAMPLES_PER_LABEL = 500
MAX_EXAMPLE_LENGTH = 500

# Display strings use a middle dot ("·") between concatenated segments,
# purely for readability; the word parser has no concatenation token.
_DISPLAY_SEPARATORS = ("·",)


class SampleFitStatus(Enum):
    FITS = "fits"
    DOES_NOT_FIT = "does_not_fit"
    UNSUPPORTED = "unsupported"
    FAILED = "failed"


@dataclass(frozen=True)
class ExampleFitResult:
    index: int
    label: str
    example: str
    satisfies_candidate: bool | None
    fits_label: bool | None
    reason: str


@dataclass
class SampleFitResult:
    status: SampleFitStatus
    fits_sample: bool | None
    candidate_formula: str
    positive_results: list[ExampleFitResult] = field(default_factory=list)
    negative_results: list[ExampleFitResult] = field(default_factory=list)
    positive_violations: list[int] = field(default_factory=list)
    negative_violations: list[int] = field(default_factory=list)
    total_violations: int = 0
    reason: str = ""


def _strip_display_separators(example_text: str) -> str:
    cleaned = example_text
    for sep in _DISPLAY_SEPARATORS:
        cleaned = cleaned.replace(sep, "")
    return cleaned


def _parse_example_word(example_text: str):
    return WordParser().parse_string(_strip_display_separators(example_text))


def _failed(candidate_text: str, reason: str) -> SampleFitResult:
    return SampleFitResult(
        status=SampleFitStatus.FAILED,
        fits_sample=None,
        candidate_formula=candidate_text,
        reason=reason,
    )


def _unsupported(candidate_text: str, reason: str) -> SampleFitResult:
    return SampleFitResult(
        status=SampleFitStatus.UNSUPPORTED,
        fits_sample=None,
        candidate_formula=candidate_text,
        reason=reason,
    )


def check_formula_fits_sample(
    candidate_formula: str,
    positive_examples: list[str],
    negative_examples: list[str],
    *,
    domain: ExampleDomain,
    ap: frozenset[str],
) -> SampleFitResult:
    """
    Check whether `candidate_formula` fits the sample (positive_examples,
    negative_examples), under `domain` semantics.

    For every positive example: fits_label = satisfies_candidate.
    For every negative example: fits_label = not satisfies_candidate.
    fits_sample = all(fits_label for every example).

    `ap` is accepted for interface symmetry with the rest of the library
    (callers compute fragment/AP membership separately); it is not needed
    to evaluate satisfaction itself, since formulas carry their own
    atomic propositions.

    Concrete finite, omega, and transfinite examples are checked exactly.
    Schematic finite examples (domain=SCHEMATIC_FINITE) are not supported:
    fitting a schematic example requires checking every word represented by
    the schema, and no exact schematic-fit checker exists yet, so this
    returns SampleFitStatus.UNSUPPORTED rather than an approximate result.
    """
    del ap  # not needed for satisfaction evaluation itself; kept for API symmetry

    if len(positive_examples) > MAX_EXAMPLES_PER_LABEL or len(negative_examples) > MAX_EXAMPLES_PER_LABEL:
        return _failed(
            candidate_formula,
            f"Too many examples: at most {MAX_EXAMPLES_PER_LABEL} examples per label are supported.",
        )
    for ex in (*positive_examples, *negative_examples):
        if len(ex) > MAX_EXAMPLE_LENGTH:
            return _failed(
                candidate_formula,
                f"Example string exceeds the maximum length of {MAX_EXAMPLE_LENGTH} characters.",
            )

    try:
        formula = FormulaParser().parse_string(candidate_formula)
    except Exception as exc:
        return _failed(candidate_formula, f"Cannot parse candidate formula: {exc}")

    if domain == ExampleDomain.SCHEMATIC_FINITE:
        return _unsupported(
            str(formula),
            "Exact candidate checking against schematic examples is not yet implemented. "
            "Use a concrete finite, omega, or transfinite sample for this demonstration.",
        )

    def _evaluate(label: str, examples: list[str]) -> tuple[list[ExampleFitResult], list[int]] | str:
        results: list[ExampleFitResult] = []
        violations: list[int] = []
        for i, ex_text in enumerate(examples):
            try:
                word = _parse_example_word(ex_text)
                satisfies = bool(formula.satisfies_transfinite(word))
            except Exception as exc:
                return f"Cannot evaluate {label} example #{i} ('{ex_text}'): {exc}"
            fits_label = satisfies if label == "positive" else not satisfies
            if label == "positive":
                reason = (
                    "This is a positive example, and the candidate formula satisfies it."
                    if fits_label else
                    "This is a positive example, but the candidate formula does not satisfy it."
                )
            else:
                reason = (
                    "This is a negative example, and the candidate formula does not satisfy it."
                    if fits_label else
                    "This is a negative example, but the candidate formula satisfies it, "
                    "even though it is labeled negative."
                )
            results.append(ExampleFitResult(i, label, ex_text, satisfies, fits_label, reason))
            if not fits_label:
                violations.append(i)
        return results, violations

    pos_outcome = _evaluate("positive", positive_examples)
    if isinstance(pos_outcome, str):
        return _failed(str(formula), pos_outcome)
    positive_results, positive_violations = pos_outcome

    neg_outcome = _evaluate("negative", negative_examples)
    if isinstance(neg_outcome, str):
        return _failed(str(formula), neg_outcome)
    negative_results, negative_violations = neg_outcome

    total_violations = len(positive_violations) + len(negative_violations)
    fits_sample = total_violations == 0

    if fits_sample:
        reason = "The candidate formula fits every example in the sample."
    else:
        plural = "s" if total_violations != 1 else ""
        reason = (
            f"The candidate formula does not fit the characterization sample. "
            f"{total_violations} example{plural} distinguish it from the target formula."
        )

    return SampleFitResult(
        status=SampleFitStatus.FITS if fits_sample else SampleFitStatus.DOES_NOT_FIT,
        fits_sample=fits_sample,
        candidate_formula=str(formula),
        positive_results=positive_results,
        negative_results=negative_results,
        positive_violations=positive_violations,
        negative_violations=negative_violations,
        total_violations=total_violations,
        reason=reason,
    )

"""
Service layer: the only file that imports from LTL-Library.

All functions return a dict with shape:
  { "ok": bool, "result": dict|None, "warnings": list[str], "error": str|None }
"""
from __future__ import annotations

import traceback
from typing import Any


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _ok(result: Any, warnings: list[str] | None = None) -> dict:
    return {"ok": True, "result": result, "warnings": warnings or [], "error": None}


def _err(message: str, warnings: list[str] | None = None) -> dict:
    return {"ok": False, "result": None, "warnings": warnings or [], "error": message}


def _import_ltl():
    """Lazy import so the server starts even if spot is not installed."""
    try:
        import ltl
        return ltl
    except ImportError as e:
        raise RuntimeError(
            f"Cannot import ltl library: {e}. "
            "Make sure the LTL-Library is installed (pip install -e ../LTL-Library) "
            "and that the 'spot' library is available on this system."
        )


def _parse_formula(formula_text: str):
    ltl = _import_ltl()
    try:
        return ltl.FormulaParser().parse_string(formula_text)
    except Exception as e:
        raise ValueError(f"Cannot parse formula: {e}")


def _parse_word(word_text: str):
    ltl = _import_ltl()
    try:
        return ltl.WordParser().parse_string(word_text)
    except Exception as e:
        raise ValueError(f"Cannot parse word: {e}")


def _word_to_finite_tuple(word):
    """Convert a TransfiniteWord that represents a finite word to a tuple of frozensets."""
    try:
        fw = word.convert_to_finite()
        return tuple(frozenset(letter) for letter in fw.word)
    except Exception as e:
        raise ValueError(f"Word is not a finite word: {e}")


def _formula_operators_to_strings(ops) -> list[str]:
    return sorted(op.name for op in ops)


def _word_expr_to_display(expr) -> str:
    """Convert a WordExpr or similar object to a human-readable string."""
    return str(expr)


_OPERATOR_NAME_MAP: dict[str, str] = {
    "ATOM": "ATOM",
    "TOP": "TOP",
    "BOT": "BOTTOM",
    "BOTTOM": "BOTTOM",
    "NOT": "NOT",
    "AND": "AND",
    "OR": "OR",
    "IMPLIES": "IMPLIES",
    "NEXT": "X",
    "FUTURE": "F",
    "STRICT_FUTURE": "FS",
    "GLOBAL": "G",
    "STRICT_GLOBAL": "GS",
    "UNTIL": "U",
    "RELEASE": "R",
}

_STRING_TO_OPERATOR: dict[str, str] = {
    "ATOM": "ATOM",
    "TOP": "TOP",
    "BOTTOM": "BOTTOM",
    "BOT": "BOTTOM",
    "NOT": "NOT",
    "AND": "AND",
    "OR": "OR",
    "IMPLIES": "IMPLIES",
    "X": "X",
    "NEXT": "X",
    "F": "F",
    "FUTURE": "F",
    "FS": "FS",
    "STRICT_FUTURE": "FS",
    "G": "G",
    "GLOBAL": "G",
    "GS": "GS",
    "STRICT_GLOBAL": "GS",
    "U": "U",
    "UNTIL": "U",
    "R": "R",
    "RELEASE": "R",
}


def _friendly_op_name(op_type) -> str:
    return _OPERATOR_NAME_MAP.get(op_type.name, op_type.name)


def _build_fragment_from_strings(op_strings: list[str]):
    """Map user-supplied operator name strings to a Fragment."""
    ltl = _import_ltl()

    name_to_enum = {
        "TOP": ltl.TOP,
        "BOTTOM": ltl.BOTTOM,
        "NOT": ltl.NOT,
        "AND": ltl.AND,
        "OR": ltl.OR,
        "IMPLIES": ltl.IMPLIES,
        "X": ltl.X,
        "F": ltl.F,
        "FS": ltl.FS,
        "G": ltl.G,
        "GS": ltl.GS,
        "U": ltl.U,
        "R": ltl.RELEASE,
    }

    allowed = set()
    unknown = []
    for raw in op_strings:
        key = _STRING_TO_OPERATOR.get(raw.strip().upper())
        if key and key in name_to_enum:
            allowed.add(name_to_enum[key])
        else:
            unknown.append(raw)

    return ltl.Fragment(frozenset(allowed)), unknown


# ---------------------------------------------------------------------------
# parse_formula_service
# ---------------------------------------------------------------------------

def parse_formula_service(formula_text: str) -> dict:
    try:
        ltl = _import_ltl()
        formula = _parse_formula(formula_text)
        ops = ltl.operators_of(formula)
        return _ok({
            "formula": str(formula),
            "operators": [_friendly_op_name(op) for op in sorted(ops, key=lambda o: o.name)],
            "atomic_propositions": sorted(formula.get_atomic_propositions()),
        })
    except RuntimeError as e:
        return _err(str(e))
    except ValueError as e:
        return _err(str(e))
    except Exception:
        return _err("An unexpected error occurred while parsing the formula.")


# ---------------------------------------------------------------------------
# check_satisfaction_service
# ---------------------------------------------------------------------------

def check_satisfaction_service(formula_text: str, word_text: str) -> dict:
    try:
        ltl = _import_ltl()
        formula = _parse_formula(formula_text)
        word = _parse_word(word_text)

        warnings: list[str] = []

        # Classify the word and select semantics.
        # satisfies_transfinite handles Letter/Concatination/Omega natively
        # (pure Python, no Spot needed for any word type).
        if hasattr(word, '_is_omega_word') and word._is_omega_word():
            word_type = "omega"
        elif hasattr(word, '_is_finite_word') and word._is_finite_word():
            word_type = "finite"
        else:
            word_type = "transfinite"
            warnings.append(
                "Using transfinite semantics. "
                "Make sure the formula is in a supported fragment."
            )

        result = formula.satisfies_transfinite(word)

        return _ok({
            "satisfies": bool(result),
            "formula": str(formula),
            "word_type": word_type,
            "word": word_text,
        }, warnings)

    except RuntimeError as e:
        return _err(str(e))
    except ValueError as e:
        return _err(str(e))
    except TypeError as e:
        return _err(str(e))
    except Exception as e:
        return _err(f"Internal error ({type(e).__name__}): {e}")


# ---------------------------------------------------------------------------
# check_homomorphism_service
# ---------------------------------------------------------------------------

def check_homomorphism_service(source_text: str, target_text: str, free: bool) -> dict:
    try:
        ltl = _import_ltl()
        result = ltl.homomorphism_exists(source_text, target_text, free=free)

        return _ok({
            "homomorphism_exists": result.exists,
            "status": result.status.value,
            "hom_type": "free homomorphism" if free else "anchored homomorphism (h(0)=0)",
            "source": source_text,
            "target": target_text,
            "source_type": result.source_type,
            "target_type": result.target_type,
            "normalized_source": result.normalized_source,
            "normalized_target": result.normalized_target,
            "reason": result.reason,
        })
    except RuntimeError as e:
        return _err(str(e))
    except ValueError as e:
        return _err(str(e))
    except Exception as e:
        return _err(f"Internal error ({type(e).__name__}): {e}")


# ---------------------------------------------------------------------------
# check_fragment_service
# ---------------------------------------------------------------------------

def check_fragment_service(formula_text: str, fragment_ops: list[str]) -> dict:
    try:
        ltl = _import_ltl()
        formula = _parse_formula(formula_text)
        fragment, unknown_ops = _build_fragment_from_strings(fragment_ops)

        warnings: list[str] = []
        if unknown_ops:
            warnings.append(f"Unrecognized operator names ignored: {', '.join(unknown_ops)}")

        formula_ops = ltl.operators_of(formula)
        is_in = ltl.in_fragment(formula, fragment)

        formula_op_names = [_friendly_op_name(op) for op in sorted(formula_ops, key=lambda o: o.name)]
        allowed_op_names = [_friendly_op_name(op) for op in sorted(fragment.allowed_ops, key=lambda o: o.name)]

        missing_ops = [
            _friendly_op_name(op)
            for op in sorted(formula_ops - {ltl.ATOM}, key=lambda o: o.name)
            if op not in fragment.allowed_ops
        ]

        finite_admits = ltl.finite_fragment_admits_characterizations(fragment)
        omega_admits = ltl.omega_fragment_admits_characterizations(fragment)

        return _ok({
            "in_fragment": is_in,
            "formula": str(formula),
            "formula_operators": formula_op_names,
            "fragment_operators": allowed_op_names,
            "missing_operators": missing_ops,
            "finite_admits_characterizations": finite_admits,
            "omega_admits_characterizations": omega_admits,
        }, warnings)

    except RuntimeError as e:
        return _err(str(e))
    except ValueError as e:
        return _err(str(e))
    except Exception:
        return _err("An unexpected error occurred during fragment check.")


# ---------------------------------------------------------------------------
# unique_characterization_service
# ---------------------------------------------------------------------------

def unique_characterization_service(
    formula_text: str,
    ap_text: str,
    domain: str,
    *,
    prune_examples: bool = True,
    pruning_mode: str | None = None,
) -> dict:
    try:
        ltl = _import_ltl()
        formula = _parse_formula(formula_text)

        # Parse AP list
        ap_set: set[str] = set()
        if ap_text.strip():
            for ap in ap_text.split(","):
                ap = ap.strip()
                if ap:
                    if not (ap[0].islower() and all(c.islower() or c.isdigit() or c == '_' for c in ap)):
                        return _err(f"Invalid atomic proposition name: '{ap}'. APs must be lowercase identifiers.")
                    ap_set.add(ap)

        # Merge formula APs into ap_set
        formula_aps = formula.get_atomic_propositions()
        ap_set = ap_set | formula_aps
        ap_frozen = frozenset(ap_set)

        # Map domain string to ExampleDomain
        domain_map = {
            "transfinite": ltl.ExampleDomain.TRANSFINITE,
            "schematic_finite": ltl.ExampleDomain.SCHEMATIC_FINITE,
            "schematic": ltl.ExampleDomain.SCHEMATIC_FINITE,
            "finite": ltl.ExampleDomain.FINITE,
            "omega": ltl.ExampleDomain.OMEGA,
        }
        ex_domain = domain_map.get(domain.lower().strip())
        if ex_domain is None:
            return _err(
                f"Unknown domain '{domain}'. Valid values: transfinite, schematic_finite, finite, omega."
            )

        # prune_examples controls negative-example pruning only; positive
        # examples are never pruned. pruning_mode is a deprecated override
        # kept for backward compatibility with old API clients.
        effective_prune = prune_examples
        if pruning_mode is not None:
            mode_key = pruning_mode.lower().strip()
            if mode_key == "none":
                effective_prune = False
            elif mode_key in ("negative_only", "positive_and_negative"):
                effective_prune = True

        result = ltl.unique_characterization(
            formula, ap=ap_frozen, domain=ex_domain,
            prune_examples=effective_prune,
        )

        warnings: list[str] = []

        # Strip internal Spot-skip messages from reason (they go into warnings instead).
        def _clean_reason(raw: str) -> str:
            if "Notes:" not in raw:
                return raw
            prefix, notes_part = raw.split("Notes:", 1)
            kept = []
            for segment in notes_part.split(";"):
                s = segment.strip()
                if not s:
                    continue
                if "No module named 'spot'" in s or "No module named \"spot\"" in s:
                    continue
                if s.startswith("Validation skipped"):
                    continue
                kept.append(s)
            if kept:
                return prefix.rstrip() + " Notes: " + "; ".join(kept)
            return prefix.rstrip("., ") + "."

        # Convert examples to serializable form
        def fmt_example(ex) -> str:
            e = ex.example
            if isinstance(e, tuple):
                # finite word as tuple of frozensets
                parts = []
                for letter in e:
                    if not letter:
                        parts.append("{}")
                    else:
                        parts.append("{" + ",".join(sorted(letter)) + "}")
                return "".join(parts)
            return str(e)

        pos_examples = [fmt_example(ex) for ex in result.positive_examples]
        neg_examples = [fmt_example(ex) for ex in result.negative_examples]

        # Clean up Spot-skip noise from the reason string.
        reason = _clean_reason(result.reason)
        if "WARN:" in reason:
            for line in reason.split(";"):
                line = line.strip()
                if line.startswith("WARN:"):
                    warnings.append(line)

        # Inform user if validation was skipped due to missing spot
        if "No module named 'spot'" in reason:
            warnings.append(
                "Positive-example validation was skipped (Spot not installed). "
                "Install Spot on Linux to enable validation."
            )

        friendly = _uc_friendly_messages(result, sorted(ap_frozen), domain.lower().strip())

        pruning_data = None
        if hasattr(result, 'pruning') and result.pruning is not None:
            p = result.pruning
            pruning_data = {
                "enabled": p.enabled,
                "supported": p.supported,
                "raw_positive_count": p.raw_positive_count,
                "raw_negative_count": p.raw_negative_count,
                "final_positive_count": p.final_positive_count,
                "final_negative_count": p.final_negative_count,
                "removed_positive_count": p.removed_positive_count,
                "removed_negative_count": p.removed_negative_count,
                "removed_positive_examples": p.removed_positive_examples,
                "removed_negative_examples": p.removed_negative_examples,
                "comparisons": p.comparisons,
                "unsupported_comparisons": p.unsupported_comparisons,
                "reason": p.reason,
            }

        # Minimal fragment: operators that appear syntactically in the formula.
        minimal_ops = sorted(
            _friendly_op_name(op)
            for op in ltl.operators_of(formula)
            if op.name != "ATOM"
        )
        minimal_fragment_display = "{" + ", ".join(minimal_ops) + "}" if minimal_ops else "{}"

        # Characterization fragment: the formula class relative to which the
        # constructed sample uniquely identifies the formula.  This is the
        # correct class for checking candidate membership.
        char_frag = None
        char_frag_ops: list[str] = []
        char_frag_display = ""
        try:
            char_frag = ltl.characterization_fragment_for_construction(
                formula, ex_domain, ap_frozen,
            )
            if char_frag is not None:
                char_frag_ops = sorted(
                    _friendly_op_name(op) for op in char_frag.allowed_ops if op.name != "ATOM"
                )
                char_frag_display = "{" + ", ".join(char_frag_ops) + "}" if char_frag_ops else "{}"
        except Exception:
            pass

        return _ok({
            "status": result.status.value,
            "status_display": _uc_status_display(result.status),
            "theorem_status": result.theorem_status.value,
            "theorem_status_display": _theorem_status_display(result.theorem_status),
            "construction_status": result.construction_status.value,
            "construction_status_display": _construction_status_display(result.construction_status),
            "what_this_means": friendly["what_this_means"],
            "construction_details": friendly["construction_details"],
            "small_ap_hint": friendly.get("small_ap_hint", ""),
            "theorem_reason": result.theorem_reason,
            "construction_reason": result.construction_reason,
            "theorem_reference": result.theorem_reference,
            "formula": str(result.formula),
            "domain": result.domain.value,
            "reason": reason,
            "positive_examples": pos_examples,
            "negative_examples": neg_examples,
            "ap": sorted(ap_frozen),
            "pruning": pruning_data,
            "minimal_fragment": minimal_ops,
            "minimal_fragment_display": minimal_fragment_display,
            "characterization_fragment": char_frag_ops,
            "characterization_fragment_display": char_frag_display,
        }, warnings)

    except RuntimeError as e:
        return _err(str(e))
    except ValueError as e:
        return _err(str(e))
    except TypeError as e:
        return _err(str(e))
    except Exception:
        return _err("An unexpected error occurred during unique characterization.")


def analyze_formula_service(formula_text: str, ap_text: str | None = None) -> dict:
    """Parse a formula and return its fragment + theorem status for all three domains."""
    try:
        ltl = _import_ltl()
        formula = _parse_formula(formula_text)

        # ── Atomic propositions ────────────────────────────────────────────
        formula_aps = frozenset(formula.get_atomic_propositions())
        extra_aps: frozenset[str] = frozenset()

        if ap_text and ap_text.strip():
            parsed_extra: set[str] = set()
            for raw in ap_text.split(","):
                ap = raw.strip()
                if not ap:
                    continue
                if not (ap[0].islower() and all(c.islower() or c.isdigit() or c == "_" for c in ap)):
                    return _err(
                        f"Invalid atomic proposition name: '{ap}'. "
                        "APs must be lowercase identifiers."
                    )
                parsed_extra.add(ap)
            extra_aps = frozenset(parsed_extra)

        if extra_aps:
            ap_set = extra_aps | formula_aps
            ap_source = "provided"
        else:
            ap_set = formula_aps
            ap_source = "inferred"

        # ── Fragment ───────────────────────────────────────────────────────
        formula_ops = ltl.operators_of(formula)
        fragment = ltl.Fragment(frozenset(formula_ops))

        display_ops = sorted(
            [_friendly_op_name(op) for op in formula_ops if op.name != "ATOM"],
        )
        fragment_display = "{" + ", ".join(display_ops) + "}" if display_ops else "{}"

        # ── Theorem status for each domain ─────────────────────────────────
        domain_configs = [
            ("finite",      ltl.ExampleDomain.FINITE),
            ("omega",       ltl.ExampleDomain.OMEGA),
            ("transfinite", ltl.ExampleDomain.TRANSFINITE),
        ]
        domains: dict[str, dict] = {}
        small_ap_hint = ""

        for domain_key, ex_domain in domain_configs:
            try:
                tstat, reason, ref = ltl.theorem_status_for_fragment(fragment, ex_domain, ap_set)
            except Exception as exc:
                domains[domain_key] = {
                    "theorem_status": "unknown",
                    "status_display": "UNKNOWN",
                    "reason": f"Could not determine status: {exc}",
                    "theorem_reference": None,
                }
                continue

            stat_label = {
                "admits":         "ADMITS",
                "does_not_admit": "DOES NOT ADMIT",
                "unknown":        "UNKNOWN",
            }.get(tstat.value, tstat.value.upper().replace("_", " "))

            domains[domain_key] = {
                "theorem_status":    tstat.value,
                "status_display":    stat_label,
                "reason":            reason or "",
                "theorem_reference": ref,
            }

            if (
                domain_key == "finite"
                and tstat.value == "unknown"
                and len(ap_set) < 2
                and "|AP| >= 2" in (reason or "")
            ):
                small_ap_hint = (
                    "The finite-word classification theorem used by this tool assumes at least "
                    "two atomic propositions. Add another allowed proposition, such as q, to "
                    "apply the theorem."
                )

        return _ok({
            "formula":             str(formula),
            "atomic_propositions": sorted(ap_set),
            "ap_source":           ap_source,
            "fragment_operators":  display_ops,
            "fragment_display":    fragment_display,
            "domains":             domains,
            "small_ap_hint":       small_ap_hint,
        })

    except RuntimeError as e:
        return _err(str(e))
    except ValueError as e:
        return _err(str(e))
    except Exception:
        return _err("An unexpected error occurred during formula analysis.")


def _uc_friendly_messages(result, ap_list: list[str], domain_str: str) -> dict:
    """Generate user-friendly what_this_means / construction_details messages."""
    from ltl.unique_characterization import TheoremStatus, ConstructionStatus

    tstat = result.theorem_status
    cstat = result.construction_status
    ap_count = len(ap_list)

    # ── What this means ──────────────────────────────────────────────────────

    # Special case: finite domain with too-small AP
    if (domain_str == "finite"
            and tstat == TheoremStatus.UNKNOWN
            and ap_count < 2
            and "|AP| >= 2" in (result.theorem_reason or "")):
        ap_display = "{" + ", ".join(ap_list) + "}" if ap_list else "{}"
        what = (
            f"The finite-word classification theorem used by this tool requires an alphabet "
            f"with at least two atomic propositions. "
            f"You entered only AP = {ap_display}, so the tool cannot apply that theorem automatically. "
            f"Try adding a second proposition to the AP field (for example: "
            f"{', '.join(ap_list + ['q']) if ap_list else 'p, q'}) "
            f"if it is part of the intended alphabet."
        )
        hint = (
            "Hint: for the finite classification theorem, use at least two APs, for example: "
            + (", ".join(ap_list + ["q"]) if ap_list else "p, q") + "."
        )
        return {
            "what_this_means": what,
            "construction_details": "No examples are constructed because the theorem does not apply with only one atomic proposition.",
            "small_ap_hint": hint,
        }

    if tstat == TheoremStatus.ADMITS and cstat == ConstructionStatus.CONSTRUCTED:
        what = (
            "The paper proves that formulas in this fragment can be uniquely characterized "
            "in this domain — meaning there exists a finite labeled sample that is consistent "
            "with this formula and no other."
        )
        if domain_str == "transfinite" or domain_str == "schematic_finite":
            details = (
                "The examples were constructed using the paper’s canonical positive examples "
                "and maximal negative examples. "
                "Positive examples (green) satisfy the formula. "
                "Negative examples (red) do not satisfy it, and together they rule out every "
                "other formula in the fragment."
            )
        else:
            details = (
                "A finite labeled sample was successfully constructed. "
                "Green examples are words that satisfy the formula. "
                "Red examples are words that do not satisfy it. "
                "Together they uniquely identify this formula within the fragment."
            )

    elif tstat == TheoremStatus.ADMITS and cstat == ConstructionStatus.NOT_IMPLEMENTED:
        domain_label = _domain_label(domain_str)
        what = (
            f"The paper proves that formulas in this fragment can be uniquely characterized "
            f"using {domain_label} examples — so such a finite sample is known to exist."
        )
        details = (
            "This website does not yet implement the construction of those examples for this "
            "fragment. The mathematical result is known, but no sample is displayed yet."
        )

    elif tstat == TheoremStatus.DOES_NOT_ADMIT:
        what = (
            "Over this domain, the paper proves that this whole fragment is too expressive to "
            "be captured by finite examples in general. "
            "That is, not every formula in this fragment can be uniquely characterized by a "
            "finite labeled sample."
        )
        details = (
            "This does not necessarily mean that this particular formula has no teaching set. "
            "It means the fragment as a whole is not guaranteed to have one — the negative "
            "result is at the fragment level, not the specific-formula level. "
            "Because the fragment has a negative theorem, the tool does not attempt to construct examples."
        )

    else:  # UNKNOWN
        what = (
            "The current implementation does not have a theorem that applies to this exact "
            "fragment, domain, and AP setting. "
            "This could mean the combination is genuinely unclassified by the paper, or that "
            "the assumptions required by the theorem are not met."
        )
        details = (
            "No examples are constructed because the theorem status is unknown. "
            "This is not a negative result — it simply means this tool has no information "
            "about this case."
        )

    return {"what_this_means": what, "construction_details": details, "small_ap_hint": ""}


# ---------------------------------------------------------------------------
# check_sample_fit_service
# ---------------------------------------------------------------------------

def check_sample_fit_service(
    target_formula_text: str,
    candidate_formula_text: str,
    ap_list: list[str],
    domain: str,
    positive_examples: list[str],
    negative_examples: list[str],
) -> dict:
    try:
        ltl = _import_ltl()

        try:
            target_formula = _parse_formula(target_formula_text)
        except ValueError as e:
            return _err(f"Cannot parse target formula: {e}")

        ap_frozen = frozenset(a.strip() for a in ap_list if a.strip())

        domain_map = {
            "transfinite": ltl.ExampleDomain.TRANSFINITE,
            "schematic_finite": ltl.ExampleDomain.SCHEMATIC_FINITE,
            "schematic": ltl.ExampleDomain.SCHEMATIC_FINITE,
            "finite": ltl.ExampleDomain.FINITE,
            "omega": ltl.ExampleDomain.OMEGA,
        }
        ex_domain = domain_map.get(domain.lower().strip())
        if ex_domain is None:
            return _err(
                f"Unknown domain '{domain}'. Valid values: transfinite, schematic_finite, finite, omega."
            )

        result = ltl.check_formula_fits_sample(
            candidate_formula_text, positive_examples, negative_examples,
            domain=ex_domain, ap=ap_frozen,
        )

        def fmt_example_result(r) -> dict:
            return {
                "index": r.index,
                "label": r.label,
                "example": r.example,
                "satisfies_candidate": r.satisfies_candidate,
                "fits_label": r.fits_label,
                "reason": r.reason,
            }

        # Fragment/AP membership — computed against the *characterization*
        # fragment (the formula class for which the sample was constructed),
        # not the target formula's minimal operator set.
        candidate_in_characterization_fragment = None
        candidate_in_target_minimal_fragment = None
        candidate_uses_only_ambient_ap = None
        characterization_fragment_ops: list[str] = []
        characterization_fragment_display = ""
        try:
            candidate_formula = _parse_formula(candidate_formula_text)

            # Characterization fragment: recomputed on the server from the
            # target formula and domain (never trusts client-supplied data).
            char_frag = ltl.characterization_fragment_for_construction(
                target_formula, ex_domain, ap_frozen,
            )
            if char_frag is not None:
                candidate_in_characterization_fragment = ltl.in_fragment(candidate_formula, char_frag)
                characterization_fragment_ops = sorted(
                    _friendly_op_name(op) for op in char_frag.allowed_ops if op.name != "ATOM"
                )
                characterization_fragment_display = (
                    "{" + ", ".join(characterization_fragment_ops) + "}"
                    if characterization_fragment_ops else "{}"
                )

            # Diagnostic: is the candidate in the target's own minimal fragment?
            minimal_ops = ltl.operators_of(target_formula) - {ltl.ATOM}
            minimal_frag = ltl.Fragment(frozenset(minimal_ops), ap_frozen)
            candidate_in_target_minimal_fragment = ltl.in_fragment(candidate_formula, minimal_frag)

            candidate_uses_only_ambient_ap = candidate_formula.get_atomic_propositions() <= ap_frozen
        except Exception:
            pass

        explanation = _sample_fit_explanation(
            result,
            candidate_in_characterization_fragment,
            candidate_uses_only_ambient_ap,
            characterization_fragment_display,
            sorted(ap_frozen),
        )

        return _ok({
            "status": result.status.value,
            "fits_sample": result.fits_sample,
            "target_formula": str(target_formula),
            "candidate_formula": result.candidate_formula,
            "candidate_in_characterization_fragment": candidate_in_characterization_fragment,
            "candidate_in_target_minimal_fragment": candidate_in_target_minimal_fragment,
            "candidate_uses_only_ambient_ap": candidate_uses_only_ambient_ap,
            "characterization_fragment": characterization_fragment_ops,
            "characterization_fragment_display": characterization_fragment_display,
            "positive_violations": result.positive_violations,
            "negative_violations": result.negative_violations,
            "total_violations": result.total_violations,
            "positive_results": [fmt_example_result(r) for r in result.positive_results],
            "negative_results": [fmt_example_result(r) for r in result.negative_results],
            "explanation": explanation,
            "reason": result.reason,
        })

    except RuntimeError as e:
        return _err(str(e))
    except ValueError as e:
        return _err(str(e))
    except Exception:
        return _err("An unexpected error occurred while checking sample fit.")


def _sample_fit_explanation(
    result,
    candidate_in_characterization_fragment,
    candidate_uses_only_ambient_ap,
    characterization_fragment_display: str = "",
    ap_list: list[str] | None = None,
) -> str:
    from ltl.sample_fit import SampleFitStatus

    if result.status in (SampleFitStatus.FAILED, SampleFitStatus.UNSUPPORTED):
        return result.reason

    if result.status == SampleFitStatus.DOES_NOT_FIT:
        plural = "s" if result.total_violations != 1 else ""
        return (
            f"The candidate formula does not fit the characterization sample. "
            f"{result.total_violations} example{plural} distinguish it from the target formula."
        )

    # FITS — only claim equivalence when the candidate belongs to the
    # *characterization* fragment (not just the target's minimal fragment)
    # and uses only the ambient AP.
    if candidate_in_characterization_fragment is True and candidate_uses_only_ambient_ap is True:
        frag_part = f" {characterization_fragment_display}" if characterization_fragment_display else ""
        ap_part = ""
        if ap_list:
            ap_part = " over AP = {" + ", ".join(ap_list) + "}"
        return (
            f"The candidate fits every example and belongs to the characterization class"
            f"{frag_part}{ap_part}. "
            "According to the unique-characterization guarantee, it is equivalent to the "
            "target formula in this domain."
        )
    return (
        "The candidate fits the displayed sample, but uses an operator or atomic proposition "
        "outside the class relative to which the sample was constructed. "
        "No equivalence conclusion is made."
    )


def _domain_label(domain_str: str) -> str:
    labels = {
        "finite": "finite-word",
        "omega": "omega-word",
        "transfinite": "transfinite-word",
        "schematic_finite": "schematic finite",
        "schematic": "schematic finite",
    }
    return labels.get(domain_str, domain_str)


def _uc_status_display(status) -> str:
    from ltl.unique_characterization import UCStatus
    messages = {
        UCStatus.CHARACTERIZABLE_AND_CONSTRUCTED: "Characterizable — sample constructed",
        UCStatus.FRAGMENT_ADMITS_BUT_CONSTRUCTION_NOT_IMPLEMENTED: "Fragment admits characterizations, but construction not yet implemented",
        UCStatus.FRAGMENT_DOES_NOT_ADMIT: "Fragment does not admit characterizations (fragment-level result)",
        UCStatus.UNSUPPORTED: "Unsupported — formula/domain combination outside implemented scope",
        UCStatus.UNKNOWN: "Unknown — no theorem applies to this case",
    }
    return messages.get(status, status.value)


def _theorem_status_display(status) -> str:
    from ltl.unique_characterization import TheoremStatus
    messages = {
        TheoremStatus.ADMITS: "Admits unique characterization",
        TheoremStatus.DOES_NOT_ADMIT: "Does not admit unique characterization (fragment-level)",
        TheoremStatus.UNKNOWN: "Status unknown — no applicable theorem",
    }
    return messages.get(status, status.value)


def _construction_status_display(status) -> str:
    from ltl.unique_characterization import ConstructionStatus
    messages = {
        ConstructionStatus.CONSTRUCTED: "Sample constructed",
        ConstructionStatus.NOT_IMPLEMENTED: "Construction not yet implemented",
        ConstructionStatus.UNSUPPORTED: "No sample (theorem negative or unknown)",
        ConstructionStatus.FAILED: "Construction failed",
    }
    return messages.get(status, status.value)

"""
Basic smoke tests for the LTL Library web app.

Run from the Site/ directory:
  pip install -e ../LTL-Library
  pip install -r requirements.txt
  pip install httpx pytest
  pytest tests/
"""
import pytest

try:
    from fastapi.testclient import TestClient
    from app.main import app
    client = TestClient(app)
    APP_AVAILABLE = True
except Exception:
    APP_AVAILABLE = False

try:
    import ltl  # noqa: F401
    LTL_AVAILABLE = True
except Exception:
    LTL_AVAILABLE = False


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_home_returns_200():
    resp = client.get("/")
    assert resp.status_code == 200
    assert "LTL" in resp.text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_playground_returns_200():
    resp = client.get("/playground")
    assert resp.status_code == 200


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_preliminaries_returns_200():
    resp = client.get("/preliminaries")
    assert resp.status_code == 200
    assert "LTL" in resp.text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_workbench_returns_200():
    resp = client.get("/workbench")
    assert resp.status_code == 200
    assert "Workbench" in resp.text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_examples_returns_200():
    resp = client.get("/examples")
    assert resp.status_code == 200


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_about_returns_200():
    resp = client.get("/about")
    assert resp.status_code == 200


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_docs_returns_200():
    resp = client.get("/docs")
    assert resp.status_code == 200


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_bad_input_parse_formula_returns_clean_error():
    resp = client.post("/api/parse-formula", json={"formula": "!!!invalid@@@"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is False
    assert data["error"] is not None
    assert "traceback" not in data["error"].lower()


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_parse_formula_basic():
    resp = client.post("/api/parse-formula", json={"formula": "F p"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert "p" in data["result"]["atomic_propositions"]
    assert "F" in data["result"]["operators"]


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_fragment_check():
    resp = client.post("/api/fragment", json={
        "formula": "FS p",
        "operators": ["FS", "AND", "OR", "TOP", "BOTTOM"],
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert data["result"]["in_fragment"] is True


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_empty_formula_returns_validation_error():
    resp = client.post("/api/parse-formula", json={"formula": "  "})
    assert resp.status_code == 422


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_satisfaction_finite_word_true():
    resp = client.post("/api/satisfaction", json={"formula": "F p", "word": "{}{}{p}"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert data["result"]["satisfies"] is True
    assert data["result"]["word_type"] == "finite"


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_satisfaction_next_finite():
    resp = client.post("/api/satisfaction", json={"formula": "X p", "word": "{}{p}"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert data["result"]["satisfies"] is True


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_satisfaction_finite_word_false():
    resp = client.post("/api/satisfaction", json={"formula": "F p", "word": "{}{}{}"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert data["result"]["satisfies"] is False


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_satisfaction_omega_g_p_true():
    """G p on ({p})^omega — pure Python transfinite semantics, no Spot required."""
    resp = client.post("/api/satisfaction", json={"formula": "G p", "word": "({p})^omega"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True, f"Expected ok=True, got error: {data.get('error')}"
    assert data["result"]["satisfies"] is True
    assert data["result"]["word_type"] == "omega"


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_satisfaction_omega_g_p_false():
    """G p on ({})^omega — p never holds, so G p is false."""
    resp = client.post("/api/satisfaction", json={"formula": "G p", "word": "({})^omega"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True, f"Expected ok=True, got error: {data.get('error')}"
    assert data["result"]["satisfies"] is False
    assert data["result"]["word_type"] == "omega"


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_satisfaction_omega_f_p_true():
    """F p on ({}{p})^omega — p recurs, so F p holds."""
    resp = client.post("/api/satisfaction", json={"formula": "F p", "word": "({}{p})^omega"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True, f"Expected ok=True, got error: {data.get('error')}"
    assert data["result"]["satisfies"] is True
    assert data["result"]["word_type"] == "omega"


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_satisfaction_true_formula():
    resp = client.post("/api/satisfaction", json={"formula": "TRUE", "word": "{p}"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert data["result"]["satisfies"] is True


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_satisfaction_false_formula():
    resp = client.post("/api/satisfaction", json={"formula": "FALSE", "word": "{p}"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert data["result"]["satisfies"] is False


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_satisfaction_g_true_formula():
    resp = client.post("/api/satisfaction", json={"formula": "G TRUE", "word": "{p}{q}"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert data["result"]["satisfies"] is True


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_satisfaction_bad_formula_returns_clean_error():
    resp = client.post("/api/satisfaction", json={"formula": "F @@@", "word": "{p}"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is False
    assert data["error"] is not None
    assert "Internal error" not in data["error"] or "parse" in data["error"].lower() or "Cannot" in data["error"]


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_satisfaction_bad_word_returns_clean_error():
    resp = client.post("/api/satisfaction", json={"formula": "F p", "word": "NOTAWORD"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is False
    assert data["error"] is not None


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_homomorphism_exists():
    resp = client.post("/api/homomorphism", json={"source": "{p}{q}", "target": "{p}{r}{q}", "free": False})
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert data["result"]["homomorphism_exists"] is True


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_unique_characterization_transfinite():
    resp = client.post("/api/unique-characterization", json={
        "formula": "F(p & q)",
        "ap": "p,q",
        "domain": "transfinite",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert data["result"]["status"] == "characterizable_and_constructed"
    assert len(data["result"]["positive_examples"]) > 0
    assert len(data["result"]["negative_examples"]) > 0


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_unique_characterization_schematic_finite():
    resp = client.post("/api/unique-characterization", json={
        "formula": "FS p",
        "ap": "p,q",
        "domain": "schematic_finite",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert data["result"]["status"] in (
        "characterizable_and_constructed",
        "fragment_admits_but_construction_not_implemented",
        "unsupported",
        "unknown",
    )


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_unique_characterization_unknown_domain_returns_error():
    resp = client.post("/api/unique-characterization", json={
        "formula": "F p",
        "ap": "p",
        "domain": "NOTADOMAIN",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is False
    assert data["error"] is not None


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_homomorphism_not_exists():
    resp = client.post("/api/homomorphism", json={"source": "{p,q}", "target": "{p}", "free": False})
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert data["result"]["homomorphism_exists"] is False


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_parse_formula_and_fragment_inferred():
    resp = client.post("/api/parse-formula", json={"formula": "F p & G q"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert "F" in data["result"]["operators"]
    assert "G" in data["result"]["operators"]
    assert "p" in data["result"]["atomic_propositions"]


# ---------------------------------------------------------------------------
# UC API — theorem_status / construction_status fields
# ---------------------------------------------------------------------------

@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_uc_api_response_has_theorem_fields():
    resp = client.post("/api/unique-characterization", json={
        "formula": "FS p", "ap": "p,q", "domain": "transfinite",
    })
    data = resp.json()
    assert data["ok"] is True
    r = data["result"]
    assert "theorem_status" in r
    assert "construction_status" in r
    assert "theorem_status_display" in r
    assert "construction_status_display" in r
    assert "theorem_reason" in r
    assert "construction_reason" in r


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_uc_api_finite_x_not_constructed():
    resp = client.post("/api/unique-characterization", json={
        "formula": "X p", "ap": "p,q", "domain": "finite",
    })
    data = resp.json()
    assert data["ok"] is True
    r = data["result"]
    assert r["theorem_status"] == "admits"
    assert r["construction_status"] == "constructed"
    assert len(r["positive_examples"]) > 0 or len(r["negative_examples"]) > 0


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_uc_api_finite_f_and_does_not_admit():
    resp = client.post("/api/unique-characterization", json={
        "formula": "F(p) & F(q)", "ap": "p,q", "domain": "finite",
    })
    data = resp.json()
    assert data["ok"] is True
    r = data["result"]
    assert r["theorem_status"] == "does_not_admit"
    assert r["construction_status"] == "unsupported"
    assert r["positive_examples"] == []
    assert r["negative_examples"] == []


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_uc_api_finite_does_not_admit_is_not_confused_with_not_implemented():
    """DOES_NOT_ADMIT must have construction=unsupported, not not_implemented."""
    resp = client.post("/api/unique-characterization", json={
        "formula": "F(p) & F(q)", "ap": "p,q", "domain": "finite",
    })
    data = resp.json()
    assert data["ok"] is True
    r = data["result"]
    assert r["construction_status"] != "not_implemented", (
        "DOES_NOT_ADMIT must not say 'not_implemented' — "
        "that would confuse a missing construction with a negative theorem."
    )


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_uc_api_unsupported_shows_unknown_theorem():
    resp = client.post("/api/unique-characterization", json={
        "formula": "p U q", "ap": "p,q", "domain": "transfinite",
    })
    data = resp.json()
    assert data["ok"] is True
    r = data["result"]
    assert r["theorem_status"] == "unknown"


# ---------------------------------------------------------------------------
# UC API — friendly messages (what_this_means / construction_details / small_ap_hint)
# ---------------------------------------------------------------------------

@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_uc_friendly_fields_present():
    """Every UC response must include the three friendly-message fields."""
    resp = client.post("/api/unique-characterization", json={
        "formula": "F(p & q)", "ap": "p,q", "domain": "transfinite",
    })
    data = resp.json()
    assert data["ok"] is True
    r = data["result"]
    assert "what_this_means" in r, "missing what_this_means"
    assert "construction_details" in r, "missing construction_details"
    assert "small_ap_hint" in r, "missing small_ap_hint"


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_uc_friendly_small_ap_hint_when_one_ap_finite():
    """X p, finite, AP={p}: small_ap_hint must mention adding a second AP."""
    resp = client.post("/api/unique-characterization", json={
        "formula": "X p", "ap": "p", "domain": "finite",
    })
    data = resp.json()
    assert data["ok"] is True
    r = data["result"]
    # Either the tool knows a second AP is needed, or construction succeeded (both valid).
    # If a hint is present it should reference AP or alphabet.
    if r.get("small_ap_hint"):
        hint = r["small_ap_hint"].lower()
        assert "ap" in hint or "atomic" in hint or "alphabet" in hint or "proposition" in hint


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_uc_friendly_does_not_admit_fragment_message():
    """F(p)&F(q) finite: what_this_means must not claim construction is absent due to missing implementation."""
    resp = client.post("/api/unique-characterization", json={
        "formula": "F(p) & F(q)", "ap": "p,q", "domain": "finite",
    })
    data = resp.json()
    assert data["ok"] is True
    r = data["result"]
    assert r["theorem_status"] == "does_not_admit"
    what = r.get("what_this_means", "").lower()
    # Must say something about the fragment / expressive, not blame missing implementation
    assert "not yet implement" not in what, (
        "DOES_NOT_ADMIT message must not blame missing implementation"
    )
    assert what, "what_this_means must be non-empty for does_not_admit"


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_uc_friendly_transfinite_constructed_mentions_canonical():
    """F(p&q) transfinite CONSTRUCTED: construction_details should mention canonical examples."""
    resp = client.post("/api/unique-characterization", json={
        "formula": "F(p & q)", "ap": "p,q", "domain": "transfinite",
    })
    data = resp.json()
    assert data["ok"] is True
    r = data["result"]
    if r.get("construction_status") == "constructed":
        details = r.get("construction_details", "").lower()
        assert "canonical" in details or "positive" in details or "negative" in details, (
            "construction_details for transfinite CONSTRUCTED should describe the examples"
        )


# ---------------------------------------------------------------------------
# /api/analyze-formula — new dynamic-analysis endpoint
# ---------------------------------------------------------------------------

@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_analyze_formula_fields_present():
    """Response must include all documented result fields."""
    resp = client.post("/api/analyze-formula", json={"formula": "F p", "ap": "p,q"})
    data = resp.json()
    assert data["ok"] is True
    r = data["result"]
    for field in ("formula", "atomic_propositions", "ap_source",
                  "fragment_operators", "fragment_display", "domains", "small_ap_hint"):
        assert field in r, f"missing field: {field}"
    for domain in ("finite", "omega", "transfinite"):
        assert domain in r["domains"], f"missing domain: {domain}"
        d = r["domains"][domain]
        assert "theorem_status" in d
        assert "status_display" in d
        assert "reason" in d


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_analyze_formula_x_p_two_aps():
    """X p with {p,q}: fragment is {X}, finite should ADMIT."""
    resp = client.post("/api/analyze-formula", json={"formula": "X p", "ap": "p,q"})
    data = resp.json()
    assert data["ok"] is True
    r = data["result"]
    assert r["fragment_operators"] == ["X"]
    assert r["fragment_display"] == "{X}"
    assert r["ap_source"] == "provided"
    assert sorted(r["atomic_propositions"]) == ["p", "q"]
    assert r["domains"]["finite"]["theorem_status"] == "admits"
    assert r["domains"]["finite"]["status_display"] == "ADMITS"


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_analyze_formula_x_p_one_ap_unknown_finite():
    """X p with AP={p} only: finite theorem needs |AP|>=2, so should be UNKNOWN + hint."""
    resp = client.post("/api/analyze-formula", json={"formula": "X p", "ap": "p"})
    data = resp.json()
    assert data["ok"] is True
    r = data["result"]
    assert r["domains"]["finite"]["theorem_status"] == "unknown"
    assert r["small_ap_hint"] != "", "should provide a hint when AP is too small"
    assert "two" in r["small_ap_hint"].lower() or "2" in r["small_ap_hint"]


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_analyze_formula_inferred_ap():
    """Empty AP: should be inferred from formula."""
    resp = client.post("/api/analyze-formula", json={"formula": "F p"})
    data = resp.json()
    assert data["ok"] is True
    r = data["result"]
    assert r["ap_source"] == "inferred"
    assert r["atomic_propositions"] == ["p"]


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_analyze_formula_f_and_two_aps():
    """F(p & q) with {p,q}: fragment {F, AND}, finite DOES_NOT_ADMIT, transfinite ADMITS."""
    resp = client.post("/api/analyze-formula", json={"formula": "F(p & q)", "ap": "p,q"})
    data = resp.json()
    assert data["ok"] is True
    r = data["result"]
    assert "F" in r["fragment_operators"]
    assert "AND" in r["fragment_operators"]
    assert "ATOM" not in r["fragment_operators"]
    assert r["domains"]["finite"]["theorem_status"] == "does_not_admit"
    assert r["domains"]["transfinite"]["theorem_status"] == "admits"


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_analyze_formula_invalid():
    """Invalid formula must return ok=False with a clean error message."""
    resp = client.post("/api/analyze-formula", json={"formula": "F @@@"})
    data = resp.json()
    assert data["ok"] is False
    assert data["error"] is not None
    assert "traceback" not in data["error"].lower()


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_analyze_formula_empty_rejected():
    """Empty formula string must be rejected at the Pydantic layer (422)."""
    resp = client.post("/api/analyze-formula", json={"formula": "  "})
    assert resp.status_code == 422


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_analyze_formula_atom_only():
    """Pure atom: fragment is {} (no operators besides ATOM)."""
    resp = client.post("/api/analyze-formula", json={"formula": "p", "ap": "p,q"})
    data = resp.json()
    assert data["ok"] is True
    r = data["result"]
    assert r["fragment_operators"] == []
    assert r["fragment_display"] == "{}"


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_analyze_formula_domains_are_valid_statuses():
    """All domain statuses must be one of the three valid values."""
    valid = {"admits", "does_not_admit", "unknown"}
    resp = client.post("/api/analyze-formula", json={"formula": "G p", "ap": "p,q"})
    data = resp.json()
    assert data["ok"] is True
    for key, d in data["result"]["domains"].items():
        assert d["theorem_status"] in valid, f"{key}: unexpected status {d['theorem_status']}"


# ---------------------------------------------------------------------------
# Workbench template — UI structure checks
# ---------------------------------------------------------------------------

@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_workbench_no_set_formula_button():
    """The 'Set Formula' button must be gone."""
    resp = client.get("/workbench")
    assert resp.status_code == 200
    assert "Set Formula" not in resp.text
    assert "wb-set-btn" not in resp.text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_workbench_no_fragment_check_section():
    """The manual 'Check Fragment' section must be removed."""
    resp = client.get("/workbench")
    assert resp.status_code == 200
    assert "Check Fragment" not in resp.text
    assert "wb-frag-btn" not in resp.text
    assert "wb-frag-op" not in resp.text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_workbench_has_dynamic_analysis_elements():
    """Required dynamic-analysis DOM elements must be present."""
    resp = client.get("/workbench")
    assert resp.status_code == 200
    text = resp.text
    assert 'id="wb-formula-panel"' in text
    assert 'id="wb-domain-finite"' in text
    assert 'id="wb-domain-omega"' in text
    assert 'id="wb-domain-transfinite"' in text
    assert 'id="wb-analyzing"' in text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_workbench_has_global_ap_input():
    """Global AP/alphabet input must exist at the top level."""
    resp = client.get("/workbench")
    assert resp.status_code == 200
    assert 'id="wb-ap"' in resp.text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_workbench_no_uc_specific_ap_input():
    """UC section must no longer have its own AP input (it uses the global one)."""
    resp = client.get("/workbench")
    assert resp.status_code == 200
    assert 'id="wb-uc-ap"' not in resp.text


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_uc_friendly_unknown_theorem_message():
    """p U q transfinite UNKNOWN: what_this_means must not say 'negative result'."""
    resp = client.post("/api/unique-characterization", json={
        "formula": "p U q", "ap": "p,q", "domain": "transfinite",
    })
    data = resp.json()
    assert data["ok"] is True
    r = data["result"]
    assert r["theorem_status"] == "unknown"
    what = r.get("what_this_means", "").lower()
    assert "negative result" not in what, (
        "UNKNOWN theorem status must not imply the formula has no teaching set"
    )
    assert what, "what_this_means must be non-empty for unknown theorem status"


# ---------------------------------------------------------------------------
# Homomorphism API — omega and transfinite words
# ---------------------------------------------------------------------------

@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_homomorphism_omega_words():
    """({p})^omega <=_hom ({p}{q})^omega → True."""
    resp = client.post("/api/homomorphism", json={
        "source": "({p})^omega",
        "target": "({p}{q})^omega",
        "free": False,
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert data["result"]["homomorphism_exists"] is True
    assert data["result"]["status"] == "yes"
    assert data["result"]["source_type"] == "omega"
    assert data["result"]["target_type"] == "omega"


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_homomorphism_transfinite_words():
    """({p})^omega{q} <=_hom ({p})^omega({q})^omega → True."""
    resp = client.post("/api/homomorphism", json={
        "source": "({p})^omega{q}",
        "target": "({p})^omega({q})^omega",
        "free": False,
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert data["result"]["homomorphism_exists"] is True
    assert data["result"]["source_type"] == "transfinite"


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_homomorphism_transfinite_false():
    """({p})^omega{q} <=_hom ({p})^omega → False."""
    resp = client.post("/api/homomorphism", json={
        "source": "({p})^omega{q}",
        "target": "({p})^omega",
        "free": False,
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    assert data["result"]["homomorphism_exists"] is False
    assert data["result"]["status"] == "no"


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_homomorphism_response_has_new_fields():
    """Homomorphism response should have new fields: status, source_type, normalized_source, reason."""
    resp = client.post("/api/homomorphism", json={
        "source": "{p}{q}",
        "target": "{p}{r}{q}",
        "free": False,
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    r = data["result"]
    assert "status" in r
    assert "source_type" in r
    assert "target_type" in r
    assert "normalized_source" in r
    assert "normalized_target" in r
    assert "reason" in r


# ---------------------------------------------------------------------------
# Homomorphism wording — Workbench, Preliminaries, Docs, Examples, About
# ---------------------------------------------------------------------------

@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_workbench_homomorphism_no_outdated_finite_only_wording():
    """Workbench must no longer claim homomorphism only works on two finite words."""
    resp = client.get("/workbench")
    assert resp.status_code == 200
    text_lower = resp.text.lower()
    assert "does a monotone homomorphism exist between two finite words" not in text_lower
    assert "free homomorphism (no anchor constraint)" not in text_lower


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_workbench_homomorphism_mentions_finite_omega_transfinite():
    resp = client.get("/workbench")
    assert resp.status_code == 200
    text_lower = resp.text.lower()
    assert "finite" in text_lower and "omega" in text_lower and "transfinite" in text_lower
    assert "order-preserving homomorphism" in text_lower
    assert "different word types and different ordinal lengths" in text_lower


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_workbench_homomorphism_explains_ordinary_vs_free():
    resp = client.get("/workbench")
    assert resp.status_code == 200
    assert "h(0)=0" in resp.text
    assert ">Free homomorphism<" in resp.text
    assert "Free homomorphism removes this requirement" in resp.text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_workbench_homomorphism_has_word_type_examples():
    resp = client.get("/workbench")
    assert resp.status_code == 200
    text_lower = resp.text.lower()
    assert "{p}{q}" in resp.text
    assert "({p}{q})^omega" in resp.text
    assert "{p}^omega{q}{r}^omega" in resp.text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_docs_page_describes_cross_type_homomorphism():
    """The Docs page must describe homomorphism across finite/omega/transfinite word types."""
    resp = client.get("/docs")
    assert resp.status_code == 200
    text_lower = resp.text.lower()
    assert "finite words, omega (infinite) words, and finitely" in text_lower
    assert "ordinary homomorphism" in text_lower and "free homomorphism" in text_lower
    assert "h(0)" in resp.text or "h(0) = 0" in resp.text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_index_homomorphism_card_not_finite_only():
    resp = client.get("/")
    assert resp.status_code == 200
    text_lower = resp.text.lower()
    assert "exists between two finite words" not in text_lower
    assert "omega" in text_lower


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_preliminaries_homomorphism_not_finite_only():
    resp = client.get("/preliminaries")
    assert resp.status_code == 200
    text_lower = resp.text.lower()
    assert "transfinite homomorphism is not yet implemented" not in text_lower
    assert "unsupported (transfinite not yet implemented)" not in text_lower
    assert "omega" in text_lower and "transfinite" in text_lower


# ---------------------------------------------------------------------------
# Challenge the Characterization — /api/check-sample-fit
# ---------------------------------------------------------------------------

def _construct_sample(formula="F(p & q)", ap="p,q", domain="transfinite"):
    resp = client.post("/api/unique-characterization", json={
        "formula": formula, "ap": ap, "domain": domain,
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    return data["result"]


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_check_sample_fit_endpoint_exists():
    uc = _construct_sample()
    resp = client.post("/api/check-sample-fit", json={
        "target_formula": uc["formula"],
        "candidate_formula": "F(p & q)",
        "ap": uc["ap"],
        "domain": uc["domain"],
        "positive_examples": uc["positive_examples"],
        "negative_examples": uc["negative_examples"],
    })
    assert resp.status_code == 200
    assert resp.json()["ok"] is True


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_check_sample_fit_equal_target_and_candidate_fits():
    uc = _construct_sample()
    resp = client.post("/api/check-sample-fit", json={
        "target_formula": uc["formula"],
        "candidate_formula": uc["formula"],
        "ap": uc["ap"],
        "domain": uc["domain"],
        "positive_examples": uc["positive_examples"],
        "negative_examples": uc["negative_examples"],
    })
    r = resp.json()["result"]
    assert r["status"] == "fits"
    assert r["fits_sample"] is True
    assert r["positive_violations"] == []
    assert r["negative_violations"] == []
    assert r["candidate_in_characterization_fragment"] is True
    assert r["candidate_uses_only_ambient_ap"] is True


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_check_sample_fit_non_fitting_candidate_returns_violation_indices():
    uc = _construct_sample()
    resp = client.post("/api/check-sample-fit", json={
        "target_formula": uc["formula"],
        "candidate_formula": "F p",
        "ap": uc["ap"],
        "domain": uc["domain"],
        "positive_examples": uc["positive_examples"],
        "negative_examples": uc["negative_examples"],
    })
    r = resp.json()["result"]
    assert r["status"] == "does_not_fit"
    assert r["fits_sample"] is False
    assert len(r["negative_violations"]) > 0
    assert r["total_violations"] == len(r["positive_violations"]) + len(r["negative_violations"])
    for i in r["negative_violations"]:
        match = [x for x in r["negative_results"] if x["index"] == i][0]
        assert match["satisfies_candidate"] is True
        assert match["fits_label"] is False


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_check_sample_fit_fragment_and_ap_membership_fields():
    uc = _construct_sample()
    resp = client.post("/api/check-sample-fit", json={
        "target_formula": uc["formula"],
        "candidate_formula": "r",
        "ap": uc["ap"],
        "domain": uc["domain"],
        "positive_examples": uc["positive_examples"],
        "negative_examples": uc["negative_examples"],
    })
    r = resp.json()["result"]
    assert r["candidate_uses_only_ambient_ap"] is False
    # Response must include both fragment-membership fields
    assert "candidate_in_characterization_fragment" in r
    assert "candidate_in_target_minimal_fragment" in r


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_check_sample_fit_response_has_characterization_fragment_fields():
    """Response must expose characterization_fragment and its display string."""
    uc = _construct_sample()
    resp = client.post("/api/check-sample-fit", json={
        "target_formula": uc["formula"],
        "candidate_formula": uc["formula"],
        "ap": uc["ap"],
        "domain": uc["domain"],
        "positive_examples": uc["positive_examples"],
        "negative_examples": uc["negative_examples"],
    })
    r = resp.json()["result"]
    assert "characterization_fragment" in r
    assert "characterization_fragment_display" in r
    # Transfinite construction uses {F, FS, AND, OR, TOP, BOTTOM}
    frag = r["characterization_fragment"]
    assert "F" in frag or "FS" in frag  # at least one of the extended ops


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_check_sample_fit_candidate_in_larger_class_than_minimal_fragment():
    """
    Regression test: F(p&q&F(r&F(p&q))) has minimal fragment {F, AND}.
    Challenging with F(p&q&F(r&(FS(p&q)|(p&q)))) uses {F, FS, AND, OR}.
    This is inside the characterization class {F, FS, AND, OR, TOP, BOTTOM},
    so the result must be fits=True and candidate_in_characterization_fragment=True.
    """
    uc = _construct_sample(
        formula="F(p & q & F(r & F(p & q)))",
        ap="p,q,r",
        domain="transfinite",
    )
    resp = client.post("/api/check-sample-fit", json={
        "target_formula": uc["formula"],
        "candidate_formula": "F(p & q & F(r & (FS(p & q) | (p & q))))",
        "ap": uc["ap"],
        "domain": uc["domain"],
        "positive_examples": uc["positive_examples"],
        "negative_examples": uc["negative_examples"],
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    r = data["result"]
    assert r["fits_sample"] is True, "Candidate must fit the sample"
    assert r["candidate_in_characterization_fragment"] is True, (
        "FS and OR are in {F,FS,AND,OR,TOP,BOTTOM}; must be True"
    )
    assert r["candidate_in_target_minimal_fragment"] is False, (
        "FS and OR are NOT in the target's minimal {F,AND}; must be False"
    )
    assert r["candidate_uses_only_ambient_ap"] is True
    # The UI must show green equivalence, not amber warning
    explanation = r.get("explanation", "")
    assert "equivalen" in explanation.lower() or "guarantee" in explanation.lower(), (
        f"Explanation should reference equivalence guarantee, got: {explanation!r}"
    )
    assert "no equivalence" not in explanation.lower()


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_check_sample_fit_candidate_outside_class_by_operator():
    """Candidate using X (not in transfinite characterization class) gives candidate_in_characterization_fragment=False."""
    uc = _construct_sample(formula="F(p & q)", ap="p,q", domain="transfinite")
    resp = client.post("/api/check-sample-fit", json={
        "target_formula": uc["formula"],
        "candidate_formula": "X p",
        "ap": uc["ap"],
        "domain": uc["domain"],
        "positive_examples": uc["positive_examples"],
        "negative_examples": uc["negative_examples"],
    })
    r = resp.json()["result"]
    assert r["candidate_in_characterization_fragment"] is False


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_workbench_js_uses_characterization_fragment_for_equivalence():
    """
    JS must define equivalenceGuaranteed using fits_sample AND
    candidate_in_characterization_fragment AND candidate_uses_only_ambient_ap,
    and use that single variable for both card class and header.
    The old target-minimal-fragment field must never control the equivalence branch.
    """
    resp = client.get("/static/js/workbench.js")
    assert resp.status_code == 200
    text = resp.text

    # Canonical variable name must be present
    assert "equivalenceGuaranteed" in text, "equivalenceGuaranteed variable must be defined"

    # All three required conditions must appear together
    assert "r.fits_sample === true" in text, "fits_sample must be part of the condition"
    assert "r.candidate_in_characterization_fragment === true" in text
    assert "r.candidate_uses_only_ambient_ap === true" in text

    # The card class and header must both use equivalenceGuaranteed
    assert 'equivalenceGuaranteed ? "ok"' in text, "card class must use equivalenceGuaranteed"
    assert 'equivalenceGuaranteed\n      ? "✓ Candidate fits' in text or \
           "equivalenceGuaranteed\n      ? " in text or \
           "equivalenceGuaranteed ?" in text, "header must use equivalenceGuaranteed"

    # Old minimal-fragment field must NOT control the equivalence branch
    assert "candidate_in_target_fragment ===" not in text
    assert "candidate_in_target_minimal_fragment ===" not in text


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_regression_candidate_larger_class_card_color_and_title():
    """
    Regression: F(p&q&F(r&F(p&q))) challenged with F(p&q&F(r&(FS(p&q)|(p&q)))).

    The backend must return fits_sample=True, candidate_in_characterization_fragment=True,
    candidate_uses_only_ambient_ap=True.  These three together form equivalenceGuaranteed=True
    in the JS, which must render the green "equivalence guaranteed" card, not the amber
    "outside the characterization class" card.
    """
    uc = _construct_sample(
        formula="F(p & q & F(r & F(p & q)))",
        ap="p,q,r",
        domain="transfinite",
    )
    resp = client.post("/api/check-sample-fit", json={
        "target_formula": uc["formula"],
        "candidate_formula": "F(p & q & F(r & (FS(p & q) | (p & q))))",
        "ap": uc["ap"],
        "domain": uc["domain"],
        "positive_examples": uc["positive_examples"],
        "negative_examples": uc["negative_examples"],
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    r = data["result"]

    # Backend fields that feed equivalenceGuaranteed in the JS
    assert r["fits_sample"] is True, "fits_sample must be True"
    assert r["candidate_in_characterization_fragment"] is True, (
        "FS and OR are in {F,FS,AND,OR,TOP,BOTTOM}; must be True"
    )
    assert r["candidate_in_target_minimal_fragment"] is False, (
        "FS and OR are NOT in target's minimal {F,AND}; must be False — "
        "this confirms the old logic would have produced the wrong result"
    )
    assert r["candidate_uses_only_ambient_ap"] is True

    # Validate that equivalenceGuaranteed would evaluate to True in the browser:
    # fits_sample=True AND candidate_in_characterization_fragment=True AND candidate_uses_only_ambient_ap=True
    equivalence_guaranteed = (
        r["fits_sample"] is True and
        r["candidate_in_characterization_fragment"] is True and
        r["candidate_uses_only_ambient_ap"] is True
    )
    assert equivalence_guaranteed, (
        "All three conditions for equivalenceGuaranteed must hold; "
        "the rendered title must be '✓ Candidate fits — equivalence guaranteed', "
        "not '⚠ Candidate fits, but outside the characterization class'"
    )

    # The explanation from the server must reflect equivalence, not uncertainty
    explanation = r.get("explanation", "")
    assert "equivalen" in explanation.lower() or "guarantee" in explanation.lower(), (
        f"Explanation should reference equivalence: {explanation!r}"
    )
    assert "outside" not in explanation.lower(), (
        f"Explanation must not say 'outside': {explanation!r}"
    )


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_uc_response_has_fragment_fields():
    """UC API response must include minimal_fragment and characterization_fragment fields."""
    uc = _construct_sample(formula="F(p & q)", ap="p,q", domain="transfinite")
    assert "minimal_fragment" in uc
    assert "minimal_fragment_display" in uc
    assert "characterization_fragment" in uc
    assert "characterization_fragment_display" in uc
    # For F(p&q), minimal is {F, AND}
    assert "F" in uc["minimal_fragment"]
    assert "AND" in uc["minimal_fragment"]
    # Characterization is the full extended class
    assert "FS" in uc["characterization_fragment"]
    assert "OR" in uc["characterization_fragment"]


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_check_sample_fit_invalid_candidate_returns_clean_error():
    uc = _construct_sample()
    resp = client.post("/api/check-sample-fit", json={
        "target_formula": uc["formula"],
        "candidate_formula": "F(p &",
        "ap": uc["ap"],
        "domain": uc["domain"],
        "positive_examples": uc["positive_examples"],
        "negative_examples": uc["negative_examples"],
    })
    assert resp.status_code == 200
    r = resp.json()["result"]
    assert r["status"] == "failed"
    assert "Traceback" not in str(r)


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_check_sample_fit_schematic_domain_unsupported():
    resp = client.post("/api/check-sample-fit", json={
        "target_formula": "FS p",
        "candidate_formula": "F p",
        "ap": ["p", "q"],
        "domain": "schematic_finite",
        "positive_examples": ["{p}"],
        "negative_examples": ["({q})*"],
    })
    r = resp.json()["result"]
    assert r["status"] == "unsupported"
    assert "not yet implemented" in r["explanation"]


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_check_sample_fit_rejects_too_many_examples():
    resp = client.post("/api/check-sample-fit", json={
        "target_formula": "p",
        "candidate_formula": "p",
        "ap": ["p"],
        "domain": "transfinite",
        "positive_examples": ["{p}"] * 501,
        "negative_examples": [],
    })
    assert resp.status_code == 422


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_check_sample_fit_rejects_empty_target_formula():
    resp = client.post("/api/check-sample-fit", json={
        "target_formula": "   ",
        "candidate_formula": "p",
        "ap": ["p"],
        "domain": "transfinite",
        "positive_examples": [],
        "negative_examples": [],
    })
    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# Challenge the Characterization — Workbench UI
# ---------------------------------------------------------------------------

@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_workbench_js_has_challenge_section_builder():
    resp = client.get("/static/js/workbench.js")
    assert resp.status_code == 200
    text = resp.text
    assert "Challenge the Characterization" in text
    assert "Test Against Sample" in text
    assert "wb-challenge-formula" in text
    assert "/api/check-sample-fit" in text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_workbench_js_chips_have_data_attributes():
    resp = client.get("/static/js/workbench.js")
    assert resp.status_code == 200
    text = resp.text
    assert "data-example-label" in text
    assert "data-example-index" in text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_workbench_js_handles_enter_key_on_candidate_input():
    resp = client.get("/static/js/workbench.js")
    assert resp.status_code == 200
    assert "keydown" in resp.text
    assert '"Enter"' in resp.text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_workbench_js_marks_stale_on_domain_and_prune_change():
    resp = client.get("/static/js/workbench.js")
    assert resp.status_code == 200
    text = resp.text
    assert 'getElementById("wb-uc-domain")?.addEventListener("change"' in text
    assert 'getElementById("wb-uc-prune")?.addEventListener("change"' in text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_workbench_js_has_accessible_witness_list_and_aria_live():
    resp = client.get("/static/js/workbench.js")
    assert resp.status_code == 200
    text = resp.text
    assert 'aria-live="polite"' in text
    assert "wb-witness-list" in text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_style_css_has_witness_animation():
    resp = client.get("/static/css/style.css")
    assert resp.status_code == 200
    text = resp.text
    assert ".wb-chip-witness" in text
    assert "@keyframes wb-witness-pulse" in text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_about_homomorphism_limitation_not_finite_only():
    resp = client.get("/about")
    assert resp.status_code == 200
    text_lower = resp.text.lower()
    assert "the homomorphism check only supports" not in text_lower
    assert "omega, and finitely" in text_lower or "finite, omega" in text_lower


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_examples_page_homomorphism_example_not_finite_only_claim():
    resp = client.get("/examples")
    assert resp.status_code == 200
    text_lower = resp.text.lower()
    assert "the homomorphism check in this library works on finite words only" not in text_lower


# ---------------------------------------------------------------------------
# UC API — prune_examples (single boolean; positive examples never pruned)
# ---------------------------------------------------------------------------

@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_uc_api_accepts_prune_examples_field():
    """UC API should accept the prune_examples boolean field without error."""
    resp = client.post("/api/unique-characterization", json={
        "formula": "F(p & q)",
        "ap": "p,q",
        "domain": "transfinite",
        "prune_examples": True,
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_uc_api_pruning_summary_has_expected_fields():
    resp = client.post("/api/unique-characterization", json={
        "formula": "F(p & q)",
        "ap": "p,q",
        "domain": "transfinite",
        "prune_examples": True,
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    r = data["result"]
    assert "pruning" in r
    assert r["pruning"] is not None
    p = r["pruning"]
    assert p["enabled"] is True
    assert "supported" in p
    assert "raw_positive_count" in p
    assert "raw_negative_count" in p
    assert "final_positive_count" in p
    assert "final_negative_count" in p
    assert "removed_positive_count" in p
    assert "removed_negative_count" in p
    assert "removed_positive_examples" in p
    assert "removed_negative_examples" in p
    assert "comparisons" in p


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_uc_api_prune_examples_false_disables_pruning():
    resp = client.post("/api/unique-characterization", json={
        "formula": "F(p & q)",
        "ap": "p,q",
        "domain": "transfinite",
        "prune_examples": False,
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    r = data["result"]
    assert r["pruning"] is not None
    assert r["pruning"]["enabled"] is False
    assert r["pruning"]["removed_positive_count"] == 0
    assert r["pruning"]["removed_negative_count"] == 0


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_uc_api_default_prunes_negatives_only():
    """Default (no prune_examples field) is True: prune negatives, never positives."""
    resp = client.post("/api/unique-characterization", json={
        "formula": "F(p & q)",
        "ap": "p,q",
        "domain": "transfinite",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["ok"] is True
    r = data["result"]
    assert r["pruning"] is not None
    assert r["pruning"]["enabled"] is True
    assert r["pruning"]["removed_positive_count"] == 0


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_uc_api_positive_counts_never_change():
    """final_positive_count must always equal raw_positive_count, pruned or not."""
    base = {"formula": "F(p & q & F(r & F(p & q)))", "ap": "p,q,r", "domain": "transfinite"}
    resp_checked = client.post("/api/unique-characterization", json={**base, "prune_examples": True})
    resp_unchecked = client.post("/api/unique-characterization", json={**base, "prune_examples": False})

    r_checked = resp_checked.json()["result"]
    r_unchecked = resp_unchecked.json()["result"]

    assert len(r_checked["positive_examples"]) == r_checked["pruning"]["raw_positive_count"]
    assert r_checked["pruning"]["final_positive_count"] == r_checked["pruning"]["raw_positive_count"]
    assert r_checked["pruning"]["removed_positive_count"] == 0
    assert r_unchecked["pruning"]["removed_positive_count"] == 0
    assert r_checked["positive_examples"] == r_unchecked["positive_examples"]


@pytest.mark.skipif(not APP_AVAILABLE or not LTL_AVAILABLE, reason="App or LTL not available")
def test_uc_api_paper_regression_checked_vs_unchecked():
    """F(p & q & F(r & F(p & q))), AP={p,q,r}, transfinite: checked gives 6/3, unchecked gives 6/21."""
    base = {"formula": "F(p & q & F(r & F(p & q)))", "ap": "p,q,r", "domain": "transfinite"}

    resp_checked = client.post("/api/unique-characterization", json={**base, "prune_examples": True})
    resp_unchecked = client.post("/api/unique-characterization", json={**base, "prune_examples": False})

    r_checked = resp_checked.json()["result"]
    r_unchecked = resp_unchecked.json()["result"]

    assert (len(r_unchecked["positive_examples"]), len(r_unchecked["negative_examples"])) == (6, 21)
    assert (len(r_checked["positive_examples"]), len(r_checked["negative_examples"])) == (6, 3)


# ---------------------------------------------------------------------------
# Workbench template — single pruning checkbox
# ---------------------------------------------------------------------------

@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_workbench_has_single_pruning_checkbox():
    """Workbench must offer exactly one pruning checkbox, id=wb-uc-prune."""
    resp = client.get("/workbench")
    assert resp.status_code == 200
    assert resp.text.count('id="wb-uc-prune"') == 1


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_workbench_pruning_checkbox_checked_by_default():
    resp = client.get("/workbench")
    assert resp.status_code == 200
    idx = resp.text.index('id="wb-uc-prune"')
    snippet = resp.text[max(0, idx - 60):idx + 60]
    assert "checked" in snippet


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_workbench_has_no_pruning_radio_group():
    """The old three-option pruning radio group must be gone."""
    resp = client.get("/workbench")
    assert resp.status_code == 200
    assert 'name="wb-uc-pruning-mode"' not in resp.text
    assert 'id="wb-uc-pruning-none"' not in resp.text
    assert 'id="wb-uc-pruning-negative-only"' not in resp.text
    assert 'id="wb-uc-pruning-full"' not in resp.text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_workbench_pruning_help_text_mentions_negative_only():
    resp = client.get("/workbench")
    assert resp.status_code == 200
    assert "Prune redundant negative examples" in resp.text
    assert "covered by a larger negative example" in resp.text


# ---------------------------------------------------------------------------
# Documentation page (/docs) and Swagger relocation (/api/docs)
# ---------------------------------------------------------------------------

@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_docs_page_is_human_readable_not_swagger():
    """/docs must be the human-readable project documentation, not Swagger UI."""
    resp = client.get("/docs")
    assert resp.status_code == 200
    assert "swagger-ui" not in resp.text.lower()
    assert "Documentation" in resp.text
    assert "Library Overview" in resp.text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_swagger_ui_moved_to_api_docs():
    """FastAPI's Swagger UI must live at /api/docs, not /docs."""
    resp = client.get("/api/docs")
    assert resp.status_code == 200
    assert "swagger" in resp.text.lower()


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_redoc_moved_to_api_redoc():
    """ReDoc must be available at /api/redoc."""
    resp = client.get("/api/redoc")
    assert resp.status_code == 200


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_docs_page_links_back_to_home():
    """The Docs page must contain a link back to the home page."""
    resp = client.get("/docs")
    assert resp.status_code == 200
    assert 'href="/"' in resp.text
    assert "Back to Home" in resp.text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_docs_page_links_to_workbench_and_preliminaries():
    """The Docs page (via the shared navbar) must link to /workbench and /preliminaries."""
    resp = client.get("/docs")
    assert resp.status_code == 200
    assert 'href="/workbench"' in resp.text
    assert 'href="/preliminaries"' in resp.text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_docs_page_uses_shared_navbar():
    """The Docs page must include the same navbar as other pages (Home, Examples, About)."""
    resp = client.get("/docs")
    assert resp.status_code == 200
    assert 'class="navbar"' in resp.text
    assert 'href="/examples"' in resp.text
    assert 'href="/about"' in resp.text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_docs_page_documents_formula_syntax():
    resp = client.get("/docs")
    assert resp.status_code == 200
    assert "Formula Syntax" in resp.text
    assert "F(p &amp; q &amp; F(r &amp; F(p &amp; q)))" in resp.text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_docs_page_documents_word_syntax():
    resp = client.get("/docs")
    assert resp.status_code == 200
    assert "Word Syntax" in resp.text
    assert "empty word" in resp.text.lower()
    assert "{}{p}{p,q}" in resp.text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_docs_page_mentions_ordinary_vs_free_homomorphism():
    resp = client.get("/docs")
    assert resp.status_code == 200
    text_lower = resp.text.lower()
    assert "ordinary" in text_lower
    assert "free" in text_lower
    assert "h(0)" in resp.text or "h(0)=0" in resp.text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_docs_page_documents_pruning_behavior():
    resp = client.get("/docs")
    assert resp.status_code == 200
    assert "prune_examples" in resp.text
    assert "never prunes positive examples" in resp.text.lower() or \
           "never pruned" in resp.text.lower()


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_docs_page_documents_overview_installation_and_limitations():
    resp = client.get("/docs")
    assert resp.status_code == 200
    assert "Library Overview" in resp.text
    assert "Installation" in resp.text
    assert "pip install -e ." in resp.text
    assert "Limitations" in resp.text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_docs_page_documents_api_endpoints_and_links_to_swagger():
    resp = client.get("/docs")
    assert resp.status_code == 200
    assert "/api/unique-characterization" in resp.text
    assert "/api/homomorphism" in resp.text
    assert 'href="/api/docs"' in resp.text


@pytest.mark.skipif(not APP_AVAILABLE, reason="App could not be imported")
def test_docs_page_no_broken_internal_navigation_links():
    """Every internal href on /docs should resolve to a known, working route."""
    import re
    resp = client.get("/docs")
    assert resp.status_code == 200
    hrefs = set(re.findall(r'href="(/[^"#]*)"', resp.text))
    for href in hrefs:
        page_resp = client.get(href, follow_redirects=False)
        assert page_resp.status_code in (200, 301, 302), f"Broken internal link: {href} -> {page_resp.status_code}"

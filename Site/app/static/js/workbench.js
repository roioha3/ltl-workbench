/* ============================================================
   LTL Library — Formula Workbench
   ============================================================ */

// ── State ──────────────────────────────────────────────────────────────────
const workbenchState = {
  formulaText:        "",
  apText:             "",
  canonicalFormula:   null,
  atomicPropositions: [],
  fragmentOperators:  [],
  valid:              false,
  analysis:           null,
  // Snapshot of the most recently *constructed* characterization sample,
  // exactly as displayed (chips + the domain/pruning setting that produced
  // them). Null whenever no fresh sample is on screen.
  characterization:   null,
};

// ── DOM refs ──────────────────────────────────────────────────────────────
const formulaInput  = document.getElementById("wb-formula");
const apInput       = document.getElementById("wb-ap");
const formulaPanel  = document.getElementById("wb-formula-panel");
const formulaErr    = document.getElementById("wb-formula-error");
const formulaErrMsg = document.getElementById("wb-formula-error-msg");
const analyzingEl   = document.getElementById("wb-analyzing");
const apHintEl      = document.getElementById("wb-ap-hint");
const emptyStateEl  = document.getElementById("wb-empty-state");

const satBtn = document.getElementById("wb-sat-btn");
const ucBtn  = document.getElementById("wb-uc-btn");
const homBtn = document.getElementById("wb-hom-btn");

// ── Debounced dynamic analysis ─────────────────────────────────────────────
let formulaTimer = null;
let formulaRequestVersion = 0;

function scheduleAnalysis() {
  clearTimeout(formulaTimer);
  formulaTimer = setTimeout(analyzeCurrentFormula, 400);
}

formulaInput?.addEventListener("input", scheduleAnalysis);
apInput?.addEventListener("input", scheduleAnalysis);

async function analyzeCurrentFormula() {
  const version = ++formulaRequestVersion;
  const text   = formulaInput?.value?.trim() || "";
  const apText = apInput?.value?.trim() || "";

  if (!text) {
    resetToEmpty();
    return;
  }

  showEl(analyzingEl);
  hideEl(emptyStateEl);
  hideEl(formulaPanel);
  hideEl(formulaErr);
  enableFormulaSections(false);

  try {
    const data = await postJSON("/api/analyze-formula", { formula: text, ap: apText });
    if (version !== formulaRequestVersion) return;

    hideEl(analyzingEl);

    if (data.ok) {
      workbenchState.formulaText        = text;
      workbenchState.apText             = apText;
      workbenchState.canonicalFormula   = data.result.formula;
      workbenchState.atomicPropositions = data.result.atomic_propositions;
      workbenchState.fragmentOperators  = data.result.fragment_operators;
      workbenchState.valid              = true;
      workbenchState.analysis           = data.result;

      updateFormulaPanel(data.result);
      showEl(formulaPanel);
      hideEl(formulaErr);
      enableFormulaSections(true);
      markSamplesStale();
    } else {
      workbenchState.valid    = false;
      workbenchState.analysis = null;
      hideEl(formulaPanel);
      showEl(formulaErr);
      if (formulaErrMsg) formulaErrMsg.textContent = data.error || "Unknown parse error";
      enableFormulaSections(false);
    }
  } catch (e) {
    if (version !== formulaRequestVersion) return;
    hideEl(analyzingEl);
    workbenchState.valid = false;
    showEl(formulaErr);
    if (formulaErrMsg) formulaErrMsg.textContent = "Network error: " + e.message;
    enableFormulaSections(false);
  }
}

function resetToEmpty() {
  workbenchState.valid          = false;
  workbenchState.analysis       = null;
  workbenchState.canonicalFormula = null;
  hideEl(formulaPanel);
  hideEl(formulaErr);
  hideEl(analyzingEl);
  showEl(emptyStateEl);
  enableFormulaSections(false);
  if (apHintEl) { apHintEl.textContent = ""; apHintEl.classList.add("hidden"); }
}

function updateFormulaPanel(result) {
  setInner("wb-panel-formula",
    `<code class="wb-formula-display">${escHtml(result.formula)}</code>`);

  const src    = result.ap_source === "provided" ? "provided" : "inferred";
  const srcCls = src === "provided" ? "wb-src-provided" : "wb-src-inferred";
  const apList = result.atomic_propositions || [];
  const apStr  = apList.length ? "{" + apList.map(escHtml).join(", ") + "}" : "∅";
  setInner("wb-panel-aps",
    `${apStr}&nbsp;<span class="wb-src-badge ${srcCls}">${src}</span>`);

  setInner("wb-panel-frag", escHtml(result.fragment_display || "{}"));

  updateDomainCards(result.domains);

  if (apHintEl) {
    if (result.small_ap_hint) {
      apHintEl.textContent = result.small_ap_hint;
      apHintEl.classList.remove("hidden");
    } else {
      apHintEl.textContent = "";
      apHintEl.classList.add("hidden");
    }
  }
}

const _domainMessage = {
  finite: {
    admits:         "The paper proves every formula in this fragment has a finite unique characterization.",
    does_not_admit: "The paper proves this fragment does not admit finite characterizations as a class.",
    unknown:        "No theorem in the current collection classifies this fragment over finite words.",
  },
  omega: {
    admits:         "The paper proves this fragment admits characterizations using omega-word examples.",
    does_not_admit: "The paper gives a negative result for this fragment over omega words.",
    unknown:        "No theorem in the current collection classifies this fragment over omega words.",
  },
  transfinite: {
    admits:         "This fragment is supported by the monotone transfinite characterization theorem.",
    does_not_admit: "The paper proves this fragment does not admit transfinite characterizations as a class.",
    unknown:        "No theorem in the current collection classifies this exact fragment over transfinite words.",
  },
};

function updateDomainCards(domains) {
  for (const key of ["finite", "omega", "transfinite"]) {
    const cardEl = document.getElementById(`wb-domain-${key}`);
    if (!cardEl) continue;
    const d     = (domains || {})[key] || { theorem_status: "unknown", status_display: "—" };
    const tstat = d.theorem_status || "unknown";
    cardEl.className = `wb-domain-card wb-domain-${tstat}`;
    const statusEl = cardEl.querySelector(".wb-domain-status");
    const reasonEl = cardEl.querySelector(".wb-domain-reason");
    if (statusEl) statusEl.textContent = d.status_display || tstat.toUpperCase();
    if (reasonEl) reasonEl.textContent = (_domainMessage[key] || {})[tstat] || "";
  }
}

function enableFormulaSections(on) {
  [satBtn, ucBtn].forEach(b => { if (b) b.disabled = !on; });
}

function markSamplesStale() {
  markUcResultStale();
  const satResultEl = document.getElementById("wb-sat-result");
  if (satResultEl) satResultEl.innerHTML = "";
}

// Invalidate any displayed characterization sample (and, with it, the
// Challenge the Characterization section nested inside it). Called when
// the target formula, AP, domain, or pruning setting changes after a
// sample was constructed — a candidate must never be tested against
// examples that no longer match what is on screen.
function markUcResultStale() {
  const ucResultEl = document.getElementById("wb-uc-result");
  workbenchState.characterization = null;
  if (ucResultEl?.innerHTML?.trim()) {
    ucResultEl.innerHTML = "";
    const staleEl = document.getElementById("wb-uc-stale");
    if (staleEl) staleEl.classList.remove("hidden");
  }
}

document.getElementById("wb-uc-domain")?.addEventListener("change", markUcResultStale);
document.getElementById("wb-uc-prune")?.addEventListener("change", markUcResultStale);

// ---- Satisfaction ----
satBtn?.addEventListener("click", checkSatisfaction);

async function checkSatisfaction() {
  if (!workbenchState.valid) return;
  const word = val("wb-sat-word");
  if (!word) { hint("wb-sat-word"); return; }

  showLoading("wb-sat-result");
  try {
    const data = await postJSON("/api/satisfaction", {
      formula: workbenchState.formulaText,
      word,
    });
    renderSatisfaction("wb-sat-result", data);
  } catch (e) {
    renderNetErr("wb-sat-result", e.message);
  }
}

function renderSatisfaction(id, data) {
  if (!data.ok) { setInner(id, errCard(data.error, data.warnings)); return; }
  const r   = data.result;
  const sat = r.satisfies;
  setInner(id, `
    <div class="wb-card wb-card-${sat ? "ok" : "no"}">
      <div class="wb-card-header">${sat ? "✓ Satisfied" : "✗ Not satisfied"}</div>
      <div class="wb-card-body">
        ${kv("Formula", mono(r.formula))}
        ${kv("Word", mono(r.word))}
        ${kv("Word type", escHtml(r.word_type))}
        ${verdict(sat)}
        ${warnHtml(data.warnings)}
        ${rawJson(data)}
      </div>
    </div>`);
}

// ---- Unique Characterization ----
ucBtn?.addEventListener("click", constructUC);

async function constructUC() {
  if (!workbenchState.valid) return;
  const domain = document.getElementById("wb-uc-domain")?.value || "transfinite";
  const pruneExamples = document.getElementById("wb-uc-prune")?.checked ?? true;

  const staleEl = document.getElementById("wb-uc-stale");
  if (staleEl) staleEl.classList.add("hidden");

  showLoading("wb-uc-result");
  try {
    const data = await postJSON("/api/unique-characterization", {
      formula: workbenchState.formulaText,
      ap:      workbenchState.apText,
      domain,
      prune_examples: pruneExamples,
    });
    renderUC("wb-uc-result", data);
  } catch (e) {
    renderNetErr("wb-uc-result", e.message);
  }
}

function renderUC(id, data) {
  if (!data.ok) { setInner(id, errCard(data.error, data.warnings)); return; }
  const r     = data.result;
  const tstat = r.theorem_status || "";
  const cstat = r.construction_status || "";

  const cardClass =
    tstat === "admits" && cstat === "constructed" ? "ok"  :
    tstat === "does_not_admit"                    ? "no"  :
    "warn";

  const tLabel = {
    admits:         "ADMITS",
    does_not_admit: "DOES NOT ADMIT",
    unknown:        "UNKNOWN",
  }[tstat] || tstat.toUpperCase();

  const cLabel = {
    constructed:     "CONSTRUCTED",
    not_implemented: "NOT IMPLEMENTED",
    unsupported:     "UNSUPPORTED",
    failed:          "FAILED",
  }[cstat] || cstat.toUpperCase();

  const summaryHtml = `
    <div class="wb-uc-section">
      <div class="wb-uc-section-title">Result summary</div>
      <div class="wb-status-badges">
        <span class="wb-badge wb-badge-theorem wb-badge-${tstat}">Theorem: ${escHtml(tLabel)}</span>
        <span class="wb-badge wb-badge-construction wb-badge-cstat-${cstat}">Construction: ${escHtml(cLabel)}</span>
      </div>
    </div>`;

  const smallApHint = r.small_ap_hint
    ? `<div class="wb-note wb-note-amber wb-hint-ap">${escHtml(r.small_ap_hint)}</div>`
    : "";

  const whatMeansHtml = `
    <div class="wb-uc-section">
      <div class="wb-uc-section-title">What this means</div>
      <p class="wb-uc-prose">${escHtml(r.what_this_means || "")}</p>
      ${smallApHint}
    </div>`;

  const posSection = r.positive_examples?.length
    ? `<div class="wb-examples-block">
         <div class="wb-examples-heading wb-heading-pos">Positive examples (satisfy the formula)</div>
         <div class="wb-chips">${r.positive_examples.map((e, i) =>
           `<span class="wb-chip wb-chip-pos" data-example-label="positive" data-example-index="${i}"><code>${escHtml(e)}</code></span>`
         ).join("")}</div>
       </div>`
    : "";

  const negSection = r.negative_examples?.length
    ? `<div class="wb-examples-block">
         <div class="wb-examples-heading wb-heading-neg">Negative examples (do not satisfy the formula)</div>
         <div class="wb-chips">${r.negative_examples.map((e, i) =>
           `<span class="wb-chip wb-chip-neg" data-example-label="negative" data-example-index="${i}"><code>${escHtml(e)}</code></span>`
         ).join("")}</div>
       </div>`
    : "";

  const pruningSummaryHtml = renderPruningSummary(r.pruning);

  const sampleConstructed = cstat === "constructed";
  const challengeHtml = sampleConstructed ? challengeSectionHtml() : "";

  const fragmentInfoHtml = (sampleConstructed && r.characterization_fragment?.length)
    ? `<div class="wb-uc-section">
         <div class="wb-uc-section-title">Fragment information</div>
         <div class="wb-kv">
           <span class="wb-kv-label">Formula's smallest fragment</span>
           <span class="wb-kv-value"><code>${escHtml(r.minimal_fragment_display || "{}")}</code></span>
         </div>
         <div class="wb-kv">
           <span class="wb-kv-label">Characterization class</span>
           <span class="wb-kv-value"><code>${escHtml(r.characterization_fragment_display || "{}")}</code></span>
         </div>
         <p class="wb-uc-prose wb-fragment-hint">
           The smallest fragment lists the operators that occur in the formula.
           The characterization class is the larger formula class relative to
           which the constructed sample uniquely identifies the target formula.
           A candidate formula is equivalent to the target when it fits the
           sample, belongs to the characterization class, and uses only the
           selected atomic propositions.
         </p>
       </div>`
    : "";

  const constructionHtml = `
    <div class="wb-uc-section">
      <div class="wb-uc-section-title">Construction details</div>
      <p class="wb-uc-prose">${escHtml(r.construction_details || "")}</p>
      ${pruningSummaryHtml}
      ${posSection}
      ${negSection}
    </div>
    ${fragmentInfoHtml}
    ${challengeHtml}`;

  const techHtml = `
    <details class="wb-uc-tech">
      <summary>Technical details</summary>
      <div class="wb-uc-tech-body">
        ${kv("Formula", mono(r.formula))}
        ${kv("Domain",  escHtml(r.domain))}
        ${kv("AP",      tagListHtml(r.ap || []))}
        ${r.theorem_reason ? kv("Theorem basis", escHtml(r.theorem_reason)) : ""}
        ${r.construction_reason ? kv("Construction note", escHtml(r.construction_reason)) : ""}
        ${warnHtml(data.warnings)}
        ${rawJson(data)}
      </div>
    </details>`;

  setInner(id, `
    <div class="wb-card wb-card-${cardClass}">
      <div class="wb-card-header">${escHtml(r.theorem_status_display || r.status_display)}</div>
      <div class="wb-card-body">
        ${summaryHtml}
        ${whatMeansHtml}
        ${constructionHtml}
        ${techHtml}
      </div>
    </div>`);

  if (sampleConstructed) {
    workbenchState.characterization = {
      targetFormula:               r.formula,
      ap:                          r.ap || [],
      domain:                      r.domain,
      pruneExamples:               document.getElementById("wb-uc-prune")?.checked ?? true,
      positiveExamples:            r.positive_examples || [],
      negativeExamples:            r.negative_examples || [],
      minimalFragment:             r.minimal_fragment || [],
      minimalFragmentDisplay:      r.minimal_fragment_display || "",
      characterizationFragment:    r.characterization_fragment || [],
      characterizationFragmentDisplay: r.characterization_fragment_display || "",
    };
    wireChallengeSection();
  } else {
    workbenchState.characterization = null;
  }
}

// ---- Challenge the Characterization ----

function challengeSectionHtml() {
  return `
    <div class="wb-uc-section wb-challenge-section">
      <div class="wb-uc-section-title">Challenge the Characterization</div>
      <p class="wb-uc-prose">
        Enter another formula and test it against the constructed sample.
        If the formula does not fit the sample, the examples that distinguish it
        from the target formula will be highlighted.
      </p>
      <div class="form-group">
        <label for="wb-challenge-formula">Candidate formula</label>
        <input type="text" id="wb-challenge-formula" class="form-control"
               placeholder="F p" autocomplete="off" spellcheck="false" />
      </div>
      <button id="wb-challenge-btn" class="btn btn-primary">Test Against Sample</button>
      <div id="wb-challenge-result" class="wb-result-area" aria-live="polite"></div>
    </div>`;
}

function wireChallengeSection() {
  const btn = document.getElementById("wb-challenge-btn");
  const input = document.getElementById("wb-challenge-formula");
  btn?.addEventListener("click", testCandidateAgainstSample);
  input?.addEventListener("keydown", (ev) => {
    if (ev.key === "Enter") {
      ev.preventDefault();
      testCandidateAgainstSample();
    }
  });
}

async function testCandidateAgainstSample() {
  const c = workbenchState.characterization;
  if (!c) return;

  const inputEl = document.getElementById("wb-challenge-formula");
  inputEl?.classList.remove("wb-input-error");
  const candidate = inputEl?.value?.trim() || "";
  if (!candidate) { hint("wb-challenge-formula"); return; }

  showLoading("wb-challenge-result");
  try {
    const data = await postJSON("/api/check-sample-fit", {
      target_formula:     c.targetFormula,
      candidate_formula:  candidate,
      ap:                 c.ap,
      domain:             c.domain,
      positive_examples:  c.positiveExamples,
      negative_examples:  c.negativeExamples,
    });
    renderChallengeResult(data);
  } catch (e) {
    renderNetErr("wb-challenge-result", e.message);
  }
}

function renderChallengeResult(data) {
  if (!data.ok) {
    setInner("wb-challenge-result", errCard(data.error, data.warnings));
    return;
  }
  const r = data.result;

  // Remove any previous witness highlighting first, then re-flag (forces
  // the animation to restart even when the same chip distinguishes again).
  flashWitnessChips(r.positive_violations || [], r.negative_violations || []);

  let cardClass = "warn";
  let header = "";
  let bodyHtml = "";

  if (r.status === "does_not_fit") {
    cardClass = "no";
    header = "✗ Candidate does not fit the sample";
    const distinguishPos = (r.positive_results || []).filter(x => !x.fits_label);
    const distinguishNeg = (r.negative_results || []).filter(x => !x.fits_label);
    bodyHtml = `
      <p class="wb-uc-prose">${escHtml(r.explanation || "")}</p>
      ${distinguishPos.length ? `
        <div class="wb-examples-block">
          <div class="wb-examples-heading wb-heading-pos">Distinguishing positive examples</div>
          <ul class="wb-witness-list">${distinguishPos.map(x =>
            `<li><code>${escHtml(x.example)}</code> — ${escHtml(x.reason)}</li>`
          ).join("")}</ul>
        </div>` : ""}
      ${distinguishNeg.length ? `
        <div class="wb-examples-block">
          <div class="wb-examples-heading wb-heading-neg">Distinguishing negative examples</div>
          <ul class="wb-witness-list">${distinguishNeg.map(x =>
            `<li><code>${escHtml(x.example)}</code> — ${escHtml(x.reason)}</li>`
          ).join("")}</ul>
        </div>` : ""}
      <p class="wb-uc-prose">
        A highlighted positive example does not satisfy the candidate formula.
        A highlighted negative example satisfies the candidate formula, even though
        it is labeled negative.
      </p>`;
  } else if (r.status === "fits") {
    const equivalenceGuaranteed =
      r.fits_sample === true &&
      r.candidate_in_characterization_fragment === true &&
      r.candidate_uses_only_ambient_ap === true;
    cardClass = equivalenceGuaranteed ? "ok" : "warn";
    header = equivalenceGuaranteed
      ? "✓ Candidate fits — equivalence guaranteed"
      : "⚠ Candidate fits, but outside the characterization class";
    bodyHtml = `<p class="wb-uc-prose">${escHtml(r.explanation || "")}</p>`;
  } else if (r.status === "unsupported") {
    cardClass = "warn";
    header = "⚠ Not supported";
    bodyHtml = `<p class="wb-uc-prose">${escHtml(r.explanation || r.reason || "")}</p>`;
  } else {
    cardClass = "no";
    header = "✗ Could not test candidate";
    bodyHtml = `<p class="wb-uc-prose">${escHtml(r.explanation || r.reason || "")}</p>`;
    document.getElementById("wb-challenge-formula")?.classList.add("wb-input-error");
  }

  setInner("wb-challenge-result", `
    <div class="wb-card wb-card-${cardClass}">
      <div class="wb-card-header">${escHtml(header)}</div>
      <div class="wb-card-body">
        ${kv("Candidate", mono(r.candidate_formula || ""))}
        ${bodyHtml}
        ${warnHtml(data.warnings)}
        ${rawJson(data)}
      </div>
    </div>`);
}

function flashWitnessChips(positiveIndices, negativeIndices) {
  const container = document.getElementById("wb-uc-result");
  if (!container) return;

  // Remove any previous witness animation before applying new ones, and
  // force a reflow so the animation restarts even if the same chip is
  // flagged again.
  container.querySelectorAll(".wb-chip-witness").forEach(el => el.classList.remove("wb-chip-witness"));
  void container.offsetWidth;

  const matched = [];
  positiveIndices.forEach(i => {
    const el = container.querySelector(`[data-example-label="positive"][data-example-index="${i}"]`);
    if (el) { el.classList.add("wb-chip-witness"); matched.push(el); }
  });
  negativeIndices.forEach(i => {
    const el = container.querySelector(`[data-example-label="negative"][data-example-index="${i}"]`);
    if (el) { el.classList.add("wb-chip-witness"); matched.push(el); }
  });

  if (matched.length) {
    const rect = matched[0].getBoundingClientRect();
    const inView = rect.top >= 0 && rect.bottom <= window.innerHeight;
    if (!inView) matched[0].scrollIntoView({ behavior: "smooth", block: "center" });
  }
}

function renderPruningSummary(pruning) {
  if (!pruning) return "";
  if (!pruning.enabled) {
    return `<div class="wb-uc-section">
      <div class="wb-uc-section-title">Pruning</div>
      <p class="wb-uc-prose">Pruning is disabled. The raw construction is displayed.</p>
    </div>`;
  }
  if (!pruning.supported) {
    return `<div class="wb-uc-section">
      <div class="wb-uc-section-title">Pruning</div>
      <p class="wb-uc-prose">Pruning could not be applied. Raw construction shown.</p>
    </div>`;
  }
  const removedNegHtml = (pruning.removed_negative_examples || []).length
    ? `<details class="wb-uc-removed-details">
         <summary>Show removed negative examples (${pruning.removed_negative_count})</summary>
         <div class="wb-chips">${(pruning.removed_negative_examples || []).map(e =>
           `<span class="wb-chip wb-chip-removed"><code>${escHtml(e)}</code></span>`
         ).join("")}</div>
       </details>` : "";
  return `<div class="wb-uc-section">
    <div class="wb-uc-section-title">Pruning summary</div>
    <p class="wb-uc-prose">All canonical positive examples are preserved.</p>
    <p class="wb-uc-prose">Redundant negative examples were removed using ordinary homomorphism.</p>
    <p class="wb-uc-prose">Raw construction: <strong>${pruning.raw_positive_count}</strong> positive, <strong>${pruning.raw_negative_count}</strong> negative examples.</p>
    <p class="wb-uc-prose wb-pruning-highlight">After pruning: <strong>${pruning.final_positive_count}</strong> positive, <strong>${pruning.final_negative_count}</strong> negative examples.</p>
    <p class="wb-uc-prose">Removed: ${pruning.removed_positive_count} positive, ${pruning.removed_negative_count} negative examples.</p>
    ${removedNegHtml}
  </div>`;
}

// ---- Homomorphism ----
homBtn?.addEventListener("click", checkHomomorphism);

async function checkHomomorphism() {
  const source = val("wb-hom-source");
  const target = val("wb-hom-target");
  const free   = document.getElementById("wb-hom-free")?.checked || false;
  if (!source || !target) return;

  showLoading("wb-hom-result");
  try {
    const data = await postJSON("/api/homomorphism", { source, target, free });
    renderHomomorphism("wb-hom-result", data);
  } catch (e) {
    renderNetErr("wb-hom-result", e.message);
  }
}

function renderHomomorphism(id, data) {
  if (!data.ok) { setInner(id, errCard(data.error, data.warnings)); return; }
  const r = data.result;
  const status = r.status || (r.homomorphism_exists ? "yes" : r.homomorphism_exists === false ? "no" : "unsupported");
  const cardClass = status === "yes" ? "ok" : status === "unsupported" ? "warn" : "no";
  const header = status === "yes" ? "✓ Homomorphism exists"
               : status === "unsupported" ? "⚠ Not supported for this word type"
               : "✗ No homomorphism";
  setInner(id, `
    <div class="wb-card wb-card-${cardClass}">
      <div class="wb-card-header">${header}</div>
      <div class="wb-card-body">
        ${kv("Source", mono(r.source))}
        ${kv("Target", mono(r.target))}
        ${kv("Type", escHtml(r.hom_type))}
        ${r.source_type ? kv("Source type", escHtml(r.source_type)) : ""}
        ${r.target_type ? kv("Target type", escHtml(r.target_type)) : ""}
        ${r.normalized_source ? kv("Normalized source", mono(r.normalized_source)) : ""}
        ${r.normalized_target ? kv("Normalized target", mono(r.normalized_target)) : ""}
        ${r.reason ? kv("Reason", escHtml(r.reason)) : ""}
        ${status !== "unsupported" ? verdict(r.homomorphism_exists === true) : ""}
        ${warnHtml(data.warnings)}
        ${rawJson(data)}
      </div>
    </div>`);
}

// ============================================================
// Helpers
// ============================================================

async function postJSON(url, body) {
  const resp = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return resp.json();
}

function showLoading(id) {
  setInner(id, `<div class="wb-loading"><div class="spinner"></div><span>Working…</span></div>`);
}

function renderNetErr(id, msg) {
  setInner(id, errCard("Network error: " + msg, []));
}

function errCard(msg, warnings) {
  return `<div class="wb-card wb-card-no">
    <div class="wb-card-header">Error</div>
    <div class="wb-card-body">
      <p class="wb-text-no">${escHtml(msg)}</p>
      ${warnHtml(warnings)}
    </div>
  </div>`;
}

function kv(label, valueHtml) {
  return `<div class="wb-kv">
    <span class="wb-kv-label">${escHtml(label)}</span>
    <span class="wb-kv-value">${valueHtml}</span>
  </div>`;
}

function mono(str) {
  return `<code>${escHtml(str)}</code>`;
}

function verdict(ok) {
  return ok
    ? `<div class="wb-verdict wb-verdict-yes">Satisfied / Exists ✓</div>`
    : `<div class="wb-verdict wb-verdict-no">Not satisfied / Does not exist ✗</div>`;
}

function yesSpan() { return `<span class="wb-text-yes">Yes ✓</span>`; }
function noSpan()  { return `<span class="wb-text-no">No ✗</span>`; }

function tagListHtml(items, color) {
  if (!items || !items.length) return '<span style="color:var(--slate-400)">—</span>';
  const cls = color === "red"
    ? `style="background:var(--red-100);color:var(--red-800)"`
    : "";
  return `<span class="tag-list">${items.map(t =>
    `<span class="tag" ${cls}>${escHtml(t)}</span>`
  ).join("")}</span>`;
}

function boolBadge(val) {
  return val
    ? `<span class="badge badge-true">Yes</span>`
    : `<span class="badge badge-false">No</span>`;
}

function warnHtml(warnings) {
  if (!warnings?.length) return "";
  return `<ul class="warning-list">${warnings.map(w =>
    `<li>${escHtml(w)}</li>`
  ).join("")}</ul>`;
}

function rawJson(data) {
  return `<details class="wb-raw-json">
    <summary>Raw JSON</summary>
    <pre>${escHtml(JSON.stringify(data, null, 2))}</pre>
  </details>`;
}

function setInner(id, html) {
  const el = typeof id === "string" ? document.getElementById(id) : id;
  if (el) el.innerHTML = html;
}

function showEl(el) { el?.classList.remove("hidden"); }
function hideEl(el) { el?.classList.add("hidden"); }

function val(id) {
  return document.getElementById(id)?.value?.trim() || "";
}

function hint(id) {
  const el = document.getElementById(id);
  if (el) {
    el.focus();
    el.classList.add("wb-input-shake");
    setTimeout(() => el.classList.remove("wb-input-shake"), 400);
  }
}

function escHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

// ---- URL param loading (for deep links from Examples page) ----
(function loadFromParams() {
  const params = new URLSearchParams(window.location.search);
  if (!params.has("formula") && !params.has("source") && !params.has("target")) return;

  const formula = params.get("formula") || "";
  if (formula && formulaInput) {
    formulaInput.value = formula;
  }

  const ap = params.get("ap");
  if (ap && apInput) {
    apInput.value = ap;
  }

  if (formula) {
    analyzeCurrentFormula();
  }

  const word = params.get("word");
  if (word) {
    const el = document.getElementById("wb-sat-word");
    if (el) el.value = word;
  }

  const source = params.get("source");
  const target = params.get("target");
  if (source) { const el = document.getElementById("wb-hom-source"); if (el) el.value = source; }
  if (target) { const el = document.getElementById("wb-hom-target"); if (el) el.value = target; }

  const domain = params.get("domain");
  if (domain) { const el = document.getElementById("wb-uc-domain"); if (el) el.value = domain; }
})();

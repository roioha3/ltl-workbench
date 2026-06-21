/* ============================================================
   LTL Library Playground — JavaScript
   ============================================================ */

const TASK_INPUTS = {
  "parse":                 "inputs-parse",
  "satisfaction":          "inputs-satisfaction",
  "homomorphism":          "inputs-homomorphism",
  "fragment":              "inputs-fragment",
  "unique-characterization": "inputs-unique-characterization",
};

const API_ENDPOINTS = {
  "parse":                 "/api/parse-formula",
  "satisfaction":          "/api/satisfaction",
  "homomorphism":          "/api/homomorphism",
  "fragment":              "/api/fragment",
  "unique-characterization": "/api/unique-characterization",
};

// ---- DOM refs ----
const taskSelect    = document.getElementById("task-select");
const runBtn        = document.getElementById("run-btn");
const resultArea    = document.getElementById("result-area");
const resultPlaceholder = document.getElementById("result-placeholder");

// ---- Task switching ----
function showTaskInputs(task) {
  Object.keys(TASK_INPUTS).forEach(t => {
    const el = document.getElementById(TASK_INPUTS[t]);
    if (el) el.classList.toggle("hidden", t !== task);
  });
}

taskSelect?.addEventListener("change", () => showTaskInputs(taskSelect.value));
showTaskInputs(taskSelect?.value || "parse");

// ---- Run button ----
runBtn?.addEventListener("click", runTask);

async function runTask() {
  const task = taskSelect.value;
  const body = buildRequestBody(task);
  if (!body) return;

  showLoading();
  try {
    const resp = await fetch(API_ENDPOINTS[task], {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await resp.json();
    renderResult(task, data);
  } catch (e) {
    renderError("Network error: " + e.message);
  }
}

function buildRequestBody(task) {
  switch (task) {
    case "parse":
      return { formula: val("parse-formula") };

    case "satisfaction":
      return { formula: val("sat-formula"), word: val("sat-word") };

    case "homomorphism":
      return {
        source: val("hom-source"),
        target: val("hom-target"),
        free:   document.getElementById("hom-free")?.checked || false,
      };

    case "fragment": {
      const ops = [...document.querySelectorAll(".frag-op:checked")].map(cb => cb.value);
      return { formula: val("frag-formula"), operators: ops };
    }

    case "unique-characterization":
      return {
        formula: val("uc-formula"),
        ap:      val("uc-ap"),
        domain:  document.getElementById("uc-domain")?.value || "transfinite",
      };
  }
  return null;
}

function val(id) {
  return document.getElementById(id)?.value?.trim() || "";
}

// ---- Render helpers ----
function showLoading() {
  resultPlaceholder?.classList.add("hidden");
  resultArea.classList.remove("hidden");
  resultArea.innerHTML = `
    <div class="loading-spinner">
      <div class="spinner"></div>
      <span>Running…</span>
    </div>`;
}

function renderError(msg) {
  resultPlaceholder?.classList.add("hidden");
  resultArea.classList.remove("hidden");
  resultArea.innerHTML = `
    <div class="result-card">
      <div class="result-header err">Error</div>
      <div class="result-body">
        <p class="result-false">${escHtml(msg)}</p>
      </div>
    </div>`;
}

function renderResult(task, data) {
  resultPlaceholder?.classList.add("hidden");
  resultArea.classList.remove("hidden");

  if (!data.ok) {
    resultArea.innerHTML = `
      <div class="result-card">
        <div class="result-header err">Error</div>
        <div class="result-body">
          <p class="result-false">${escHtml(data.error || "Unknown error")}</p>
          ${renderWarnings(data.warnings)}
        </div>
      </div>`;
    return;
  }

  switch (task) {
    case "parse":                 renderParse(data); break;
    case "satisfaction":          renderSatisfaction(data); break;
    case "homomorphism":          renderHomomorphism(data); break;
    case "fragment":              renderFragment(data); break;
    case "unique-characterization": renderUC(data); break;
    default: resultArea.innerHTML = `<pre>${escHtml(JSON.stringify(data, null, 2))}</pre>`;
  }
}

function renderParse(data) {
  const r = data.result;
  resultArea.innerHTML = `
    <div class="result-card">
      <div class="result-header info">Formula parsed</div>
      <div class="result-body">
        ${row("Parsed formula", `<code>${escHtml(r.formula)}</code>`)}
        ${row("Operators", tagList(r.operators))}
        ${row("Atomic propositions", tagList(r.atomic_propositions))}
        ${renderWarnings(data.warnings)}
      </div>
    </div>`;
}

function renderSatisfaction(data) {
  const r = data.result;
  const sat = r.satisfies;
  const headerClass = sat ? "ok" : "err";
  const label = sat ? "✓ Satisfied" : "✗ Not satisfied";
  resultArea.innerHTML = `
    <div class="result-card">
      <div class="result-header ${headerClass}">${label}</div>
      <div class="result-body">
        ${row("Formula", `<code>${escHtml(r.formula)}</code>`)}
        ${row("Word", `<code>${escHtml(r.word)}</code>`)}
        ${row("Word type", escHtml(r.word_type))}
        ${row("Result", sat
          ? '<span class="result-true">Satisfied ✓</span>'
          : '<span class="result-false">Not satisfied ✗</span>')}
        ${renderWarnings(data.warnings)}
      </div>
    </div>`;
}

function renderHomomorphism(data) {
  const r = data.result;
  const exists = r.homomorphism_exists;
  const headerClass = exists ? "ok" : "err";
  const label = exists ? "✓ Homomorphism exists" : "✗ No homomorphism";
  resultArea.innerHTML = `
    <div class="result-card">
      <div class="result-header ${headerClass}">${label}</div>
      <div class="result-body">
        ${row("Source", `<code>${escHtml(r.source)}</code>`)}
        ${row("Target", `<code>${escHtml(r.target)}</code>`)}
        ${row("Type", escHtml(r.hom_type))}
        ${row("Result", exists
          ? '<span class="result-true">Exists ✓</span>'
          : '<span class="result-false">Does not exist ✗</span>')}
        ${renderWarnings(data.warnings)}
      </div>
    </div>`;
}

function renderFragment(data) {
  const r = data.result;
  const inFrag = r.in_fragment;
  const headerClass = inFrag ? "ok" : "warn";
  const label = inFrag ? "✓ In fragment" : "✗ Not in fragment";
  resultArea.innerHTML = `
    <div class="result-card">
      <div class="result-header ${headerClass}">${label}</div>
      <div class="result-body">
        ${row("Formula", `<code>${escHtml(r.formula)}</code>`)}
        ${row("In fragment", inFrag
          ? '<span class="result-true">Yes ✓</span>'
          : '<span class="result-false">No ✗</span>')}
        ${row("Formula operators", tagList(r.formula_operators))}
        ${row("Fragment operators", tagList(r.fragment_operators))}
        ${r.missing_operators.length ? row("Missing operators", tagList(r.missing_operators, "red")) : ""}
        ${row("Finite admits chars.", boolBadge(r.finite_admits_characterizations))}
        ${row("Omega admits chars.", boolBadge(r.omega_admits_characterizations))}
        ${renderWarnings(data.warnings)}
      </div>
    </div>`;
}

function renderUC(data) {
  const r = data.result;
  const status = r.status;

  let headerClass = "info";
  if (status === "characterizable_and_constructed") headerClass = "ok";
  else if (status === "fragment_does_not_admit") headerClass = "err";
  else if (status === "unsupported" || status === "unknown") headerClass = "warn";
  else if (status === "fragment_admits_but_construction_not_implemented") headerClass = "warn";

  const posSection = r.positive_examples.length
    ? `<div class="result-row">
        <span class="result-label">Positive examples</span>
        <span class="result-value"><ul class="examples-list">${
          r.positive_examples.map(e => `<li><code>${escHtml(e)}</code></li>`).join("")
        }</ul></span>
       </div>`
    : "";

  const negSection = r.negative_examples.length
    ? `<div class="result-row">
        <span class="result-label">Negative examples</span>
        <span class="result-value"><ul class="examples-list">${
          r.negative_examples.map(e => `<li><code>${escHtml(e)}</code></li>`).join("")
        }</ul></span>
       </div>`
    : "";

  resultArea.innerHTML = `
    <div class="result-card">
      <div class="result-header ${headerClass}">${escHtml(r.status_display)}</div>
      <div class="result-body">
        ${row("Formula", `<code>${escHtml(r.formula)}</code>`)}
        ${row("Domain", escHtml(r.domain))}
        ${row("AP", tagList(r.ap))}
        ${row("Reason", escHtml(r.reason))}
        ${posSection}
        ${negSection}
        ${renderWarnings(data.warnings)}
      </div>
    </div>`;
}

// ---- UI helpers ----
function row(label, valueHtml) {
  return `<div class="result-row">
    <span class="result-label">${escHtml(label)}</span>
    <span class="result-value">${valueHtml}</span>
  </div>`;
}

function tagList(items, color) {
  if (!items || !items.length) return '<span style="color:var(--slate-400)">—</span>';
  const cls = color === "red" ? "style='background:var(--red-100);color:var(--red-800)'" : "";
  return `<span class="tag-list">${items.map(t => `<span class="tag" ${cls}>${escHtml(t)}</span>`).join("")}</span>`;
}

function boolBadge(val) {
  return val
    ? '<span class="badge badge-true">Yes</span>'
    : '<span class="badge badge-false">No</span>';
}

function renderWarnings(warnings) {
  if (!warnings || !warnings.length) return "";
  return `<ul class="warning-list">${warnings.map(w => `<li>${escHtml(w)}</li>`).join("")}</ul>`;
}

function escHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

// ============================================================
// URL parameter loading (for "Load in Playground" from examples)
// ============================================================
function loadFromUrlParams() {
  const params = new URLSearchParams(window.location.search);
  if (!params.has("task")) return;

  const task = params.get("task");
  if (taskSelect) {
    taskSelect.value = task;
    showTaskInputs(task);
  }

  const setVal = (id, key) => {
    const el = document.getElementById(id);
    if (el && params.has(key)) el.value = params.get(key);
  };

  switch (task) {
    case "parse":
      setVal("parse-formula", "formula");
      break;

    case "satisfaction":
      setVal("sat-formula", "formula");
      setVal("sat-word", "word");
      break;

    case "homomorphism":
      setVal("hom-source", "source");
      setVal("hom-target", "target");
      break;

    case "fragment": {
      setVal("frag-formula", "formula");
      const ops = (params.get("ops") || "").split(",").map(s => s.trim().toUpperCase());
      document.querySelectorAll(".frag-op").forEach(cb => {
        cb.checked = ops.includes(cb.value.toUpperCase());
      });
      break;
    }

    case "unique-characterization":
      setVal("uc-formula", "formula");
      setVal("uc-ap", "ap");
      if (params.has("domain")) {
        const domEl = document.getElementById("uc-domain");
        if (domEl) domEl.value = params.get("domain");
      }
      break;
  }

  // Auto-run if all required fields seem filled
  if (params.has("autorun")) runTask();
}

loadFromUrlParams();
